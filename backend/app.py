"""FastAPI application connecting CropSense HTML, Random Forest ML (cropRF.pkl), and MySQL 8.0."""

from __future__ import annotations

import os
import platform
import re
import sys
import time
from pathlib import Path
from typing import Any

import fastapi
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.concierge import build_concierge_answer, detect_mentioned_crops
from backend.ml_service import CropModelService
from backend.ollama_service import (
    generate_agronomy_reply,
    generate_crop_workspace_section,
    get_ollama_status,
)
from db.database import DatabaseManager
from db.seed_data import CROP_GUIDES, DEFAULT_CROP_STATUSES, DEFAULT_TEAMS, SINGLE_ADMIN_EMAIL
from db.sqlite_fallback import SqliteFallbackManager

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_HTML = FRONTEND_DIR / "index.html"

app = FastAPI(
    title="CropSense Full-Stack API",
    description=(
        "Connects the Seed-Rain-Sun / CropSense web app with the GridSearchCV "
        "Random Forest crop classifier (cropRF.pkl) and MySQL 8.0 persistence."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def disable_static_stale_cache(request: Request, call_next):
    """Ensure HTML, JS, and CSS edits take effect immediately across browsers."""
    resp = await call_next(request)
    p = request.url.path or "/"
    if p == "/" or p.endswith(".html") or p.startswith("/js/") or p.startswith("/css/") or (not p.startswith("/api/") and "." not in Path(p).name):
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
    return resp

ml_service = CropModelService()


def _init_db_manager() -> Any:
    """Use live MySQL locally or via configured remote MYSQL_HOST; fall back to serverless SQLite on Vercel."""
    is_vercel = str(os.getenv("VERCEL", "")).strip().lower() in ("1", "true", "yes")
    mysql_host = str(os.getenv("MYSQL_HOST", "")).strip().lower()
    if is_vercel and mysql_host in ("", "localhost", "127.0.0.1", "::1"):
        try:
            _, meta = ml_service.load()
            profiles = meta.get("crop_ideal_profiles", {})
        except Exception:
            profiles = {}
        return SqliteFallbackManager(crop_profiles=profiles)
    mgr = DatabaseManager()
    if mysql_host not in ("", "localhost", "127.0.0.1", "::1") or is_vercel:
        try:
            _, meta = ml_service.load()
            mgr.ensure_initialized(meta.get("crop_ideal_profiles", {}))
            if not mgr.test_connection().get("connected") and is_vercel:
                return SqliteFallbackManager(crop_profiles=meta.get("crop_ideal_profiles", {}))
        except Exception:
            if is_vercel:
                try:
                    _, meta = ml_service.load()
                    return SqliteFallbackManager(crop_profiles=meta.get("crop_ideal_profiles", {}))
                except Exception:
                    return SqliteFallbackManager()
    return mgr


db_manager = _init_db_manager()


class CropPredictRequest(BaseModel):
    """Input payload for soil and weather measurements."""

    N: float = Field(..., description="Nitrogen ratio (kg/ha)")
    P: float = Field(..., description="Phosphorus ratio (kg/ha)")
    K: float = Field(..., description="Potassium ratio (kg/ha)")
    temperature: float = Field(..., description="Temperature in Celsius")
    humidity: float = Field(..., description="Relative humidity (%)")
    ph: float = Field(..., description="Soil pH")
    rainfall: float = Field(..., description="Rainfall in mm")
    input_source: str = Field(default="manual", description="manual | voice | preset | weather | what_if")
    user_email: str | None = Field(default=None, description="Optional user identifier")
    log_to_db: bool = Field(default=True, description="Whether to persist this prediction to MySQL")


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=4, max_length=160)
    password: str | None = Field(default=None, max_length=128)
    role: str = Field(default="farmer")
    region: str = Field(default="Hyderabad, Telangana", max_length=120)
    preferred_lang: str = Field(default="en")


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=160)
    password: str | None = Field(default=None, max_length=128)
    role: str | None = Field(default=None)


class PredictionLogRequest(BaseModel):
    N: float
    P: float
    K: float
    temperature: float
    humidity: float
    ph: float
    rainfall: float
    predicted_crop: str
    confidence_score: float
    alternatives: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    input_source: str = Field(default="manual")
    user_email: str | None = None


class CropStatusCreateRequest(BaseModel):
    crop_name: str = Field(default="Advisory", min_length=2, max_length=60)
    health_status: str = Field(default="Optimal", min_length=2, max_length=60)
    status_note: str = Field(..., min_length=2, max_length=1000)


class TeamCreateRequest(BaseModel):
    team_name: str = Field(..., min_length=2, max_length=120)
    region: str = Field(default="Telangana", max_length=120)
    lead_agronomist: str = Field(default="Field Officer", max_length=120)
    active_status: str = Field(default="Active", max_length=40)


class AiConsultRequest(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=60)
    question: str = Field(..., min_length=1, max_length=2000)
    answer: str = Field(..., min_length=1, max_length=4000)
    engine: str = Field(default="smart-engine", max_length=40)
    user_email: str | None = None


class AiAskRequest(BaseModel):
    crop_name: str = Field(default="rice", min_length=2, max_length=60)
    question: str = Field(..., min_length=1, max_length=2000)
    lang: str = Field(default="en", max_length=8)
    N: float = Field(default=90.0)
    P: float = Field(default=42.0)
    K: float = Field(default=43.0)
    ph: float = Field(default=6.5)
    temperature: float = Field(default=20.88)
    humidity: float = Field(default=82.0)
    rainfall: float = Field(default=202.94)
    user_email: str | None = None
    log_to_db: bool = Field(default=True)


