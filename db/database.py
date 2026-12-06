"""MySQL 8.0 database manager and repository for CropSense."""

from __future__ import annotations

import json
import os
import secrets
import ssl
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

from db.security import PBKDF2_ITERATIONS, hash_password, verify_password
from db.seed_data import (
    CROP_GUIDES,
    DEFAULT_CROP_STATUSES,
    DEFAULT_TEAMS,
    DEFAULT_USERS,
    SINGLE_ADMIN_EMAIL,
)

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
_SSL_PEM_PATH = Path(tempfile.gettempdir()) / "cropsense_mysql_ca.pem"


class DatabaseManager:
    """Handles MySQL 8.0 connection lifecycle, schema setup, and CropSense queries."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        password: str | None = None,
        database: str | None = None,
    ) -> None:
        self._from_env = (
            host is None and port is None and user is None and password is None and database is None
        )
        self.host = (host if host is not None else os.getenv("MYSQL_HOST", "localhost")).strip() or "localhost"
        self.port = int(port if port is not None else (os.getenv("MYSQL_PORT", "3306").strip() or "3306"))
        self.user = (user if user is not None else os.getenv("MYSQL_USER", "root")).strip() or "root"
        self.password = password if password is not None else os.getenv("MYSQL_PASSWORD", "")
        self.database = (database if database is not None else os.getenv("MYSQL_DATABASE", "cropsense_db")).strip() or "cropsense_db"
        self._schema_ready = False

    def reload_env(self) -> None:
        """Reload connection settings from .env and process environment."""
        if (BASE_DIR / ".env").exists():
            load_dotenv(BASE_DIR / ".env", override=not bool(os.getenv("VERCEL")))
        self.host = os.getenv("MYSQL_HOST", "localhost").strip() or "localhost"
        self.port = int(os.getenv("MYSQL_PORT", "3306").strip() or "3306")
        self.user = os.getenv("MYSQL_USER", "root").strip() or "root"
        self.password = os.getenv("MYSQL_PASSWORD", "")
        self.database = os.getenv("MYSQL_DATABASE", "cropsense_db").strip() or "cropsense_db"

    def save_env_file(self) -> Path:
        """Persist working MySQL connection configuration to .env without erasing Ollama settings."""
        env_path = BASE_DIR / ".env"
        preserved: list[str] = []
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or stripped.startswith("MYSQL_"):
                    continue
                preserved.append(line)

        lines = [
            "# CropSense MySQL 8.0 Connection Configuration",
            f"MYSQL_HOST={self.host}",
            f"MYSQL_PORT={self.port}",
            f"MYSQL_USER={self.user}",
            f"MYSQL_PASSWORD={self.password}",
            f"MYSQL_DATABASE={self.database}",
            *preserved,
        ]
        env_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        self.reload_env()
        return env_path

    def _ssl_arg(self) -> ssl.SSLContext | dict[str, Any] | None:
        """Enable TLS for remote cloud MySQL providers (TiDB Cloud, Aiven, Railway, RDS)."""
        if os.getenv("MYSQL_SSL_DISABLE", "").strip().lower() in ("1", "true", "yes"):
            return None
        ca_val = os.getenv("MYSQL_SSL_CA", "").strip()
        is_local = self.host.lower() in ("localhost", "127.0.0.1", "::1")
        if is_local and not ca_val:
            return None
        verify = os.getenv("MYSQL_SSL_VERIFY", "1").strip().lower() not in ("0", "false", "no")
        if ca_val:
            if "BEGIN CERTIFICATE" in ca_val:
                _SSL_PEM_PATH.write_text(ca_val.replace("\\n", "\n"), encoding="utf-8")
                return {"ca": str(_SSL_PEM_PATH), "check_hostname": verify, "verify_mode": verify}
            return {"ca": ca_val, "check_hostname": verify, "verify_mode": verify}
        if not verify:
            return {"check_hostname": False, "verify_mode": False}
        return ssl.create_default_context()

    @contextmanager
    def connect(self, use_database: bool = True) -> Iterator[pymysql.connections.Connection]:
        """Open a PyMySQL connection using DictCursor and ensure clean closure."""
        if self._from_env:
            self.reload_env()
        kwargs: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database if use_database else None,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": True,
            "connect_timeout": 6,
        }
        ssl_cfg = self._ssl_arg()
        if ssl_cfg is not None:
            kwargs["ssl"] = ssl_cfg
        conn = pymysql.connect(**kwargs)
        try:
            yield conn
        finally:
            conn.close()

    def test_connection(self) -> dict[str, Any]:
        """Check whether the MySQL database is reachable and accessible."""
        try:
            with self.connect(use_database=True) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT VERSION() AS version, DATABASE() AS db_name")
                    row = cur.fetchone() or {}
            return {
                "connected": True,
                "host": self.host,
                "port": self.port,
                "database": row.get("db_name", self.database),
                "mysql_version": row.get("version"),
                "error": None,
            }
        except Exception as exc:
            return {
                "connected": False,
                "host": self.host,
                "port": self.port,
                "database": self.database,
                "mysql_version": None,
                "error": str(exc),
            }

    def init_schema_and_seed(self, crop_profiles: dict[str, dict[str, float]]) -> dict[str, Any]:
        """Create database, tables, and seed initial users, crops, statuses, and teams."""
        schema_path = BASE_DIR / "db" / "schema.sql"
        raw_sql = schema_path.read_text(encoding="utf-8")

        # Execute DDL statements safely against the server first
        with self.connect(use_database=False) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{self.database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                cur.execute(f"USE `{self.database}`")
                for stmt in raw_sql.split(";"):
                    cleaned = "\n".join(
                        line for line in stmt.splitlines()
                        if not line.strip().startswith("--")
                    ).strip()
                    if not cleaned:
                        continue
                    upper = cleaned.upper()
                    if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                        continue
                    cur.execute(cleaned)

        with self.connect(use_database=True) as conn:
            with conn.cursor() as cur:
                self._seed_users(cur)
                self._seed_crops(cur, crop_profiles)
                self._seed_admin_defaults(cur)

        return self.get_stats()

    def _seed_users(self, cur: Any) -> None:
        # Enforce a single designated admin account and purge legacy seeded admins
        cur.execute(
            """
            DELETE s FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE u.role = 'admin' AND LOWER(u.email) != LOWER(%s)
            """,
            (SINGLE_ADMIN_EMAIL,),
        )
        cur.execute(
            "DELETE FROM users WHERE LOWER(email) IN ('admin@cropsense.in', 'admin@cropsense.ag')"
        )
        cur.execute(
            "UPDATE users SET role = 'farmer' WHERE role = 'admin' AND LOWER(email) != LOWER(%s)",
            (SINGLE_ADMIN_EMAIL,),
        )
        for full_name, email, plain_pw, role, region, lang in DEFAULT_USERS:
            cur.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(%s)", (email,))
            existing = cur.fetchone()
            if existing is None:
                cur.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash, role, region, preferred_lang)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (full_name, email, hash_password(plain_pw), role, region, lang),
                )
            elif email.lower() == SINGLE_ADMIN_EMAIL.lower():
                cur.execute(
                    """
                    UPDATE users
                    SET full_name = %s, email = %s, password_hash = %s, role = 'admin', region = %s
                    WHERE id = %s
                    """,
                    (full_name, SINGLE_ADMIN_EMAIL, hash_password(plain_pw), region, existing["id"]),
                )

    def _seed_crops(self, cur: Any, crop_profiles: dict[str, dict[str, float]]) -> None:
        for crop_name, guide in CROP_GUIDES.items():
            prof = crop_profiles.get(crop_name, {})
            cur.execute(
                """
                INSERT IGNORE INTO crops (
                    crop_name, season, duration, seed_rate, spacing,
                    irrigation_method, pest_management, harvest_cue, tech_category,
                    ideal_n, ideal_p, ideal_k, ideal_temperature,
                    ideal_humidity, ideal_ph, ideal_rainfall
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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

    def _seed_admin_defaults(self, cur: Any) -> None:
        cur.execute("SELECT COUNT(*) AS cnt FROM crop_statuses")
        if (cur.fetchone() or {}).get("cnt", 0) == 0:
            for crop_name, health_status, note, by in DEFAULT_CROP_STATUSES:
                cur.execute(
                    """
                    INSERT INTO crop_statuses (crop_name, health_status, status_note, updated_by)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (crop_name, health_status, note, by),
                )

        cur.execute("SELECT COUNT(*) AS cnt FROM teams")
        if (cur.fetchone() or {}).get("cnt", 0) == 0:
            for team_name, region, lead, status, by in DEFAULT_TEAMS:
                cur.execute(
                    """
                    INSERT INTO teams (team_name, region, lead_agronomist, active_status, updated_by)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (team_name, region, lead, status, by),
                )

    def register_user(
        self,
        full_name: str,
        email: str,
        password: str = "",
        role: str = "farmer",
        region: str = "Hyderabad, Telangana",
        preferred_lang: str = "en",
    ) -> tuple[dict[str, Any], str]:
        """Register a new farmer user in MySQL and create a persistent session token."""
        req_role = (role or "farmer").strip().lower()
        if req_role == "admin":
            raise PermissionError(
                "Admin registration is disabled. Only the designated administrator account can sign in."
            )
        safe_role = "farmer"
        safe_lang = preferred_lang if preferred_lang in ("en", "te", "hi") else "en"
        raw_pw = (password or "").strip()
        if len(raw_pw) < 4:
            raise ValueError("Password must be at least 4 characters.")
        pw_hash = hash_password(raw_pw)

        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(%s)", (email,))
                if cur.fetchone() is not None:
                    raise ValueError("An account with this email or phone already exists.")
                cur.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash, role, region, preferred_lang)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (full_name, email, pw_hash, safe_role, region, safe_lang),
                )
                user_id = cur.lastrowid
                token = self._create_session(cur, user_id)
                cur.execute(
                    "SELECT id, full_name, email, role, region, preferred_lang, created_at "
                    "FROM users WHERE id = %s",
                    (user_id,),
                )
                user = self._serialize_row(cur.fetchone())
                return user, token

    def authenticate_user(self, email: str, password: str = "", role: str | None = None) -> tuple[dict[str, Any], str]:
        """Verify credentials against MySQL users table and return user + token."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, full_name, email, password_hash, role, region, preferred_lang, created_at "
                    "FROM users WHERE LOWER(email) = LOWER(%s)",
                    (email,),
                )
                row = cur.fetchone()
                if row is None:
                    raise PermissionError("Account not found. Check your email/phone or create an account.")
                if row["role"] == "admin" and row["email"].strip().lower() != SINGLE_ADMIN_EMAIL.lower():
                    raise PermissionError("Unauthorized admin account.")
                if role in ("farmer", "admin") and row["role"] != role:
                    raise PermissionError(
                        f"Account is registered as '{row['role']}', not '{role}'."
                    )
                if role == "admin" and row["email"].strip().lower() != SINGLE_ADMIN_EMAIL.lower():
                    raise PermissionError("Only the designated administrator account can sign in as Admin.")
                if not password or not verify_password(password, row["password_hash"]):
                    err_msg = (
                        "Invalid email or admin passkey."
                        if (row["role"] == "admin" or role == "admin")
                        else "Invalid email/phone or password."
                    )
                    raise PermissionError(err_msg)
                token = self._create_session(cur, row["id"])
                user = {k: v for k, v in row.items() if k != "password_hash"}
                return self._serialize_row(user), token

    def _create_session(self, cur: Any, user_id: int) -> str:
        token = secrets.token_urlsafe(36)
        expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7)
        cur.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (%s, %s, %s)",
            (token, user_id, expires_at.strftime("%Y-%m-%d %H:%M:%S")),
        )
        return token

    def get_user_by_token(self, token: str | None) -> dict[str, Any] | None:
        """Resolve an active session token to its user record."""
        if not token:
            return None
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT u.id, u.full_name, u.email, u.role, u.region, u.preferred_lang
                    FROM sessions s
                    JOIN users u ON u.id = s.user_id
                    WHERE s.token = %s AND s.expires_at > UTC_TIMESTAMP()
                    """,
                    (token,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                if row["role"] == "admin" and str(row["email"]).strip().lower() != SINGLE_ADMIN_EMAIL.lower():
                    return None
                return self._serialize_row(row)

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
        """Insert a crop prediction record into MySQL predictions table."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                uid = user_id
                if uid is None and user_email:
                    cur.execute(
                        "SELECT id FROM users WHERE LOWER(email) = LOWER(%s)",
                        (user_email,),
                    )
                    u = cur.fetchone()
                    if u:
                        uid = u["id"]
                cur.execute(
                    """
                    INSERT INTO predictions (
                        user_id, user_email, nitrogen, phosphorus, potassium,
                        temperature, humidity, soil_ph, rainfall,
                        predicted_crop, confidence_score,
                        alternatives_json, warnings_json, input_source
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                    ),
                )
                return int(cur.lastrowid)

    def list_predictions(self, user_email: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        """Fetch recent crop prediction history from MySQL."""
        safe_limit = max(1, min(int(limit), 200))
        with self.connect() as conn:
            with conn.cursor() as cur:
                if user_email:
                    cur.execute(
                        """
                        SELECT id, user_email, nitrogen, phosphorus, potassium,
                               temperature, humidity, soil_ph, rainfall,
                               predicted_crop, confidence_score, alternatives_json,
                               warnings_json, input_source, created_at
                        FROM predictions
                        WHERE LOWER(user_email) = LOWER(%s)
                        ORDER BY id DESC LIMIT %s
                        """,
                        (user_email, safe_limit),
                    )
                else:
                    cur.execute(
                        """
                        SELECT id, user_email, nitrogen, phosphorus, potassium,
                               temperature, humidity, soil_ph, rainfall,
                               predicted_crop, confidence_score, alternatives_json,
                               warnings_json, input_source, created_at
                        FROM predictions
                        ORDER BY id DESC LIMIT %s
                        """,
                        (safe_limit,),
                    )
                return [self._serialize_row(r) for r in cur.fetchall()]

    def list_crops(self) -> list[dict[str, Any]]:
        """List all 22 seeded crops and their agronomy parameters."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM crops ORDER BY crop_name ASC")
                return [self._serialize_row(r) for r in cur.fetchall()]

    def get_crop(self, crop_name: str) -> dict[str, Any] | None:
        """Fetch agronomy profile for one crop."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM crops WHERE LOWER(crop_name) = LOWER(%s)",
                    (crop_name,),
                )
                row = cur.fetchone()
                return self._serialize_row(row) if row else None

    def update_crop(self, crop_name: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Update agronomy details and ideal targets for a crop in MySQL 8.0."""
        str_cols = {
            "season",
            "duration",
            "seed_rate",
            "spacing",
            "irrigation_method",
            "pest_management",
            "harvest_cue",
            "tech_category",
        }
        num_cols = {
            "ideal_n",
            "ideal_p",
            "ideal_k",
            "ideal_temperature",
            "ideal_humidity",
            "ideal_ph",
            "ideal_rainfall",
        }
        assignments: list[str] = []
        params: list[Any] = []
        for col, val in updates.items():
            if val is None:
                continue
            if col in str_cols:
                cleaned = str(val).strip()
                if not cleaned:
                    continue
                assignments.append(f"`{col}` = %s")
                params.append(cleaned)
            elif col in num_cols:
                assignments.append(f"`{col}` = %s")
                params.append(float(val))

        if not assignments:
            return self.get_crop(crop_name)

        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT crop_name FROM crops WHERE LOWER(crop_name) = LOWER(%s)",
                    (crop_name,),
                )
                existing = cur.fetchone()
                if not existing:
                    return None
                params.append(crop_name)
                cur.execute(
                    f"UPDATE crops SET {', '.join(assignments)} WHERE LOWER(crop_name) = LOWER(%s)",
                    tuple(params),
                )
                cur.execute(
                    "SELECT * FROM crops WHERE LOWER(crop_name) = LOWER(%s)",
                    (crop_name,),
                )
                row = cur.fetchone()
                return self._serialize_row(row) if row else None

    def add_crop_status(
        self, crop_name: str, health_status: str, status_note: str, updated_by: str
    ) -> dict[str, Any]:
        """Insert a new admin crop status advisory into MySQL."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO crop_statuses (crop_name, health_status, status_note, updated_by)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (crop_name, health_status, status_note, updated_by),
                )
                cur.execute("SELECT * FROM crop_statuses WHERE id = %s", (cur.lastrowid,))
                return self._serialize_row(cur.fetchone())

    def list_crop_statuses(self, limit: int = 30) -> list[dict[str, Any]]:
        """Fetch latest admin crop status advisories."""
        safe_limit = max(1, min(int(limit), 100))
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM crop_statuses ORDER BY id DESC LIMIT %s",
                    (safe_limit,),
                )
                return [self._serialize_row(r) for r in cur.fetchall()]

    def add_team(
        self,
        team_name: str,
        region: str,
        lead_agronomist: str,
        active_status: str,
        updated_by: str,
    ) -> dict[str, Any]:
        """Insert a new field agronomy team record into MySQL."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO teams (team_name, region, lead_agronomist, active_status, updated_by)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (team_name, region, lead_agronomist, active_status, updated_by),
                )
                cur.execute("SELECT * FROM teams WHERE id = %s", (cur.lastrowid,))
                return self._serialize_row(cur.fetchone())

    def list_teams(self, limit: int = 30) -> list[dict[str, Any]]:
        """Fetch latest field agronomy teams."""
        safe_limit = max(1, min(int(limit), 100))
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM teams ORDER BY id DESC LIMIT %s", (safe_limit,))
                return [self._serialize_row(r) for r in cur.fetchall()]

    def log_ai_consultation(
        self,
        crop_name: str,
        question: str,
        answer: str,
        user_email: str | None = None,
        engine: str = "smart-engine",
    ) -> int:
        """Persist an AI Agronomy Concierge Q&A interaction in MySQL."""
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO ai_consultations (user_email, crop_name, question, answer, engine)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (user_email, crop_name, question, answer, engine),
                )
                return int(cur.lastrowid)

    def list_ai_consultations(
        self, user_email: str | None = None, limit: int = 30
    ) -> list[dict[str, Any]]:
        """Fetch recent AI Agronomy Concierge Q&A entries from MySQL."""
        safe_limit = max(1, min(int(limit), 200))
        with self.connect() as conn:
            with conn.cursor() as cur:
                if user_email:
                    cur.execute(
                        "SELECT id, user_email, crop_name, question, answer, engine, created_at "
                        "FROM ai_consultations WHERE LOWER(user_email) = LOWER(%s) "
                        "ORDER BY id DESC LIMIT %s",
                        (user_email, safe_limit),
                    )
                else:
                    cur.execute(
                        "SELECT id, user_email, crop_name, question, answer, engine, created_at "
                        "FROM ai_consultations ORDER BY id DESC LIMIT %s",
                        (safe_limit,),
                    )
                return [self._serialize_row(r) for r in cur.fetchall()]

    def list_users(self, limit: int = 100) -> list[dict[str, Any]]:
        """List registered CropSense users (without password hashes) and activity counts."""
        safe_limit = max(1, min(int(limit), 200))
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT u.id, u.full_name, u.email, u.role, u.region, u.preferred_lang, u.created_at,
                           (SELECT COUNT(*) FROM predictions p WHERE LOWER(p.user_email) = LOWER(u.email)) AS predictions_count,
                           (SELECT COUNT(*) FROM ai_consultations a WHERE LOWER(a.user_email) = LOWER(u.email)) AS ai_consults_count
                    FROM users u
                    ORDER BY u.id DESC
                    LIMIT %s
                    """,
                    (safe_limit,),
                )
                return [self._serialize_row(r) for r in cur.fetchall()]

    def ensure_initialized(self, crop_profiles: dict[str, dict[str, float]] | None = None) -> None:
        """Create schema & seed defaults once if connected to a blank/fresh Cloud MySQL DB."""
        if self._schema_ready:
            return
        try:
            with self.connect(use_database=True) as conn:
                with conn.cursor() as cur:
                    cur.execute("SHOW TABLES LIKE 'users'")
                    has_users = cur.fetchone() is not None
                    cur.execute("SHOW TABLES LIKE 'crops'")
                    has_crops = cur.fetchone() is not None
            if has_users and has_crops:
                self._schema_ready = True
                return
        except Exception:
            pass
        self.init_schema_and_seed(crop_profiles or {})
        self._schema_ready = True

    def get_stats(self) -> dict[str, int]:
        """Return record counts across all CropSense MySQL tables."""
        tables = (
            "users",
            "crops",
            "predictions",
            "crop_statuses",
            "teams",
            "ai_consultations",
            "sessions",
        )
        counts: dict[str, int] = {}
        with self.connect() as conn:
            with conn.cursor() as cur:
                for tbl in tables:
                    cur.execute(f"SELECT COUNT(*) AS cnt FROM `{tbl}`")
                    counts[tbl] = int((cur.fetchone() or {}).get("cnt", 0))
        return counts

    @staticmethod
    def _serialize_row(row: dict[str, Any] | None) -> dict[str, Any]:
        if not row:
            return {}
        out: dict[str, Any] = {}
        for k, v in row.items():
            if isinstance(v, datetime):
                out[k] = v.isoformat()
            elif isinstance(v, (bytes, bytearray)):
                out[k] = v.decode("utf-8", errors="replace")
            elif k in ("alternatives_json", "warnings_json") and isinstance(v, str):
                try:
                    out[k] = json.loads(v)
                except json.JSONDecodeError:
                    out[k] = v
            else:
                # Convert Decimal cleanly to float for JSON serialization
                if type(v).__name__ == "Decimal":
                    out[k] = float(v)
                else:
                    out[k] = v
        return out
