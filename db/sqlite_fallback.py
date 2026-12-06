"""Serverless SQLite cloud fallback repository used on Vercel when external MySQL is unconfigured."""

from __future__ import annotations

import json
import secrets
import sqlite3
import tempfile
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from db.security import hash_password, verify_password
from db.seed_data import (
    CROP_GUIDES,
    DEFAULT_CROP_STATUSES,
    DEFAULT_TEAMS,
    DEFAULT_USERS,
    SINGLE_ADMIN_EMAIL,
)


class SqliteFallbackManager:
    """Thread-safe SQLite store in /tmp implementing DatabaseManager contracts on serverless Vercel."""

    mode_name = "cloud-sqlite"

    def __init__(
        self,
        crop_profiles: dict[str, dict[str, float]] | None = None,
        db_path: Path | None = None,
    ) -> None:
        self.db_path = db_path or (Path(tempfile.gettempdir()) / "cropsense_vercel.db")
        self._profiles = crop_profiles or {}
        self._lock = threading.Lock()
        self._initialized = False

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_ready(self) -> None:
        if self._initialized and self.db_path.exists():
            return
        with self._lock:
            if self._initialized and self.db_path.exists():
                return
            with self._conn() as conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        full_name TEXT NOT NULL,
                        email TEXT NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL,
                        role TEXT NOT NULL DEFAULT 'farmer',
                        region TEXT NOT NULL DEFAULT 'Hyderabad, Telangana',
                        preferred_lang TEXT NOT NULL DEFAULT 'en',
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS sessions (
                        token TEXT PRIMARY KEY,
                        user_id INTEGER NOT NULL,
                        expires_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS crops (
                        crop_name TEXT PRIMARY KEY,
                        season TEXT NOT NULL,
                        duration TEXT NOT NULL,
                        seed_rate TEXT NOT NULL,
                        spacing TEXT NOT NULL,
                        irrigation_method TEXT NOT NULL,
                        pest_management TEXT NOT NULL,
                        harvest_cue TEXT NOT NULL,
                        tech_category TEXT NOT NULL DEFAULT 'row',
                        ideal_n REAL NOT NULL,
                        ideal_p REAL NOT NULL,
                        ideal_k REAL NOT NULL,
                        ideal_temperature REAL NOT NULL,
                        ideal_humidity REAL NOT NULL,
                        ideal_ph REAL NOT NULL,
                        ideal_rainfall REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS predictions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        user_email TEXT,
                        nitrogen REAL NOT NULL,
                        phosphorus REAL NOT NULL,
                        potassium REAL NOT NULL,
                        temperature REAL NOT NULL,
                        humidity REAL NOT NULL,
                        soil_ph REAL NOT NULL,
                        rainfall REAL NOT NULL,
                        predicted_crop TEXT NOT NULL,
                        confidence_score REAL NOT NULL,
                        alternatives_json TEXT NOT NULL,
                        warnings_json TEXT NOT NULL,
                        input_source TEXT NOT NULL DEFAULT 'manual',
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS crop_statuses (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        crop_name TEXT NOT NULL,
                        health_status TEXT NOT NULL,
                        status_note TEXT NOT NULL,
                        updated_by TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS teams (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        team_name TEXT NOT NULL,
                        region TEXT NOT NULL,
                        lead_agronomist TEXT NOT NULL,
                        active_status TEXT NOT NULL DEFAULT 'Active',
                        updated_by TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS ai_consultations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_email TEXT,
                        crop_name TEXT NOT NULL,
                        question TEXT NOT NULL,
                        answer TEXT NOT NULL,
                        engine TEXT NOT NULL DEFAULT 'cropsense-ai',
                        created_at TEXT NOT NULL
                    );
                    """
                )
                now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
                for full_name, email, plain_pw, role, region, lang in DEFAULT_USERS:
                    existing = conn.execute(
                        "SELECT id FROM users WHERE LOWER(email) = LOWER(?)", (email,)
                    ).fetchone()
                    if existing is None:
                        conn.execute(
                            "INSERT INTO users (full_name, email, password_hash, role, region, preferred_lang, created_at) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (full_name, email, hash_password(plain_pw), role, region, lang, now_str),
                        )
                for crop_name, guide in CROP_GUIDES.items():
                    if conn.execute("SELECT 1 FROM crops WHERE crop_name = ?", (crop_name,)).fetchone() is None:
                        prof = self._profiles.get(crop_name, {})
                        conn.execute(
                            """
                            INSERT INTO crops (
                                crop_name, season, duration, seed_rate, spacing,
                                irrigation_method, pest_management, harvest_cue, tech_category,
                                ideal_n, ideal_p, ideal_k, ideal_temperature,
                                ideal_humidity, ideal_ph, ideal_rainfall
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                crop_name,
                                guide["season"],
                                guide["duration"],
                                guide["seed_rate"],
                                guide["spacing"],
                                guide["irrigation_method"],
                                guide["pest_management"],
                                guide["harvest_cue"],
                                guide["tech_category"],
                                float(prof.get("N", 50.0)),
                                float(prof.get("P", 50.0)),
                                float(prof.get("K", 40.0)),
                                float(prof.get("temperature", 25.0)),
                                float(prof.get("humidity", 70.0)),
                                float(prof.get("ph", 6.5)),
                                float(prof.get("rainfall", 100.0)),
                            ),
                        )
                if conn.execute("SELECT COUNT(*) FROM crop_statuses").fetchone()[0] == 0:
                    for crop_name, health_status, note, by in DEFAULT_CROP_STATUSES:
                        conn.execute(
                            "INSERT INTO crop_statuses (crop_name, health_status, status_note, updated_by, created_at) "
                            "VALUES (?, ?, ?, ?, ?)",
                            (crop_name, health_status, note, by, now_str),
                        )
                if conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0] == 0:
                    for team_name, region, lead, status, by in DEFAULT_TEAMS:
                        conn.execute(
                            "INSERT INTO teams (team_name, region, lead_agronomist, active_status, updated_by, created_at) "
                            "VALUES (?, ?, ?, ?, ?, ?)",
                            (team_name, region, lead, status, by, now_str),
                        )
                conn.commit()
            self._initialized = True

    @staticmethod
    def _serialize(row: sqlite3.Row | None) -> dict[str, Any]:
        if not row:
            return {}
        out: dict[str, Any] = dict(row)
        for k in ("alternatives_json", "warnings_json"):
            if isinstance(out.get(k), str):
                try:
                    out[k] = json.loads(out[k])
                except json.JSONDecodeError:
                    pass
        return out

    def test_connection(self) -> dict[str, Any]:
        self._ensure_ready()
        return {
            "connected": True,
            "host": "vercel-serverless (/tmp sqlite)",
            "port": 0,
            "database": "cropsense_vercel",
            "mysql_version": f"SQLite {sqlite3.sqlite_version} (Vercel Fallback)",
            "error": None,
        }

    def register_user(
        self,
        full_name: str,
        email: str,
        password: str = "",
        role: str = "farmer",
        region: str = "Hyderabad, Telangana",
        preferred_lang: str = "en",
    ) -> tuple[dict[str, Any], str]:
        self._ensure_ready()
        if (role or "farmer").strip().lower() == "admin":
            raise PermissionError(
                "Admin registration is disabled. Only the designated administrator account can sign in."
            )
        raw_pw = (password or "").strip()
        if len(raw_pw) < 4:
            raise ValueError("Password must be at least 4 characters.")
        safe_lang = preferred_lang if preferred_lang in ("en", "te", "hi") else "en"
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        pw_hash = hash_password(raw_pw)
        with self._lock, self._conn() as conn:
            if conn.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(?)", (email,)).fetchone():
                raise ValueError("An account with this email or phone already exists.")
            cur = conn.execute(
                "INSERT INTO users (full_name, email, password_hash, role, region, preferred_lang, created_at) "
                "VALUES (?, ?, ?, 'farmer', ?, ?, ?)",
                (full_name, email, pw_hash, region, safe_lang, now_str),
            )
            uid = int(cur.lastrowid)
            token = secrets.token_urlsafe(36)
            exp = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)", (token, uid, exp))
            conn.commit()
            row = conn.execute(
                "SELECT id, full_name, email, role, region, preferred_lang, created_at FROM users WHERE id = ?",
                (uid,),
            ).fetchone()
            return self._serialize(row), token

    def authenticate_user(self, email: str, password: str = "", role: str | None = None) -> tuple[dict[str, Any], str]:
        self._ensure_ready()
        with self._lock, self._conn() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, password_hash, role, region, preferred_lang, created_at "
                "FROM users WHERE LOWER(email) = LOWER(?)",
                (email,),
            ).fetchone()
            if row is None:
                raise PermissionError("Account not found. Check your email/phone or create an account.")
            if row["role"] == "admin" and row["email"].strip().lower() != SINGLE_ADMIN_EMAIL.lower():
                raise PermissionError("Unauthorized admin account.")
            if role in ("farmer", "admin") and row["role"] != role:
                raise PermissionError(f"Account is registered as '{row['role']}', not '{role}'.")
            if not password or not verify_password(password, row["password_hash"]):
                err_msg = (
                    "Invalid email or admin passkey."
                    if (row["role"] == "admin" or role == "admin")
                    else "Invalid email/phone or password."
                )
                raise PermissionError(err_msg)
            token = secrets.token_urlsafe(36)
            exp = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)", (token, row["id"], exp))
            conn.commit()
            user = {k: row[k] for k in row.keys() if k != "password_hash"}
            return user, token

    def get_user_by_token(self, token: str | None) -> dict[str, Any] | None:
        if not token:
            return None
        self._ensure_ready()
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._conn() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.full_name, u.email, u.role, u.region, u.preferred_lang
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token = ? AND s.expires_at > ?
                """,
                (token, now_str),
            ).fetchone()
            if not row:
                return None
            if row["role"] == "admin" and str(row["email"]).strip().lower() != SINGLE_ADMIN_EMAIL.lower():
                return None
            return self._serialize(row)

    def log_prediction(
        self,
        features: dict[str, float],
        predicted_crop: str,
        confidence_score: float,
        alternatives: list[dict[str, Any]],
        warnings: list[str],
        user_id: int | None = None,
        user_email: str | None = None,
        input_source: str = "manual",
    ) -> int:
        self._ensure_ready()
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._conn() as conn:
            uid = user_id
            if uid is None and user_email:
                u = conn.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(?)", (user_email,)).fetchone()
                if u:
                    uid = u["id"]
            cur = conn.execute(
                """
                INSERT INTO predictions (
                    user_id, user_email, nitrogen, phosphorus, potassium,
                    temperature, humidity, soil_ph, rainfall,
                    predicted_crop, confidence_score,
                    alternatives_json, warnings_json, input_source, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    user_email,
                    float(features["N"]),
                    float(features["P"]),
                    float(features["K"]),
                    float(features["temperature"]),
                    float(features["humidity"]),
                    float(features["ph"]),
                    float(features["rainfall"]),
                    predicted_crop,
                    round(float(confidence_score), 4),
                    json.dumps(alternatives),
                    json.dumps(warnings),
                    input_source,
                    now_str,
                ),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_predictions(self, user_email: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        self._ensure_ready()
        safe_limit = max(1, min(int(limit), 200))
        with self._lock, self._conn() as conn:
            if user_email:
                rows = conn.execute(
                    "SELECT * FROM predictions WHERE LOWER(user_email) = LOWER(?) ORDER BY id DESC LIMIT ?",
                    (user_email, safe_limit),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (safe_limit,)).fetchall()
            return [self._serialize(r) for r in rows]

    def list_crops(self) -> list[dict[str, Any]]:
        self._ensure_ready()
        with self._lock, self._conn() as conn:
            rows = conn.execute("SELECT * FROM crops ORDER BY crop_name ASC").fetchall()
            return [self._serialize(r) for r in rows]

    def get_crop(self, crop_name: str) -> dict[str, Any] | None:
        self._ensure_ready()
        with self._lock, self._conn() as conn:
            row = conn.execute("SELECT * FROM crops WHERE LOWER(crop_name) = LOWER(?)", (crop_name,)).fetchone()
            return self._serialize(row) if row else None

    def update_crop(self, crop_name: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        self._ensure_ready()
        str_cols = {"season", "duration", "seed_rate", "spacing", "irrigation_method", "pest_management", "harvest_cue", "tech_category"}
        num_cols = {"ideal_n", "ideal_p", "ideal_k", "ideal_temperature", "ideal_humidity", "ideal_ph", "ideal_rainfall"}
        assignments: list[str] = []
        params: list[Any] = []
        for col, val in updates.items():
            if val is None:
                continue
            if col in str_cols and str(val).strip():
                assignments.append(f"{col} = ?")
                params.append(str(val).strip())
            elif col in num_cols:
                assignments.append(f"{col} = ?")
                params.append(float(val))
        if not assignments:
            return self.get_crop(crop_name)
        with self._lock, self._conn() as conn:
            if not conn.execute("SELECT 1 FROM crops WHERE LOWER(crop_name) = LOWER(?)", (crop_name,)).fetchone():
                return None
            params.append(crop_name)
            conn.execute(f"UPDATE crops SET {', '.join(assignments)} WHERE LOWER(crop_name) = LOWER(?)", tuple(params))
            conn.commit()
            row = conn.execute("SELECT * FROM crops WHERE LOWER(crop_name) = LOWER(?)", (crop_name,)).fetchone()
            return self._serialize(row) if row else None

    def add_crop_status(self, crop_name: str, health_status: str, status_note: str, updated_by: str) -> dict[str, Any]:
        self._ensure_ready()
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO crop_statuses (crop_name, health_status, status_note, updated_by, created_at) VALUES (?, ?, ?, ?, ?)",
                (crop_name, health_status, status_note, updated_by, now_str),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM crop_statuses WHERE id = ?", (cur.lastrowid,)).fetchone()
            return self._serialize(row)

    def list_crop_statuses(self, limit: int = 30) -> list[dict[str, Any]]:
        self._ensure_ready()
        safe_limit = max(1, min(int(limit), 100))
        with self._lock, self._conn() as conn:
            rows = conn.execute("SELECT * FROM crop_statuses ORDER BY id DESC LIMIT ?", (safe_limit,)).fetchall()
            return [self._serialize(r) for r in rows]

    def add_team(self, team_name: str, region: str, lead_agronomist: str, active_status: str, updated_by: str) -> dict[str, Any]:
        self._ensure_ready()
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO teams (team_name, region, lead_agronomist, active_status, updated_by, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (team_name, region, lead_agronomist, active_status, updated_by, now_str),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM teams WHERE id = ?", (cur.lastrowid,)).fetchone()
            return self._serialize(row)

    def list_teams(self, limit: int = 30) -> list[dict[str, Any]]:
        self._ensure_ready()
        safe_limit = max(1, min(int(limit), 100))
        with self._lock, self._conn() as conn:
            rows = conn.execute("SELECT * FROM teams ORDER BY id DESC LIMIT ?", (safe_limit,)).fetchall()
            return [self._serialize(r) for r in rows]

    def log_ai_consultation(
        self, crop_name: str, question: str, answer: str, user_email: str | None = None, engine: str = "smart-engine"
    ) -> int:
        self._ensure_ready()
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO ai_consultations (user_email, crop_name, question, answer, engine, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user_email, crop_name, question, answer, engine, now_str),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_ai_consultations(self, user_email: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        self._ensure_ready()
        safe_limit = max(1, min(int(limit), 200))
        with self._lock, self._conn() as conn:
            if user_email:
                rows = conn.execute(
                    "SELECT * FROM ai_consultations WHERE LOWER(user_email) = LOWER(?) ORDER BY id DESC LIMIT ?",
                    (user_email, safe_limit),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM ai_consultations ORDER BY id DESC LIMIT ?", (safe_limit,)).fetchall()
            return [self._serialize(r) for r in rows]

    def list_users(self, limit: int = 100) -> list[dict[str, Any]]:
        self._ensure_ready()
        safe_limit = max(1, min(int(limit), 200))
        with self._lock, self._conn() as conn:
            rows = conn.execute(
                """
                SELECT u.id, u.full_name, u.email, u.role, u.region, u.preferred_lang, u.created_at,
                       (SELECT COUNT(*) FROM predictions p WHERE LOWER(p.user_email) = LOWER(u.email)) AS predictions_count,
                       (SELECT COUNT(*) FROM ai_consultations a WHERE LOWER(a.user_email) = LOWER(u.email)) AS ai_consults_count
                FROM users u
                ORDER BY u.id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
            return [self._serialize(r) for r in rows]

    def get_stats(self) -> dict[str, int]:
        self._ensure_ready()
        tables = ("users", "crops", "predictions", "crop_statuses", "teams", "ai_consultations", "sessions")
        counts: dict[str, int] = {}
        with self._lock, self._conn() as conn:
            for tbl in tables:
                counts[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        return counts