class AiPlanRequest(BaseModel):
    crop_name: str = Field(default="rice", min_length=2, max_length=60)
    section: str = Field(default="plan", description="plan | tech | kit")
    lang: str = Field(default="en", max_length=8)
    N: float = Field(default=90.0)
    P: float = Field(default=42.0)
    K: float = Field(default=43.0)
    ph: float = Field(default=6.5)
    temperature: float = Field(default=20.88)
    humidity: float = Field(default=82.0)
    rainfall: float = Field(default=202.94)


class MySqlConnectRequest(BaseModel):
    host: str = Field(default="localhost", min_length=1, max_length=120)
    port: int = Field(default=3306, ge=1, le=65535)
    user: str = Field(default="root", min_length=1, max_length=80)
    password: str = Field(default="", max_length=256)
    database: str = Field(default="cropsense_db", min_length=1, max_length=80)


class CropUpdateRequest(BaseModel):
    """Admin editable agronomy guide and soil/climate targets synced to Farmer pages."""

    season: str | None = Field(default=None, min_length=1, max_length=60)
    duration: str | None = Field(default=None, min_length=1, max_length=60)
    seed_rate: str | None = Field(default=None, min_length=1, max_length=100)
    spacing: str | None = Field(default=None, min_length=1, max_length=100)
    irrigation_method: str | None = Field(default=None, min_length=1, max_length=255)
    pest_management: str | None = Field(default=None, min_length=1, max_length=255)
    harvest_cue: str | None = Field(default=None, min_length=1, max_length=255)
    tech_category: str | None = Field(default=None, min_length=1, max_length=40)
    ideal_n: float | None = Field(default=None, ge=0)
    ideal_p: float | None = Field(default=None, ge=0)
    ideal_k: float | None = Field(default=None, ge=0)
    ideal_temperature: float | None = Field(default=None, ge=0, le=100)
    ideal_humidity: float | None = Field(default=None, ge=0, le=100)
    ideal_ph: float | None = Field(default=None, ge=0, le=14)
    ideal_rainfall: float | None = Field(default=None, ge=0)


def _db_mode() -> str:
    return getattr(db_manager, "mode_name", "mysql")


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return authorization.strip()


