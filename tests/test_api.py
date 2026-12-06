"""Automated tests for CropSense ML inference, FastAPI endpoints, and auth/DB wiring."""

from __future__ import annotations

from fastapi.testclient import TestClient

import backend.app as backend_app
import main
from db.database import hash_password, verify_password

client = TestClient(main.app)


def test_password_hashing_roundtrip() -> None:
    hashed = hash_password("farmer123")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("farmer123", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_root_serves_connected_html() -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Seed · Rain · Sun" in resp.text
    assert "CropSense" in resp.text


def test_health_reports_model_loaded() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_loaded"] is True
    assert body["classes_count"] == 22
    assert body["test_accuracy"] >= 0.99


def test_predict_rice_and_banana_from_notebook() -> None:
    rice_payload = {
        "N": 90,
        "P": 42,
        "K": 43,
        "temperature": 20.88,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 202.94,
        "log_to_db": False,
    }
    r1 = client.post("/predict", json=rice_payload)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["crop"] == "rice"
    assert d1["confidence"] > 0.70
    assert len(d1["alternatives"]) == 2
    assert len(d1["top_3"]) == 3
    assert d1["top_3"][0]["crop"] == "rice"
    assert d1["out_of_range"] == []

    # Exact manual test input from Cell 22 of RAndom_forest_crop.ipynb
    cell22_payload = {
        "N": 90,
        "P": 70,
        "K": 60,
        "temperature": 50,
        "humidity": 40,
        "ph": 30,
        "rainfall": 70,
        "log_to_db": False,
    }
    r2 = client.post("/predict", json=cell22_payload)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["crop"] == "banana"
    assert d2["status"] == "OUT_OF_RANGE"
    assert len(d2["top_3"]) == 3
    assert len(d2["out_of_range"]) >= 2
    assert len(d2["warnings"]) >= 2

    # High / unlimited user inputs (pH=14, temperature=100, unlimited NPK/humidity/rainfall)
    unlimited_payload = {
        "N": 1200,
        "P": 850,
        "K": 1500,
        "temperature": 100,
        "humidity": 350,
        "ph": 14,
        "rainfall": 4500,
        "log_to_db": False,
    }
    r3 = client.post("/predict", json=unlimited_payload)
    assert r3.status_code == 200
    d3 = r3.json()
    assert len(d3["top_3"]) == 3
    assert len(d3["alternatives"]) == 2
    assert d3["is_unusual"] is True

    # Unusual multivariate combination inside individual bounds is flagged instead of HIGH confidence
    unusual_combo = {
        "N": 130,
        "P": 135,
        "K": 200,
        "temperature": 12,
        "humidity": 16,
        "ph": 3.8,
        "rainfall": 295,
        "log_to_db": False,
    }
    r4 = client.post("/predict", json=unusual_combo)
    assert r4.status_code == 200
    d4 = r4.json()
    assert d4["out_of_range"] == []
    assert d4["status"] == "UNUSUAL_COMBINATION"
    assert d4["is_unusual"] is True
    assert d4["confidence_level"] == "UNUSUAL"
    assert len(d4["warnings"]) >= 1

    # Model metadata exposes classifier comparison, class-wise metrics, stability & Option B caps
    meta_resp = client.get("/api/model-info")
    assert meta_resp.status_code == 200
    meta = meta_resp.json()
    assert len(meta["classifier_comparison"]) >= 5
    assert len(meta["class_wise_metrics"]) == 22
    assert "perturbation_5pct" in meta["stability_analysis"]
    assert meta["input_caps"]["N"] == [0.0, 250.0]


def test_crops_catalog_endpoint() -> None:
    resp = client.get("/api/crops")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 22
    names = {c["crop_name"] for c in body["crops"]}
    assert "rice" in names and "coffee" in names


def test_public_advisories_endpoint() -> None:
    resp = client.get("/api/advisories")
    assert resp.status_code == 200
    body = resp.json()
    assert "crop_statuses" in body and "teams" in body
    assert len(body["crop_statuses"]) >= 1


def test_auth_and_admin_flow_with_mock_db(monkeypatch) -> None:
    class FakeDb:
        def __init__(self) -> None:
            self.users = {
                "raghav24@gmail.com": {
                    "id": 3,
                    "full_name": "Raghav Admin",
                    "email": "raghav24@gmail.com",
                    "role": "admin",
                    "region": "Hyderabad HQ",
                    "preferred_lang": "en",
                }
            }
            self.tokens = {
                "tok-admin": self.users["raghav24@gmail.com"],
                "tok-rogue-admin": {"id": 99, "full_name": "Rogue", "email": "other-admin@cropsense.in", "role": "admin"},
            }
            self.preds = []
            self.statuses = []
            self.teams = []

        def register_user(self, full_name: str, email: str, password: str = "", role: str = "farmer", region: str = "", preferred_lang: str = "en"):
            if role == "admin":
                raise PermissionError("Admin registration disabled")
            if not password or len(password.strip()) < 4:
                raise ValueError("Password must be at least 4 characters.")
            u = {"id": 9, "full_name": full_name, "email": email, "password": password.strip(), "role": "farmer", "region": region, "preferred_lang": preferred_lang}
            self.users[email.lower()] = u
            self.tokens["tok-farmer-new"] = u
            return {k: v for k, v in u.items() if k != "password"}, "tok-farmer-new"

        def authenticate_user(self, email: str, password: str = "", role: str | None = None):
            u = self.users.get(email.lower())
            if not u:
                raise PermissionError("Invalid credentials")
            expected_pw = "raghav123456" if u["role"] == "admin" else u.get("password")
            if not password or password != expected_pw:
                raise PermissionError("Invalid credentials")
            if role and u["role"] != role:
                raise PermissionError("Role mismatch")
            tok = "tok-admin" if u["role"] == "admin" else "tok-farmer-new"
            return {k: v for k, v in u.items() if k != "password"}, tok

        def get_user_by_token(self, token: str | None):
            return self.tokens.get(token)

        def log_prediction(self, **kwargs):
            self.preds.append(kwargs)
            return len(self.preds)

        def list_predictions(self, user_email=None, limit=30):
            return self.preds[:limit]

        def add_crop_status(self, crop_name, health_status, status_note, updated_by):
            rec = {"id": len(self.statuses) + 1, "crop_name": crop_name, "health_status": health_status, "status_note": status_note, "updated_by": updated_by}
            self.statuses.append(rec)
            return rec

        def list_crop_statuses(self, limit=30):
            return self.statuses[:limit]

        def add_team(self, team_name, region, lead_agronomist, active_status, updated_by):
            rec = {"id": len(self.teams) + 1, "team_name": team_name, "region": region, "lead_agronomist": lead_agronomist, "active_status": active_status, "updated_by": updated_by}
            self.teams.append(rec)
            return rec

        def list_teams(self, limit=30):
            return self.teams[:limit]

        def log_ai_consultation(self, crop_name, question, answer, user_email=None, engine="smart-engine"):
            self.consults = getattr(self, "consults", [])
            self.consults.insert(0, {"id": len(self.consults) + 1, "crop_name": crop_name, "question": question, "answer": answer, "user_email": user_email, "engine": engine})
            return len(self.consults)

        def list_ai_consultations(self, user_email=None, limit=30):
            return getattr(self, "consults", [])[:limit]

        def get_stats(self):
            return {"users": 1, "predictions": len(self.preds), "crop_statuses": len(self.statuses), "teams": len(self.teams)}

    fake = FakeDb()
    monkeypatch.setattr(backend_app, "db_manager", fake)

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "raghav24@gmail.com", "password": "raghav123456", "role": "admin"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    pred_resp = client.post(
        "/predict",
        headers=headers,
        json={"N": 90, "P": 42, "K": 43, "temperature": 20.88, "humidity": 82, "ph": 6.5, "rainfall": 202.94},
    )
    assert pred_resp.status_code == 200
    assert pred_resp.json()["db_logged"] is True
    assert pred_resp.json()["prediction_id"] == 1
    assert fake.preds[0]["user_email"] == "raghav24@gmail.com"

    status_resp = client.post(
        "/api/admin/crop-status",
        headers=headers,
        json={"crop_name": "rice", "health_status": "Optimal", "status_note": "Good monsoon moisture"},
    )
    assert status_resp.status_code == 200

    overview_resp = client.get("/api/admin/overview", headers=headers)
    assert overview_resp.status_code == 200
    assert len(overview_resp.json()["crop_statuses"]) == 1

    ai_post = client.post(
        "/api/ai-consult",
        headers=headers,
        json={
            "crop_name": "rice",
            "question": "Best irrigation schedule?",
            "answer": "Alternate wetting and drying.",
            "engine": "smart-engine",
        },
    )
    assert ai_post.status_code == 200
    assert ai_post.json()["db_logged"] is True
    assert ai_post.json()["db_mode"] == "mysql"

    ai_get = client.get("/api/ai-consult?limit=5", headers=headers)
    assert ai_get.status_code == 200
    assert ai_get.json()["count"] == 1
    assert ai_get.json()["consultations"][0]["crop_name"] == "rice"

    # Admin self-registration is blocked, and non-designated admin emails cannot pass require_admin
    reg_admin = client.post(
        "/api/auth/register",
        json={"full_name": "Fake Admin", "email": "other@cropsense.in", "password": "pass1234", "role": "admin"},
    )
    assert reg_admin.status_code == 403

    rogue_overview = client.get("/api/admin/overview", headers={"Authorization": "Bearer tok-rogue-admin"})
    assert rogue_overview.status_code == 403

    # Farmers require a password when registering and logging in via MySQL
    f_reg_bad = client.post(
        "/api/auth/register",
        json={"full_name": "Kiran Farmer", "email": "kiran@farm.in", "role": "farmer"},
    )
    assert f_reg_bad.status_code == 400

    f_reg = client.post(
        "/api/auth/register",
        json={"full_name": "Kiran Farmer", "email": "kiran@farm.in", "password": "kiran1234", "role": "farmer"},
    )
    assert f_reg.status_code == 200
    assert f_reg.json()["user"]["role"] == "farmer"

    f_login_bad = client.post(
        "/api/auth/login",
        json={"email": "kiran@farm.in", "password": "wrong", "role": "farmer"},
    )
    assert f_login_bad.status_code == 401

    f_login = client.post(
        "/api/auth/login",
        json={"email": "kiran@farm.in", "password": "kiran1234", "role": "farmer"},
    )
    assert f_login.status_code == 200
    assert f_login.json()["user"]["email"] == "kiran@farm.in"



def test_multipage_frontend_routes_and_assets() -> None:
    pages = [
        ("/", "Seed · Rain · Sun"),
        ("/index.html", "CropSense"),
        ("/crop-recommendation", "Best 3"),
        ("/crop-recommendation.html", "pH"),
        ("/ai-crop-search", "AI Crop Search"),
        ("/ai-crop-search.html", "CropSense"),
        ("/login", "CROPSENSE"),
        ("/login.html", "FARMER"),
        ("/dashboard", "Today"),
        ("/dashboard.html", "Your Field Values"),
        ("/admin", "Admin Operations Hub"),
        ("/admin-ml", "ML Model Details"),
        ("/admin-api", "Working Condition"),
        ("/admin-crops", "22-Crop Editor"),
    ]
    for route, needle in pages:
        resp = client.get(route)
        assert resp.status_code == 200, f"Expected 200 on {route}"
        assert needle in resp.text, f"Expected '{needle}' in {route}"

    for asset in (
        "/css/shared.css",
        "/css/admin.css",
        "/js/i18n.js",
        "/js/shared-header.js",
        "/js/crops-data.js",
        "/js/admin-common.js",
    ):
        resp = client.get(asset)
        assert resp.status_code == 200, f"Expected 200 on {asset}"


def test_db_connect_validation_rejects_bad_db_name() -> None:
    resp = client.post(
        "/api/db/connect",
        json={
            "host": "localhost",
            "port": 3306,
            "user": "root",
            "password": "",
            "database": "bad-name;DROP TABLE users",
        },
    )
    assert resp.status_code == 400


def test_user_scoped_history_isolation(monkeypatch) -> None:
    class ScopedMockDb:
        def __init__(self) -> None:
            self.users = {
                "tok-alice": {"id": 1, "full_name": "Alice", "email": "alice@farm.in", "role": "farmer", "region": "Warangal"},
                "tok-bob": {"id": 2, "full_name": "Bob", "email": "bob@farm.in", "role": "farmer", "region": "Nizamabad"},
                "tok-adm": {"id": 3, "full_name": "Raghav Admin", "email": "raghav24@gmail.com", "role": "admin", "region": "HQ"},
            }
            self.preds = [
                {"id": 1, "user_email": "alice@farm.in", "predicted_crop": "coffee", "confidence_score": 0.91},
                {"id": 2, "user_email": "bob@farm.in", "predicted_crop": "rice", "confidence_score": 0.95},
            ]
            self.consults = [
                {"id": 1, "user_email": "alice@farm.in", "crop_name": "coffee", "question": "Alice Q", "answer": "A1"},
                {"id": 2, "user_email": "bob@farm.in", "crop_name": "rice", "question": "Bob Q", "answer": "A2"},
            ]

        def get_user_by_token(self, token):
            return self.users.get(token)

        def list_predictions(self, user_email=None, limit=30):
            if user_email:
                return [p for p in self.preds if p["user_email"].lower() == user_email.lower()][:limit]
            return self.preds[:limit]

        def list_ai_consultations(self, user_email=None, limit=30):
            if user_email:
                return [c for c in self.consults if c["user_email"].lower() == user_email.lower()][:limit]
            return self.consults[:limit]

    monkeypatch.setattr(backend_app, "db_manager", ScopedMockDb())

    # Anonymous request without user_email gets empty list
    anon = client.get("/api/predictions")
    assert anon.status_code == 200
    assert anon.json()["predictions"] == []

    # Farmer Alice cannot read Bob's predictions even when passing ?user_email=bob@farm.in
    alice_p = client.get(
        "/api/predictions?user_email=bob@farm.in",
        headers={"Authorization": "Bearer tok-alice"},
    )
    assert alice_p.status_code == 200
    assert [r["user_email"] for r in alice_p.json()["predictions"]] == ["alice@farm.in"]

    # Farmer Bob only gets Bob's AI consultations
    bob_a = client.get(
        "/api/ai-consult?user_email=alice@farm.in",
        headers={"Authorization": "Bearer tok-bob"},
    )
    assert bob_a.status_code == 200
    assert [r["user_email"] for r in bob_a.json()["consultations"]] == ["bob@farm.in"]

    # Admin can inspect all predictions across users
    adm_p = client.get(
        "/api/predictions",
        headers={"Authorization": "Bearer tok-adm"},
    )
    assert adm_p.status_code == 200
    assert len(adm_p.json()["predictions"]) == 2


def test_admin_crop_edit_and_system_status(monkeypatch) -> None:
    class AdminCropMockDb:
        def __init__(self) -> None:
            self.users = {
                "tok-farmer": {"id": 1, "full_name": "Farmer", "email": "farmer@farm.in", "role": "farmer"},
                "tok-admin": {"id": 2, "full_name": "Raghav Admin", "email": "raghav24@gmail.com", "role": "admin"},
            }
            self.crops = {
                "rice": {
                    "crop_name": "rice",
                    "season": "Kharif / Monsoon",
                    "duration": "110-140 days",
                    "seed_rate": "30-40 kg/ha",
                    "spacing": "20 x 15 cm",
                    "irrigation_method": "AWD",
                    "pest_management": "Neem IPM",
                    "harvest_cue": "85% golden panicles",
                    "tech_category": "paddy",
                    "ideal_n": 90.0,
                    "ideal_p": 42.0,
                    "ideal_k": 43.0,
                    "ideal_temperature": 23.7,
                    "ideal_humidity": 82.3,
                    "ideal_ph": 6.4,
                    "ideal_rainfall": 236.2,
                }
            }

        def get_user_by_token(self, token):
            return self.users.get(token)

        def list_crops(self):
            return list(self.crops.values())

        def get_crop(self, crop_name):
            return self.crops.get(crop_name.lower())

        def update_crop(self, crop_name, updates):
            row = self.crops.get(crop_name.lower())
            if not row:
                return None
            row.update(updates)
            return row

        def get_stats(self):
            return {"users": 2, "crops": len(self.crops), "predictions": 0, "crop_statuses": 0, "teams": 0, "ai_consultations": 0, "sessions": 2}

    monkeypatch.setattr(backend_app, "db_manager", AdminCropMockDb())

    # Farmers cannot edit crops or view admin system-status
    f_edit = client.put(
        "/api/admin/crops/rice",
        headers={"Authorization": "Bearer tok-farmer"},
        json={"season": "Hacked"},
    )
    assert f_edit.status_code == 403

    f_sys = client.get(
        "/api/admin/system-status",
        headers={"Authorization": "Bearer tok-farmer"},
    )
    assert f_sys.status_code == 403

    # Admin updates Rice details and Farmer /api/crops immediately reflects them
    adm_edit = client.put(
        "/api/admin/crops/rice",
        headers={"Authorization": "Bearer tok-admin"},
        json={"season": "Kharif & Rabi Updated", "ideal_ph": 6.65, "tech_category": "paddy"},
    )
    assert adm_edit.status_code == 200
    assert adm_edit.json()["updated"] is True
    assert adm_edit.json()["crop"]["season"] == "Kharif & Rabi Updated"

    farmer_crops = client.get("/api/crops")
    assert farmer_crops.status_code == 200
    assert farmer_crops.headers.get("cache-control") == "no-store"
    assert farmer_crops.json()["crops"][0]["season"] == "Kharif & Rabi Updated"
    assert farmer_crops.json()["crops"][0]["ideal_ph"] == 6.65

    sys_resp = client.get("/api/admin/system-status", headers={"Authorization": "Bearer tok-admin"})
    assert sys_resp.status_code == 200
    sys_data = sys_resp.json()
    assert sys_data["working_condition"] == "OPERATIONAL"
    assert sys_data["ml"]["loaded"] is True
    assert sys_data["ml"]["params"]["n_classes"] == 22
    assert "ollama" in sys_data
    assert len(sys_data["endpoints"]) >= 16

    ai_status = client.get("/api/ai-status")
    assert ai_status.status_code == 200
    assert "running" in ai_status.json()
    assert "configured_model" in ai_status.json()

    # When local Ollama is offline, /api/ai-ask falls back cleanly in en / te / hi
    monkeypatch.setattr(backend_app, "generate_agronomy_reply", lambda **kw: (None, None, "mocked offline"))
    for lang_code, expected_marker in [("en", "Nitrogen"), ("te", "నత్రజని"), ("hi", "नाइट्रोजन")]:
        ask_resp = client.post(
            "/api/ai-ask",
            json={
                "crop_name": "rice",
                "question": "How much NPK fertilizer and Urea do I need?",
                "lang": lang_code,
                "N": 40,
                "P": 25,
                "K": 30,
                "ph": 6.2,
                "temperature": 24,
                "humidity": 80,
                "rainfall": 200,
                "log_to_db": False,
            },
        )
        assert ask_resp.status_code == 200
        ask_data = ask_resp.json()
        assert ask_data["engine"] == "cropsense-ai"
        assert ask_data["ollama_used"] is False
        assert expected_marker in ask_data["answer"]


def test_ai_ask_prefers_local_ollama_when_available(monkeypatch) -> None:
    """When local Ollama responds, /api/ai-ask uses it directly and logs ollama:<model>."""
    logged_calls = []

    class OllamaMockDb:
        def list_crops(self):
            return [{"crop_name": "rice"}, {"crop_name": "cotton"}]

        def get_crop(self, crop_name):
            return {"crop_name": crop_name, "ideal_n": 118, "ideal_p": 46, "ideal_k": 20, "ideal_ph": 6.9}

        def log_ai_consultation(self, **kwargs):
            logged_calls.append(kwargs)
            return 77

    captured_prompt_args = {}

    def fake_ollama(**kwargs):
        captured_prompt_args.update(kwargs)
        return ("<b>Use alternate wetting</b>", "qwen3:4b", None)

    monkeypatch.setattr(backend_app, "db_manager", OllamaMockDb())
    monkeypatch.setattr(backend_app, "generate_agronomy_reply", fake_ollama)

    resp = client.post(
        "/api/ai-ask",
        json={
            "crop_name": "rice",
            "question": "What irrigation schedule works best for cotton?",
            "lang": "en",
            "N": 110,
            "P": 45,
            "K": 22,
            "ph": 6.8,
            "temperature": 26,
            "humidity": 78,
            "rainfall": 85,
            "log_to_db": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ollama_used"] is True
    assert data["model"] == "qwen3:4b"
    assert data["engine"] == "ollama:qwen3:4b"
    assert data["crop_name"] == "cotton"
    assert captured_prompt_args["crop_key"] == "cotton"
    assert data["db_logged"] is True
    assert data["id"] == 77
    assert logged_calls and logged_calls[0]["engine"] == "ollama:qwen3:4b"


def test_ai_plan_uses_ollama_and_falls_back(monkeypatch) -> None:
    """POST /api/ai-plan serves Ollama Cultivation Blueprint / Tech / Kit and falls back cleanly."""
    class PlanMockDb:
        def list_crops(self):
            return [{"crop_name": "rice"}, {"crop_name": "cotton"}]

        def get_crop(self, crop_name):
            return {
                "crop_name": crop_name,
                "season": "Kharif",
                "duration": "120 days",
                "seed_rate": "30 kg/ha",
                "spacing": "20 x 15 cm",
                "irrigation_method": "AWD",
                "pest_management": "Neem IPM",
                "harvest_cue": "Golden grains",
                "ideal_n": 90,
                "ideal_p": 42,
                "ideal_k": 43,
                "ideal_ph": 6.5,
                "ideal_rainfall": 200,
            }

    monkeypatch.setattr(backend_app, "db_manager", PlanMockDb())
    monkeypatch.setattr(
        backend_app,
        "generate_crop_workspace_section",
        lambda **kw: ([{"kicker": "Stage 01", "title": "Ollama Prep", "detail": "Deep plough"}], "qwen3:4b", None),
    )
    ok_resp = client.post("/api/ai-plan", json={"crop_name": "rice", "section": "plan", "lang": "en", "N": 40})
    assert ok_resp.status_code == 200
    ok_data = ok_resp.json()
    assert ok_data["ollama_used"] is True
    assert ok_data["model"] == "qwen3:4b"
    assert ok_data["items"][0]["title"] == "Ollama Prep"

    # Fallback when Ollama offline
    monkeypatch.setattr(backend_app, "generate_crop_workspace_section", lambda **kw: (None, None, "offline"))
    for sec in ("plan", "tech", "kit"):
        fb_resp = client.post("/api/ai-plan", json={"crop_name": "cotton", "section": sec, "lang": "en", "N": 45})
        assert fb_resp.status_code == 200
        fb_data = fb_resp.json()
        assert fb_data["ollama_used"] is False
        assert len(fb_data["items"]) >= 3


def test_ollama_cloud_api_key_and_bearer_auth(monkeypatch) -> None:
    """When OLLAMA_API_KEY is set on Vercel without a tunnel, Ollama Cloud (https://ollama.com) is used."""
    import io
    import json as json_mod
    import urllib.request
    import backend.ollama_service as osvc

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("OLLAMA_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("OLLAMA_API_KEY", "test-secret-ollama-key")
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    # Prevent local .env from overriding monkeypatched env vars
    monkeypatch.setattr(osvc, "ENV_PATH", osvc.PROJECT_ROOT / "__nonexistent_test_env__")

    seen_requests: list[tuple[str, str | None]] = []

    class DummyResp:
        def __init__(self, body: dict) -> None:
            self._raw = json_mod.dumps(body).encode("utf-8")

        def read(self) -> bytes:
            return self._raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req: urllib.request.Request, timeout: float = 10.0):
        auth_hdr = req.get_header("Authorization")
        seen_requests.append((req.full_url, auth_hdr))
        if req.full_url.endswith("/api/tags"):
            return DummyResp(
                {
                    "models": [
                        {"name": "kimi-k3", "size": 250 * 1024**3},
                        {"name": "glm-5.3-flash", "size": 305 * 1024**3},
                    ]
                }
            )
        return DummyResp({"message": {"content": "- Use AWD irrigation.\n- Apply basal NPK."}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    st = client.get("/api/ai-status")
    assert st.status_code == 200
    st_data = st.json()
    assert st_data["running"] is True
    assert st_data["mode"] == "cloud"
    assert st_data["api_key_configured"] is True
    assert st_data["url"] == "https://ollama.com"
    assert st_data["active_model"] == "glm-5.3-flash"

    ans, model_used, err = osvc.generate_agronomy_reply(
        crop_key="rice",
        crop_data={"ideal_n": 90, "ideal_p": 42, "ideal_k": 43, "ideal_ph": 6.5, "ideal_rainfall": 200},
        fields={"N": 80, "P": 40, "K": 40, "ph": 6.5, "temperature": 25, "humidity": 80, "rainfall": 200},
        question="Best irrigation tip?",
        lang="en",
    )
    assert err is None
    assert model_used == "glm-5.3-flash"
    assert ans and "AWD" in ans
    assert all(url.startswith("https://ollama.com/") and hdr == "Bearer test-secret-ollama-key" for url, hdr in seen_requests)

    # Markdown table separator rows and schema headers should be filtered cleanly
    parsed = osvc._parse_pipe_lines(
        "| Stage Name | Title | Practical action |\n"
        "| --- | --- | --- |\n"
        "| Stage 01 | Land Prep | Plough and add FYM |\n"
        "| Stage 02 | Sowing | Use SRI 20x15 cm |"
    )
    assert parsed == [["Stage 01", "Land Prep", "Plough and add FYM"], ["Stage 02", "Sowing", "Use SRI 20x15 cm"]]

    colon_pipe = osvc._parse_pipe_lines(
        "| Seed & Spacing: 25-30 kg/ha at 20 x 15 cm |\n"
        "| Nitrogen: 0 kg/ha Urea (sufficient) |"
    )
    assert colon_pipe == [
        ["Seed & Spacing", "25-30 kg/ha at 20 x 15 cm"],
        ["Nitrogen", "0 kg/ha Urea (sufficient)"],
    ]

    single_line_kit = osvc._parse_pipe_lines(
        "Seed & Spacing: 25-30 kg/ha | Urea: 0 kg/ha | DAP & MOP: ~12 kg/ha DAP"
    )
    assert single_line_kit == [
        ["Seed & Spacing", "25-30 kg/ha"],
        ["Urea", "0 kg/ha"],
        ["DAP & MOP", "~12 kg/ha DAP"],
    ]


def test_grounding_facts_never_inverts_npk_or_omits_deficits() -> None:
    """Verify exact N/P/K high/low comparisons and kg/ha fertilizer estimates are explicitly grounded."""
    import backend.ollama_service as osvc

    apple_data = {
        "season": "Temperate Perennial",
        "duration": "140-170 days post-bloom",
        "seed_rate": "High-density M9 clonal rootstock (2,200/ha)",
        "spacing": "3.0 x 1.5 m",
        "irrigation_method": "Micro-drip + anti-hail net trellis",
        "pest_management": "Scab & codling moth - pheromone dispensers + forecast spraying",
        "harvest_cue": "Crisp starch-iodine score & vibrant skin blush",
        "ideal_n": 20.8,
        "ideal_p": 134.22,
        "ideal_k": 199.89,
        "ideal_temperature": 22.63,
        "ideal_ph": 5.93,
        "ideal_rainfall": 112.65,
    }
    facts, summary = osvc._grounding_facts(
        crop_key="apple",
        crop_data=apple_data,
        fields={"N": 80, "P": 48, "K": 40, "ph": 6.4, "temperature": 23.7, "humidity": 82, "rainfall": 236},
    )
    assert summary["urea_kg"] == 0
    assert summary["dap_kg"] == 187
    assert summary["mop_kg"] == 267
    assert "HIGH / SUFFICIENT (+59 above target; 0 kg/ha Urea needed)" in facts
    assert "LOW / DEFICIT (apply ~187 kg/ha DAP)" in facts
    assert "LOW / DEFICIT (apply ~267 kg/ha MOP)" in facts
    assert "IPM): Scab & codling moth" in facts


def test_admin_users_list_and_create(monkeypatch, tmp_path) -> None:
    """Admin can list all registered users and create new farmer accounts into DB."""
    from db.sqlite_fallback import SqliteFallbackManager

    sdb = SqliteFallbackManager(db_path=tmp_path / "admin_users_test.sqlite3")
    monkeypatch.setattr(backend_app, "db_manager", sdb)

    adm_login = client.post(
        "/api/auth/login",
        json={"email": "raghav24@gmail.com", "password": "raghav123456", "role": "admin"},
    )
    assert adm_login.status_code == 200
    hdrs = {"Authorization": f"Bearer {adm_login.json()['token']}"}

    created = client.post(
        "/api/admin/users",
        headers=hdrs,
        json={
            "full_name": "Kisan Rao",
            "email": "kisanrao@cropsense.in",
            "password": "pass1234",
            "region": "Karimnagar, Telangana",
            "preferred_lang": "te",
        },
    )
    assert created.status_code == 200
    assert created.json()["user"]["region"] == "Karimnagar, Telangana"

    users_resp = client.get("/api/admin/users", headers=hdrs)
    assert users_resp.status_code == 200
    emails = {u["email"]: u for u in users_resp.json()["users"]}
    assert "kisanrao@cropsense.in" in emails
    assert "password_hash" not in emails["kisanrao@cropsense.in"]

    ov = client.get("/api/admin/overview", headers=hdrs).json()
    assert any(u["email"] == "kisanrao@cropsense.in" for u in ov["users"])