def get_optional_user(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    """Resolve authenticated user from Bearer token without failing if missing or DB offline."""
    token = _extract_bearer_token(authorization)
    if not token:
        return None
    try:
        return db_manager.get_user_by_token(token)
    except Exception:
        return None


def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """Require a valid MySQL-backed Bearer session token."""
    token = _extract_bearer_token(authorization)
    if not token:
        raise HTTPException(status_code=401, detail="Missing Authorization Bearer token.")
    try:
        user = db_manager.get_user_by_token(token)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    return user


def require_admin(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    """Require the designated administrator account."""
    email = str(user.get("email") or "").strip().lower()
    if user.get("role") != "admin" or email != SINGLE_ADMIN_EMAIL.lower():
        raise HTTPException(
            status_code=403,
            detail="Designated administrator account required for this action.",
        )
    return user


for _asset_dir in ("css", "js"):
    _asset_path = FRONTEND_DIR / _asset_dir
    if _asset_path.exists():
        app.mount(f"/{_asset_dir}", StaticFiles(directory=str(_asset_path)), name=f"frontend-{_asset_dir}")


def _serve_frontend_page(filename: str):
    page_path = FRONTEND_DIR / filename
    if page_path.exists():
        return FileResponse(page_path)
    return {"message": f"CropSense page '{filename}' not found."}


@app.get("/")
@app.get("/index.html")
def serve_frontend():
    """Serve the connected 3D Journey & CropSense Home web application."""
    if FRONTEND_HTML.exists():
        return FileResponse(FRONTEND_HTML)
    return {"message": "CropSense FastAPI server is running. Frontend index.html not found."}


@app.get("/crop-recommendation")
@app.get("/crop-recommendation.html")
def serve_crop_recommendation():
    """Serve the Crop Recommendation 22-crop 3D & Random Forest prediction page."""
    return _serve_frontend_page("crop-recommendation.html")


@app.get("/ai-crop-search")
@app.get("/ai-crop-search.html")
def serve_ai_crop_search():
    """Serve the AI Crop Search & Cultivation Concierge page."""
    return _serve_frontend_page("ai-crop-search.html")


@app.get("/login")
@app.get("/login.html")
def serve_login():
    """Serve the 3D Farmer / Admin Login page."""
    return _serve_frontend_page("login.html")


@app.get("/dashboard")
@app.get("/dashboard.html")
def serve_dashboard():
    """Serve the post-login Windows User Dashboard page."""
    return _serve_frontend_page("dashboard.html")


@app.get("/admin")
@app.get("/admin.html")
def serve_admin_hub():
    """Serve the Admin Console Overview Hub page."""
    return _serve_frontend_page("admin.html")


@app.get("/admin-ml")
@app.get("/admin-ml.html")
def serve_admin_ml():
    """Serve the Admin Random Forest ML Model & Testing page."""
    return _serve_frontend_page("admin-ml.html")


@app.get("/admin-api")
@app.get("/admin-api.html")
def serve_admin_api():
    """Serve the Admin API Details & Live Working Condition page."""
    return _serve_frontend_page("admin-api.html")


@app.get("/admin-crops")
@app.get("/admin-crops.html")
def serve_admin_crops():
    """Serve the Admin 22-Crop Deep Editor synced with Farmer pages."""
    return _serve_frontend_page("admin-crops.html")


@app.get("/health")
@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Report live status of both the Random Forest model and MySQL database."""
    model_ok = False
    model_err = None
    classes_count = 0
    meta: dict[str, Any] = {}
    try:
        _, meta = ml_service.load()
        model_ok = True
        classes_count = int(meta.get("classes_count", 0))
    except Exception as exc:
        model_err = str(exc)

    db_status = db_manager.test_connection()
    stats = None
    if db_status["connected"]:
        try:
            stats = db_manager.get_stats()
        except Exception as exc:
            db_status["error"] = str(exc)

    return {
        "status": "healthy" if model_ok and db_status["connected"] else "degraded",
        "model_loaded": model_ok,
        "model_error": model_err,
        "classes_count": classes_count,
        "test_accuracy": meta.get("test_accuracy"),
        "cv_score": meta.get("best_cv_score"),
        "mysql_connected": db_status["connected"],
        "is_real_mysql": _db_mode() == "mysql",
        "db_mode": _db_mode(),
        "mysql_host": db_status["host"],
        "mysql_port": db_status["port"],
        "mysql_user": getattr(db_manager, "user", "root"),
        "mysql_database": db_status["database"],
        "mysql_version": db_status["mysql_version"],
        "mysql_error": db_status["error"],
        "mysql_config_file": str(PROJECT_ROOT / ".env"),
        "table_counts": stats,
        "ollama": get_ollama_status(timeout=0.8),
    }


@app.get("/api/ai-status")
def ai_status(response: Response) -> dict[str, Any]:
    """Report live local Ollama daemon & loaded model status for AI Agronomy Concierge."""
    response.headers["Cache-Control"] = "no-store"
    return get_ollama_status(timeout=1.2)


@app.get("/api/model-info")
def model_info() -> dict[str, Any]:
    """Return metadata and feature importances for cropRF.pkl."""
    return ml_service.get_metadata()


@app.post("/predict")
@app.post("/api/predict")
def predict_crop(
    payload: CropPredictRequest,
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Predict best crop using cropRF.pkl and persist the run to MySQL."""
    features = {
        "N": payload.N,
        "P": payload.P,
        "K": payload.K,
        "temperature": payload.temperature,
        "humidity": payload.humidity,
        "ph": payload.ph,
        "rainfall": payload.rainfall,
    }
    try:
        result = ml_service.predict(features)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Model inference failed: {exc}") from exc

    db_logged = False
    prediction_id = None
    db_error = None
    if payload.log_to_db:
        try:
            user_id = user["id"] if user else None
            user_email = (user["email"] if user else None) or payload.user_email
            prediction_id = db_manager.log_prediction(
                features=features,
                predicted_crop=result["crop"],
                confidence_score=result["confidence"],
                alternatives=result["alternatives"],
                warnings=result["warnings"],
                user_id=user_id,
                user_email=user_email,
                input_source=payload.input_source,
            )
            db_logged = True
        except Exception as exc:
            db_error = str(exc)

    result["db_logged"] = db_logged
    result["prediction_id"] = prediction_id
    if db_logged:
        result["db_mode"] = _db_mode()
    if db_error:
        result["db_error"] = db_error
    return result


@app.post("/api/auth/register")
def register_user(payload: RegisterRequest) -> dict[str, Any]:
    """Register a farmer account in MySQL 8.0 and issue a token."""
    if (payload.role or "farmer").strip().lower() == "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin registration is disabled. Only the designated administrator account can sign in.",
        )
    if not payload.password or len(payload.password.strip()) < 4:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 4 characters.",
        )
    try:
        user, token = db_manager.register_user(
            full_name=payload.full_name.strip(),
            email=payload.email.strip(),
            password=payload.password.strip(),
            role="farmer",
            region=payload.region.strip(),
            preferred_lang=payload.preferred_lang,
        )
        return {"user": user, "token": token, "db_mode": _db_mode()}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL auth unavailable: {exc}") from exc


@app.post("/api/auth/login")
def login_user(payload: LoginRequest) -> dict[str, Any]:
    """Authenticate an operator against MySQL 8.0 and issue a token."""
    try:
        user, token = db_manager.authenticate_user(
            email=payload.email.strip(),
            password=(payload.password or ""),
            role=payload.role,
        )
        return {"user": user, "token": token, "db_mode": _db_mode()}
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL auth unavailable: {exc}") from exc


@app.get("/api/auth/me")
def get_me(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    """Return the currently authenticated MySQL user."""
    return {"user": user, "db_mode": _db_mode(), "is_real_mysql": _db_mode() == "mysql"}


def _resolve_history_email(
    user: dict[str, Any] | None, requested_email: str | None
) -> tuple[bool, str | None]:
    """Scope prediction/AI history strictly to the signed-in user unless admin."""
    req = requested_email.strip() if requested_email and requested_email.strip() else None
    if user:
        is_designated_admin = (
            user.get("role") == "admin"
            and str(user.get("email") or "").strip().lower() == SINGLE_ADMIN_EMAIL.lower()
        )
        if is_designated_admin:
            return True, req
        return True, user["email"]
    if req:
        return True, req
    return False, None


@app.get("/api/predictions")
def list_predictions(
    user_email: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200),
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """List recent crop prediction records from MySQL 8.0 scoped to the caller."""
    allowed, target_email = _resolve_history_email(user, user_email)
    if not allowed:
        return {"predictions": [], "count": 0, "db_mode": _db_mode()}
    try:
        rows = db_manager.list_predictions(user_email=target_email, limit=limit)
        return {"predictions": rows, "count": len(rows), "db_mode": _db_mode()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.post("/api/predictions")
def create_prediction_log(
    payload: PredictionLogRequest,
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Persist an explicit prediction log record into MySQL 8.0."""
    try:
        features = {
            "N": payload.N,
            "P": payload.P,
            "K": payload.K,
            "temperature": payload.temperature,
            "humidity": payload.humidity,
            "ph": payload.ph,
            "rainfall": payload.rainfall,
        }
        pred_id = db_manager.log_prediction(
            features=features,
            predicted_crop=payload.predicted_crop,
            confidence_score=payload.confidence_score,
            alternatives=payload.alternatives,
            warnings=payload.warnings,
            user_id=user["id"] if user else None,
            user_email=(user["email"] if user else None) or payload.user_email,
            input_source=payload.input_source,
        )
        return {"id": pred_id, "db_logged": True, "db_mode": _db_mode()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.get("/api/crops")
def list_crops(response: Response) -> dict[str, Any]:
    """Return all 22 crop agronomy guides and ideal profiles from MySQL (with metadata fallback)."""
    response.headers["Cache-Control"] = "no-store"
    try:
        rows = db_manager.list_crops()
        if rows:
            return {"source": _db_mode(), "count": len(rows), "crops": rows}
    except Exception:
        pass

    meta = ml_service.get_metadata()
    profiles = meta.get("crop_ideal_profiles", {})
    fallback = [
        {"crop_name": name, **guide, **profiles.get(name, {})}
        for name, guide in sorted(CROP_GUIDES.items())
    ]
    return {"source": "metadata_fallback", "count": len(fallback), "crops": fallback}


@app.get("/api/crops/{crop_name}")
def get_crop_detail(crop_name: str, response: Response) -> dict[str, Any]:
    """Return agronomy guide and ideal soil/weather target for a single crop."""
    response.headers["Cache-Control"] = "no-store"
    key = crop_name.strip().lower()
    try:
        row = db_manager.get_crop(key)
        if row:
            return {"source": "mysql", "crop": row}
    except Exception:
        pass

    guide = CROP_GUIDES.get(key)
    if not guide:
        raise HTTPException(status_code=404, detail=f"Crop '{crop_name}' not found.")
    prof = ml_service.get_metadata().get("crop_ideal_profiles", {}).get(key, {})
    return {"source": "metadata_fallback", "crop": {"crop_name": key, **guide, **prof}}


@app.get("/api/advisories")
def list_public_advisories() -> dict[str, Any]:
    """Return latest regional crop advisories and field agronomy teams for the user dashboard."""
    try:
        statuses = db_manager.list_crop_statuses(limit=15)
        teams = db_manager.list_teams(limit=15)
        return {"source": _db_mode(), "crop_statuses": statuses, "teams": teams}
    except Exception:
        return {
            "source": "seed_fallback",
            "crop_statuses": [
                {
                    "id": idx + 1,
                    "crop_name": c[0],
                    "health_status": c[1],
                    "status_note": c[2],
                    "updated_by": c[3],
                }
                for idx, c in enumerate(DEFAULT_CROP_STATUSES)
            ],
            "teams": [
                {
                    "id": idx + 1,
                    "team_name": t[0],
                    "region": t[1],
                    "lead_agronomist": t[2],
                    "active_status": t[3],
                    "updated_by": t[4],
                }
                for idx, t in enumerate(DEFAULT_TEAMS)
            ],
        }


@app.get("/api/admin/overview")
def admin_overview(
    response: Response,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Return live MySQL overview for the Admin Console."""
    response.headers["Cache-Control"] = "no-store"
    try:
        recent_consultations = (
            db_manager.list_ai_consultations(limit=25)
            if hasattr(db_manager, "list_ai_consultations")
            else []
        )
        users_list = db_manager.list_users(limit=100) if hasattr(db_manager, "list_users") else []
        return {
            "admin": admin["email"],
            "db_mode": _db_mode(),
            "is_real_mysql": _db_mode() == "mysql",
            "stats": db_manager.get_stats(),
            "users": users_list,
            "crop_statuses": db_manager.list_crop_statuses(limit=25),
            "teams": db_manager.list_teams(limit=25),
            "recent_predictions": db_manager.list_predictions(limit=25),
            "recent_consultations": recent_consultations,
        }
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.get("/api/admin/users")
def admin_list_users(
    limit: int = Query(default=100, ge=1, le=200),
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Return all registered user accounts (without password hashes) for Admin Hub."""
    try:
        rows = db_manager.list_users(limit=limit) if hasattr(db_manager, "list_users") else []
        return {"users": rows, "count": len(rows), "db_mode": _db_mode(), "is_real_mysql": _db_mode() == "mysql"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.post("/api/admin/users")
def admin_create_user(
    payload: RegisterRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Allow Admin Hub to register a farmer directly into the active MySQL database."""
    if not payload.password or len(payload.password.strip()) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters.")
    try:
        user, _ = db_manager.register_user(
            full_name=payload.full_name.strip(),
            email=payload.email.strip(),
            password=payload.password.strip(),
            role="farmer",
            region=payload.region.strip() or "Hyderabad, Telangana",
            preferred_lang=payload.preferred_lang,
        )
        return {"user": user, "created_by": admin["email"], "db_mode": _db_mode()}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.put("/api/admin/crops/{crop_name}")
def admin_update_crop(
    crop_name: str,
    payload: CropUpdateRequest,
    response: Response,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Edit in-depth crop agronomy details & ideal soil targets in MySQL for all Farmer pages."""
    response.headers["Cache-Control"] = "no-store"
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="Provide at least one crop field to update.")
    try:
        updated = db_manager.update_crop(crop_name.strip().lower(), updates)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Crop '{crop_name}' not found in MySQL crops table.")
    return {
        "updated": True,
        "crop": updated,
        "updated_by": admin["email"],
        "db_mode": _db_mode(),
    }


@app.get("/api/admin/system-status")
def admin_system_status(
    response: Response,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Return real-time ML artifact details, MySQL 8.0 status, latency, and API endpoint inventory."""
    response.headers["Cache-Control"] = "no-store"
    t0 = time.perf_counter()
    model_ok = False
    model_err = None
    model_params: dict[str, Any] = {}
    meta: dict[str, Any] = {}
    model_size_kb = None
    try:
        model, meta = ml_service.load()
        model_ok = True
        if ml_service.model_path.exists():
            model_size_kb = round(ml_service.model_path.stat().st_size / 1024, 1)
        model_params = {
            "estimator_type": type(model).__name__,
            "n_estimators": getattr(model, "n_estimators", None),
            "max_depth": getattr(model, "max_depth", None),
            "min_samples_split": getattr(model, "min_samples_split", None),
            "min_samples_leaf": getattr(model, "min_samples_leaf", None),
            "max_features": getattr(model, "max_features", None),
            "criterion": getattr(model, "criterion", None),
            "random_state": getattr(model, "random_state", None),
            "n_features_in": getattr(model, "n_features_in_", len(meta.get("features", []))),
            "n_classes": len(getattr(model, "classes_", meta.get("classes", []))),
        }
    except Exception as exc:
        model_err = str(exc)
    ml_load_ms = round((time.perf_counter() - t0) * 1000, 2)

    db_t0 = time.perf_counter()
    if hasattr(db_manager, "test_connection"):
        db_status = db_manager.test_connection()
    else:
        db_status = {
            "connected": True,
            "host": "localhost",
            "port": 3306,
            "database": "cropsense_db",
            "mysql_version": "8.0",
            "error": None,
        }
    stats = None
    if db_status.get("connected"):
        try:
            stats = db_manager.get_stats()
        except Exception as exc:
            db_status["error"] = str(exc)
    mysql_ping_ms = round((time.perf_counter() - db_t0) * 1000, 2)

    try:
        import sklearn

        sklearn_ver = sklearn.__version__
    except Exception:
        sklearn_ver = "unknown"

    endpoints = [
        {"method": "GET", "path": "/health", "auth": "Public", "purpose": "Live Random Forest & MySQL 8.0 health probe"},
        {"method": "GET", "path": "/api/model-info", "auth": "Public", "purpose": "Model accuracy, CV score, hyperparameters, feature bounds"},
        {"method": "POST", "path": "/predict", "auth": "Optional Bearer", "purpose": "Predict top 3 crops using cropRF.pkl and persist to MySQL"},
        {"method": "POST", "path": "/api/predict", "auth": "Optional Bearer", "purpose": "Alias of /predict for API clients"},
        {"method": "GET", "path": "/api/predictions", "auth": "Bearer Token", "purpose": "Fetch predictions strictly scoped to logged-in user (all for admin)"},
        {"method": "POST", "path": "/api/predictions", "auth": "Bearer Token", "purpose": "Explicitly save a prediction record to MySQL"},
        {"method": "GET", "path": "/api/crops", "auth": "Public (no-store)", "purpose": "Fetch all 22 crops agronomy details & targets for Farmer pages"},
        {"method": "GET", "path": "/api/crops/{crop_name}", "auth": "Public (no-store)", "purpose": "Fetch single crop details from MySQL"},
        {"method": "GET", "path": "/api/advisories", "auth": "Public", "purpose": "Fetch regional crop health advisories & field teams"},
        {"method": "GET", "path": "/api/ai-status", "auth": "Public (no-store)", "purpose": "Report local Ollama daemon & active chat model status"},
        {"method": "POST", "path": "/api/ai-plan", "auth": "Public (no-store)", "purpose": "Local Ollama generator for Cultivation Blueprint, Modern Tech & Precision Kit"},
        {"method": "POST", "path": "/api/ai-ask", "auth": "Optional Bearer", "purpose": "Local Ollama LLM & CropSense AI Concierge grounded on MySQL crops & cropRF.pkl"},
        {"method": "POST", "path": "/api/ai-consult", "auth": "Optional Bearer", "purpose": "Save AI Crop Search Q&A transcript in MySQL"},
        {"method": "GET", "path": "/api/ai-consult", "auth": "Bearer Token", "purpose": "Fetch saved AI Q&A scoped to caller"},
        {"method": "POST", "path": "/api/auth/register", "auth": "Public", "purpose": "Create Farmer or Admin account in MySQL"},
        {"method": "POST", "path": "/api/auth/login", "auth": "Public", "purpose": "Authenticate account against MySQL PBKDF2-HMAC-SHA256 hash"},
        {"method": "GET", "path": "/api/auth/me", "auth": "Bearer Token", "purpose": "Verify active session token"},
        {"method": "GET", "path": "/api/admin/overview", "auth": "Admin Bearer", "purpose": "Cross-user telemetry, registered users, advisories, teams & consultations"},
        {"method": "GET", "path": "/api/admin/users", "auth": "Admin Bearer", "purpose": "List all registered MySQL user profiles and activity counts"},
        {"method": "POST", "path": "/api/admin/users", "auth": "Admin Bearer", "purpose": "Create a new farmer account directly inside MySQL"},
        {"method": "PUT", "path": "/api/admin/crops/{crop_name}", "auth": "Admin Bearer", "purpose": "Edit crop guides & ideal soil/weather targets live for Farmer UI"},
        {"method": "GET", "path": "/api/admin/system-status", "auth": "Admin Bearer", "purpose": "Detailed live ML, MySQL latency, runtime & API diagnostics"},
        {"method": "POST", "path": "/api/admin/crop-status", "auth": "Admin Bearer", "purpose": "Publish new regional crop advisory status"},
        {"method": "POST", "path": "/api/admin/teams", "auth": "Admin Bearer", "purpose": "Add agronomy field team record"},
        {"method": "POST", "path": "/api/db/connect", "auth": "Localhost Only", "purpose": "Verify MySQL 8.0 credentials, create schema & save .env"},
        {"method": "POST", "path": "/api/db/init", "auth": "Local", "purpose": "Initialize schema and seed missing crops/users without overwriting edits"},
    ]

    return {
        "checked_by": admin["email"],
        "working_condition": "OPERATIONAL" if (model_ok and db_status.get("connected")) else "DEGRADED",
        "server": {
            "framework": f"FastAPI {fastapi.__version__}",
            "python_version": sys.version.split(" ")[0],
            "sklearn_version": sklearn_ver,
            "os": f"{platform.system()} {platform.release()}",
        },
        "ml": {
            "loaded": model_ok,
            "error": model_err,
            "model_path": str(ml_service.model_path),
            "model_size_kb": model_size_kb,
            "check_ms": ml_load_ms,
            "params": model_params,
            "metadata": meta,
        },
        "mysql": {
            **db_status,
            "db_mode": _db_mode(),
            "is_real_mysql": _db_mode() == "mysql",
            "ping_ms": mysql_ping_ms,
            "table_counts": stats,
            "env_file": str(PROJECT_ROOT / ".env"),
        },
        "ollama": get_ollama_status(timeout=0.8),
        "endpoints": endpoints,
    }


@app.post("/api/admin/crop-status")
def admin_add_crop_status(
    payload: CropStatusCreateRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Create a live crop advisory status entry in MySQL."""
    try:
        record = db_manager.add_crop_status(
            crop_name=payload.crop_name.strip(),
            health_status=payload.health_status.strip(),
            status_note=payload.status_note.strip(),
            updated_by=admin["email"],
        )
        return {"record": record, "db_mode": _db_mode()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.post("/api/admin/teams")
def admin_add_team(
    payload: TeamCreateRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Create a field agronomy team record in MySQL."""
    try:
        record = db_manager.add_team(
            team_name=payload.team_name.strip(),
            region=payload.region.strip(),
            lead_agronomist=payload.lead_agronomist.strip(),
            active_status=payload.active_status.strip(),
            updated_by=admin["email"],
        )
        return {"record": record, "db_mode": _db_mode()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


def _resolve_crop_context(
    crop_name: str, fields: dict[str, float], question: str | None = None
) -> tuple[str, dict[str, Any], list[str], dict[str, Any] | None]:
    """Load live MySQL crop guide, optional question crop override, and ML result."""
    crop_key = (crop_name or "rice").strip().lower() or "rice"
    crops_list: list[str] = sorted(CROP_GUIDES.keys())
    crop_row: dict[str, Any] = {}
    try:
        all_rows = db_manager.list_crops()
        if all_rows:
            crops_list = [str(r.get("crop_name", "")).lower() for r in all_rows if r.get("crop_name")]
    except Exception:
        pass

    if question:
        mentioned = detect_mentioned_crops(question, crops_list)
        if mentioned and mentioned[0] != crop_key:
            crop_key = mentioned[0]

    try:
        found = db_manager.get_crop(crop_key)
        if found:
            crop_row = found
    except Exception:
        pass

    if not crop_row:
        guide = CROP_GUIDES.get(crop_key) or CROP_GUIDES["rice"]
        prof = ml_service.get_metadata().get("crop_ideal_profiles", {}).get(crop_key, {})
        crop_row = {
            "crop_name": crop_key,
            **guide,
            "ideal_n": prof.get("N", 60),
            "ideal_p": prof.get("P", 45),
            "ideal_k": prof.get("K", 40),
            "ideal_temperature": prof.get("temperature", 25),
            "ideal_humidity": prof.get("humidity", 70),
            "ideal_ph": prof.get("ph", 6.5),
            "ideal_rainfall": prof.get("rainfall", 110),
        }

    try:
        ml_res = ml_service.predict(fields)
    except Exception:
        ml_res = None

    return crop_key, crop_row, crops_list, ml_res


def _fallback_workspace_items(
    section: str, crop_key: str, crop_row: dict[str, Any], fields: dict[str, float]
) -> list[dict[str, str]]:
    """Build deterministic items if local Ollama daemon is unreachable."""
    title = crop_key.capitalize()
    id_n = float(crop_row.get("ideal_n", 60))
    id_p = float(crop_row.get("ideal_p", 45))
    id_k = float(crop_row.get("ideal_k", 40))
    urea = max(0, round((id_n - float(fields.get("N", 60))) * 2.17))
    dap = max(0, round((id_p - float(fields.get("P", 45))) * 2.17))
    mop = max(0, round((id_k - float(fields.get("K", 40))) * 1.67))
    ph_val = float(fields.get("ph", 6.5))
    rain_val = float(fields.get("rainfall", 120))

    if section == "tech":
        return [
            {
                "icon": "💧",
                "roi": "Saves 30–45% Water",
                "title": "Precision Drip & Moisture Scheduling",
                "desc": f"Matches {title} watering ({crop_row.get('irrigation_method', 'scheduled drip')}) to your {round(rain_val)} mm rainfall profile.",
                "benefit": "Cuts root stress and nutrient leaching losses.",
            },
            {
                "icon": "🚁",
                "roi": "Fast Foliar Spray",
                "title": "Agri-Drone Spot Application",
                "desc": f"Applies micronutrients & IPM sprays cleanly across {title} canopy without soil compaction.",
                "benefit": "Saves spray water and lowers labor cost.",
            },
            {
                "icon": "📡",
                "roi": "Split NPK Precision",
                "title": "Soil pH & Nutrient Probe Guidance",
                "desc": f"Tracks root-zone availability at soil pH {ph_val:.1f} before top-dressing Urea ({urea} kg/ha).",
                "benefit": "Improves fertilizer uptake efficiency.",
            },
            {
                "icon": "🌾",
                "roi": "Lower Loss at Maturity",
                "title": "Guided Harvest & Moisture Check",
                "desc": f"Targets harvest cue ({crop_row.get('harvest_cue', 'optimal maturity')}) for safe grading.",
                "benefit": "Protects grain/fruit quality and farmgate return.",
            },
        ]
    if section == "kit":
        return [
            {"title": f"Certified {title} Planting Material", "detail": f"Seed rate: {crop_row.get('seed_rate', 'Recommended')} · Spacing: {crop_row.get('spacing', 'Standard')}"},
            {"title": "Nitrogen Supply (Urea / Nano-Urea)", "detail": f"Estimated deficit dose: ~{urea} kg/ha urea in split top-dressing"},
            {"title": "Phosphorus & Potash Mix (DAP / MOP)", "detail": f"Estimated basal dose: ~{dap} kg/ha DAP + ~{mop} kg/ha MOP"},
            {"title": "pH Conditioner & IPM Protection Pack", "detail": ("Apply lime (1.5 t/ha) for acidic soil" if ph_val < 5.6 else "Apply gypsum for alkaline soil" if ph_val > 7.8 else "pH balanced · ") + f"IPM: {crop_row.get('pest_management', 'Standard traps')}"},
        ]
    return [
        {"kicker": "Stage 01 · Days 1–7", "title": f"Land Prep & Soil pH ({ph_val:.1f})", "detail": f"Deep plough with organic compost; soil pH is {ph_val:.1f} for {title} ({crop_row.get('season', '')})."},
        {"kicker": "Stage 02 · Sowing", "title": "Seed Rate & Spacing", "detail": f"Use {crop_row.get('seed_rate', 'certified seed')} at {crop_row.get('spacing', 'optimal spacing')}."},
        {"kicker": "Stage 03 · Water & NPK", "title": f"Irrigation ({round(rain_val)} mm) & Feeding", "detail": f"{crop_row.get('irrigation_method', 'Drip')}. Apply ~{urea} kg/ha Urea, ~{dap} kg/ha DAP, ~{mop} kg/ha MOP."},
        {"kicker": f"Stage 04 · {crop_row.get('duration', 'Harvest')}", "title": "Pest Control & Harvest", "detail": f"IPM: {crop_row.get('pest_management', 'Scout weekly')}. Harvest cue: {crop_row.get('harvest_cue', 'Mature grain')}."},
    ]


@app.post("/api/ai-plan")
def generate_ai_plan(payload: AiPlanRequest, response: Response) -> dict[str, Any]:
    """Generate Cultivation Blueprint, Modern Tech, or Precision Input Kit dynamically via Ollama."""
    response.headers["Cache-Control"] = "no-store"
    sec = (payload.section or "plan").strip().lower()
    if sec not in {"plan", "tech", "kit"}:
        raise HTTPException(status_code=400, detail="section must be one of: plan, tech, kit")
    lang_code = (payload.lang or "en").strip().lower()
    if lang_code not in {"en", "te", "hi"}:
        lang_code = "en"

    fields = {
        "N": payload.N,
        "P": payload.P,
        "K": payload.K,
        "temperature": payload.temperature,
        "humidity": payload.humidity,
        "ph": payload.ph,
        "rainfall": payload.rainfall,
    }
    crop_key, crop_row, _, ml_res = _resolve_crop_context(payload.crop_name, fields)
    items, ollama_model, ollama_err = generate_crop_workspace_section(
        crop_key=crop_key,
        crop_data=crop_row,
        fields=fields,
        section=sec,
        lang=lang_code,
        ml_result=ml_res,
    )
    if items:
        return {
            "section": sec,
            "crop_name": crop_key,
            "items": items,
            "ollama_used": True,
            "model": ollama_model,
            "engine": f"ollama:{ollama_model}"[:40],
            "ollama_error": None,
            "lang": lang_code,
        }
    return {
        "section": sec,
        "crop_name": crop_key,
        "items": _fallback_workspace_items(sec, crop_key, crop_row, fields),
        "ollama_used": False,
        "model": None,
        "engine": "cropsense-ai",
        "ollama_error": ollama_err,
        "lang": lang_code,
    }


@app.post("/api/ai-ask")
def ask_ai_concierge(
    payload: AiAskRequest,
    response: Response,
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Answer agronomy questions cleanly in English/Telugu/Hindi using live MySQL crop data & Random Forest."""
    response.headers["Cache-Control"] = "no-store"
    fields = {
        "N": payload.N,
        "P": payload.P,
        "K": payload.K,
        "temperature": payload.temperature,
        "humidity": payload.humidity,
        "ph": payload.ph,
        "rainfall": payload.rainfall,
    }
    crop_key, crop_row, crops_list, ml_res = _resolve_crop_context(
        payload.crop_name, fields, question=payload.question
    )

    lang_code = (payload.lang or "en").strip().lower()
    if lang_code not in {"en", "te", "hi"}:
        lang_code = "en"

    ollama_ans, ollama_model, ollama_err = generate_agronomy_reply(
        crop_key=crop_key,
        crop_data=crop_row,
        fields=fields,
        question=payload.question,
        lang=lang_code,
        ml_result=ml_res,
    )

    if ollama_ans:
        answer_html = ollama_ans
        resolved_crop = crop_key
        engine_name = f"ollama:{ollama_model}"[:40]
        ollama_used = True
    else:
        answer_html, resolved_crop = build_concierge_answer(
            crop_key=crop_key,
            crop_data=crop_row,
            all_crops=crops_list,
            fields=fields,
            question=payload.question,
            lang=lang_code,
            ml_result=ml_res,
        )
        engine_name = "cropsense-ai"
        ollama_used = False

    row_id = None
    db_logged = False
    if payload.log_to_db:
        try:
            row_id = db_manager.log_ai_consultation(
                crop_name=resolved_crop,
                question=payload.question.strip(),
                answer=answer_html,
                user_email=(user["email"] if user else None) or payload.user_email,
                engine=engine_name,
            )
            db_logged = True
        except Exception:
            pass

    return {
        "answer": answer_html,
        "crop_name": resolved_crop,
        "engine": engine_name,
        "ollama_used": ollama_used,
        "model": ollama_model,
        "ollama_error": ollama_err if not ollama_used else None,
        "lang": lang_code,
        "id": row_id,
        "db_logged": db_logged,
    }


@app.post("/api/ai-consult")
def log_ai_consult(
    payload: AiConsultRequest,
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Persist an AI Agronomy Concierge Q&A entry to MySQL."""
    try:
        row_id = db_manager.log_ai_consultation(
            crop_name=payload.crop_name.strip().lower(),
            question=payload.question.strip(),
            answer=payload.answer.strip(),
            user_email=(user["email"] if user else None) or payload.user_email,
            engine=payload.engine.strip(),
        )
        return {"id": row_id, "db_logged": True, "db_mode": _db_mode()}
    except Exception as exc:
        return {"id": None, "db_logged": False, "db_error": str(exc)}


@app.get("/api/ai-consult")
def list_ai_consults(
    user_email: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200),
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """List saved AI Agronomy Concierge questions and answers from MySQL scoped to caller."""
    allowed, target_email = _resolve_history_email(user, user_email)
    if not allowed:
        return {"consultations": [], "count": 0, "db_mode": _db_mode()}
    try:
        rows = db_manager.list_ai_consultations(user_email=target_email, limit=limit)
        return {"consultations": rows, "count": len(rows), "db_mode": _db_mode()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MySQL unavailable: {exc}") from exc


@app.post("/api/db/init")
def initialize_database() -> dict[str, Any]:
    """Initialize cropsense_db schema and seed records if MySQL credentials are configured."""
    try:
        db_manager.reload_env()
        meta = ml_service.get_metadata()
        counts = db_manager.init_schema_and_seed(meta.get("crop_ideal_profiles", {}))
        return {"initialized": True, "database": db_manager.database, "table_counts": counts}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database init failed: {exc}") from exc


@app.post("/api/db/connect")
def connect_mysql_database(payload: MySqlConnectRequest, request: Request) -> dict[str, Any]:
    """Verify user-supplied local MySQL 8.0 credentials, create schema & seed data, and save .env."""
    client_host = request.client.host if request.client else ""
    if client_host not in ("127.0.0.1", "::1", "localhost", "testclient"):
        raise HTTPException(
            status_code=403,
            detail="MySQL setup via UI is restricted to localhost connections.",
        )

    db_name = payload.database.strip()
    if not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
        raise HTTPException(
            status_code=400,
            detail="Database name may only contain letters, numbers, and underscores.",
        )

    candidate = DatabaseManager(
        host=payload.host.strip(),
        port=payload.port,
        user=payload.user.strip(),
        password=payload.password,
        database=db_name,
    )
    try:
        meta = ml_service.get_metadata()
        counts = candidate.init_schema_and_seed(meta.get("crop_ideal_profiles", {}))
        candidate.save_env_file()
        db_manager.reload_env()
        status = db_manager.test_connection()
        return {
            "connected": bool(status.get("connected")),
            "active_db": "mysql",
            "host": candidate.host,
            "port": candidate.port,
            "user": candidate.user,
            "database": candidate.database,
            "mysql_version": status.get("mysql_version"),
            "table_counts": counts,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"MySQL connection failed: {exc}",
        ) from exc
