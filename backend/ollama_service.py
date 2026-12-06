"""Local Ollama LLM client for CropSense AI Agronomy Concierge."""

from __future__ import annotations

import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

_DEFAULT_URL = "http://127.0.0.1:11434"
_EMBED_HINTS = ("embed", "bge", "minilm", "nomic-embed")
_LANG_NAMES = {
    "en": "English",
    "te": "Telugu (తెలుగు script)",
    "hi": "Hindi (हिन्दी Devanagari script)",
}


def _is_unreachable_vercel_local(url: str) -> bool:
    """Skip pointless localhost TCP waits when deployed in Vercel serverless without a public tunnel."""
    if not os.getenv("VERCEL"):
        return False
    low = (url or "").lower()
    return "127.0.0.1" in low or "localhost" in low


def _reload_config() -> tuple[str, str, float]:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=True)
    url = os.getenv("OLLAMA_URL", _DEFAULT_URL).strip().rstrip("/") or _DEFAULT_URL
    model = os.getenv("OLLAMA_MODEL", "").strip()
    try:
        timeout_s = max(5.0, float(os.getenv("OLLAMA_TIMEOUT", "24")))
    except ValueError:
        timeout_s = 24.0
    return url, model, timeout_s


def list_installed_models(base_url: str | None = None, timeout: float = 1.5) -> list[dict[str, Any]]:
    """Query local Ollama /api/tags endpoint for available models."""
    cfg_url, _, _ = _reload_config()
    url = (base_url or cfg_url).rstrip("/")
    req = urllib.request.Request(f"{url}/api/tags", method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = []
    for item in data.get("models", []):
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        size_bytes = int(item.get("size", 0) or 0)
        models.append(
            {
                "name": name,
                "size_gb": round(size_bytes / (1024**3), 2) if size_bytes else None,
                "size_bytes": size_bytes,
            }
        )
    return models


def choose_candidate_models(
    installed: list[dict[str, Any]], preferred: str = ""
) -> list[str]:
    """Order installed chat-capable models: explicit OLLAMA_MODEL first, then safe fast models (<=5.5 GB)."""
    chat_models = [
        m for m in installed if not any(h in m["name"].lower() for h in _EMBED_HINTS)
    ]
    chat_models.sort(key=lambda m: (int(m.get("size_bytes") or 0) or 10**12, m["name"]))

    ordered: list[str] = []
    pref = preferred.strip()
    if pref:
        for m in chat_models:
            if m["name"] == pref or m["name"].split(":")[0] == pref:
                if m["name"] not in ordered:
                    ordered.append(m["name"])
    # Skip heavy >5.5 GB models (e.g. 8+ GB weights that trigger CUDA OOM on 4-6 GB GPUs) when smaller models exist
    fast_limit = int(5.5 * (1024**3))
    small_models = [m for m in chat_models if int(m.get("size_bytes") or 0) <= fast_limit]
    pool = small_models if (small_models or ordered) else chat_models
    for m in pool:
        if m["name"] not in ordered:
            ordered.append(m["name"])
    return ordered


def get_ollama_status(timeout: float = 1.2) -> dict[str, Any]:
    """Return live status of the local Ollama daemon and configured model."""
    url, configured, _ = _reload_config()
    if _is_unreachable_vercel_local(url):
        return {
            "running": False,
            "url": url,
            "configured_model": configured or None,
            "active_model": None,
            "models": [],
            "details": [],
            "error": "Local Ollama (127.0.0.1) is offline on Vercel cloud unless OLLAMA_URL points to a public tunnel.",
        }
    try:
        installed = list_installed_models(url, timeout=timeout)
        candidates = choose_candidate_models(installed, preferred=configured)
        return {
            "running": True,
            "url": url,
            "configured_model": configured or None,
            "active_model": candidates[0] if candidates else None,
            "models": [m["name"] for m in installed],
            "details": installed,
            "error": None,
        }
    except Exception as exc:
        return {
            "running": False,
            "url": url,
            "configured_model": configured or None,
            "active_model": None,
            "models": [],
            "details": [],
            "error": str(exc),
        }


def format_llm_markdown_to_html(text: str) -> str:
    """Sanitize raw LLM markdown/plain response into compact chat-bubble HTML."""
    cleaned = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S | re.I).strip()
    if not cleaned:
        return ""
    safe = html.escape(cleaned)
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", safe)
    lines: list[str] = []
    for raw_line in safe.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^[-*•]\s+", line):
            line = "• " + re.sub(r"^[-*•]\s+", "", line)
        elif re.match(r"^\d+\.\s+", line):
            line = "• " + re.sub(r"^\d+\.\s+", "", line)
        lines.append(line)
    return "<br>".join(lines)


def _build_system_prompt(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    fields: dict[str, float],
    lang: str,
    ml_result: dict[str, Any] | None,
) -> str:
    n_val = float(fields.get("N", 90))
    p_val = float(fields.get("P", 42))
    k_val = float(fields.get("K", 43))
    ph_val = float(fields.get("ph", 6.5))
    temp_val = float(fields.get("temperature", 25.0))
    hum_val = float(fields.get("humidity", 70.0))
    rain_val = float(fields.get("rainfall", 120.0))

    id_n = float(crop_data.get("ideal_n", 60))
    id_p = float(crop_data.get("ideal_p", 45))
    id_k = float(crop_data.get("ideal_k", 40))
    id_ph = float(crop_data.get("ideal_ph", 6.5))
    id_rain = float(crop_data.get("ideal_rainfall", 110))

    urea_kg = max(0, round((id_n - n_val) * 2.17))
    dap_kg = max(0, round((id_p - p_val) * 2.17))
    mop_kg = max(0, round((id_k - k_val) * 1.67))

    top_ml = ""
    if ml_result and ml_result.get("top_3"):
        top_ml = ", ".join(
            f"{t['crop']} ({round(float(t['confidence']) * 100)}%)"
            for t in ml_result["top_3"][:3]
        )

    lang_name = _LANG_NAMES.get(lang, "English")
    return (
        f"You are CropSense AI Agronomy Concierge. Internal reasoning (if any) must be ultra-brief English (<=20 words). "
        f"Write ONLY the practical farmer answer strictly in {lang_name} using 3 to 5 concise bullet points (no preamble).\n"
        f"ACTIVE CROP: {crop_key} | Season: {crop_data.get('season', '')} | Cycle: {crop_data.get('duration', '')}\n"
        f"LIVE MYSQL GUIDE: Seed rate={crop_data.get('seed_rate', '')}; Spacing={crop_data.get('spacing', '')}; "
        f"Irrigation={crop_data.get('irrigation_method', '')}; IPM={crop_data.get('pest_management', '')}; Harvest={crop_data.get('harvest_cue', '')}.\n"
        f"FARMER FIELD READINGS: N={round(n_val)}, P={round(p_val)}, K={round(k_val)}, pH={ph_val:.1f}, "
        f"Temp={temp_val:.1f}C, Humidity={round(hum_val)}%, Rainfall={round(rain_val)}mm.\n"
        f"CROP IDEAL TARGETS: N={round(id_n)}, P={round(id_p)}, K={round(id_k)}, pH={id_ph:.1f}, Rainfall={round(id_rain)}mm.\n"
        f"COMPUTED DEFICIT FERTILIZER ESTIMATE: Urea ~{urea_kg} kg/ha, DAP ~{dap_kg} kg/ha, MOP ~{mop_kg} kg/ha.\n"
        + (f"RANDOM FOREST TOP-3 PREDICTIONS FOR THIS FIELD: {top_ml}." if top_ml else "")
    )


def generate_agronomy_reply(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    fields: dict[str, float],
    question: str,
    lang: str = "en",
    ml_result: dict[str, Any] | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Call local Ollama daemon and return (answer_html, model_used, error_msg)."""
    url, configured, timeout_s = _reload_config()
    if _is_unreachable_vercel_local(url):
        return None, None, "Local Ollama skipped on Vercel cloud"
    try:
        installed = list_installed_models(url, timeout=1.5)
    except Exception as exc:
        return None, None, f"Ollama unreachable at {url}: {exc}"

    candidates = choose_candidate_models(installed, preferred=configured)
    if not candidates:
        return None, None, "No chat models installed in Ollama."

    sys_prompt = _build_system_prompt(
        crop_key=crop_key,
        crop_data=crop_data,
        fields=fields,
        lang=lang,
        ml_result=ml_result,
    )
    user_prompt = question.strip()
    last_err = None

    for model_name in candidates:
        # Non-Latin Telugu tokenization needs slightly more reasoning/output budget
        token_cap = 2000 if lang == "te" else 1400
        payload = {
            "model": model_name,
            "stream": False,
            "keep_alive": "15m",
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {
                "temperature": 0.35,
                "num_ctx": 2048,
                "num_predict": token_cap,
            },
        }
        req = urllib.request.Request(
            f"{url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_content = str((data.get("message") or {}).get("content", "")).strip()
            formatted = format_llm_markdown_to_html(raw_content)
            if formatted:
                return formatted, model_name, None
            last_err = f"{model_name} returned empty content (done_reason={data.get('done_reason')})"
        except urllib.error.HTTPError as he:
            body = ""
            try:
                body = he.read().decode("utf-8", errors="replace")[:180]
            except Exception:
                pass
            last_err = f"{model_name} HTTP {he.code}: {body}"
        except Exception as exc:
            last_err = f"{model_name}: {exc}"

    return None, None, last_err


_TECH_ICONS = ["💧", "🚁", "📡", "🌾"]


def _parse_pipe_lines(raw_content: str) -> list[list[str]]:
    cleaned = re.sub(r"<think>.*?</think>", "", raw_content or "", flags=re.S | re.I).strip()
    rows: list[list[str]] = []
    for raw_line in cleaned.splitlines():
        line = re.sub(r"^(?:[-*•]|\d+[.)])\s*", "", raw_line.strip())
        if "|" not in line:
            continue
        parts = [re.sub(r"\*\*(.+?)\*\*", r"\1", p).strip() for p in line.split("|")]
        parts = [p for p in parts if p]
        if len(parts) >= 2:
            rows.append(parts)
    return rows


def generate_crop_workspace_section(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    fields: dict[str, float],
    section: str = "plan",
    lang: str = "en",
    ml_result: dict[str, Any] | None = None,
) -> tuple[list[dict[str, str]] | None, str | None, str | None]:
    """Generate structured Cultivation Blueprint / Modern Tech / Precision Kit items via local Ollama."""
    sec = (section or "plan").strip().lower()
    if sec not in {"plan", "tech", "kit"}:
        sec = "plan"

    url, configured, timeout_s = _reload_config()
    if _is_unreachable_vercel_local(url):
        return None, None, "Local Ollama skipped on Vercel cloud"
    try:
        installed = list_installed_models(url, timeout=1.5)
    except Exception as exc:
        return None, None, f"Ollama unreachable at {url}: {exc}"

    candidates = choose_candidate_models(installed, preferred=configured)
    if not candidates:
        return None, None, "No chat models installed in Ollama."

    n_val = float(fields.get("N", 90))
    p_val = float(fields.get("P", 42))
    k_val = float(fields.get("K", 43))
    ph_val = float(fields.get("ph", 6.5))
    temp_val = float(fields.get("temperature", 25.0))
    hum_val = float(fields.get("humidity", 70.0))
    rain_val = float(fields.get("rainfall", 120.0))

    id_n = float(crop_data.get("ideal_n", 60))
    id_p = float(crop_data.get("ideal_p", 45))
    id_k = float(crop_data.get("ideal_k", 40))
    urea_kg = max(0, round((id_n - n_val) * 2.17))
    dap_kg = max(0, round((id_p - p_val) * 2.17))
    mop_kg = max(0, round((id_k - k_val) * 1.67))
    lang_name = _LANG_NAMES.get(lang, "English")

    context = (
        f"Crop: {crop_key} ({crop_data.get('season', '')}). "
        f"Field: N={round(n_val)}, P={round(p_val)}, K={round(k_val)}, pH={ph_val:.1f}, "
        f"Temp={temp_val:.1f}C, Hum={round(hum_val)}%, Rain={round(rain_val)}mm."
    )

    if sec == "plan":
        sys_prompt = (
            f"Write strictly in {lang_name} using ONLY 4 lines formatted as: Stage Name | Title | Practical action.\n"
            f"No bullets or intro. Internal reasoning <=10 words."
        )
        user_prompt = f"{context} Give 4 cultivation stages."
    elif sec == "tech":
        sys_prompt = (
            f"Write strictly in {lang_name} listing 4 modern farm tools/tech. Format ONLY 4 lines as:\n"
            f"Tool Name | Practical benefit for this soil and rain\nNo numbers, emojis, or intro."
        )
        user_prompt = f"{context} Give 4 modern agriculture technologies."
    else:
        sys_prompt = (
            f"Write strictly in {lang_name} using ONLY 4 lines formatted as: Kit Item | Exact dosage/action.\n"
            f"No intro. Internal reasoning <=10 words."
        )
        user_prompt = f"{context} Give 4 precision input kit items."

    last_err = None
    for model_name in candidates:
        token_cap = 2600 if lang == "te" else 2200
        payload = {
            "model": model_name,
            "stream": False,
            "keep_alive": "15m",
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": 0.25, "num_ctx": 2048, "num_predict": token_cap},
        }
        req = urllib.request.Request(
            f"{url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=max(timeout_s, 60.0)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_content = str((data.get("message") or {}).get("content", "")).strip()
            parsed_rows = _parse_pipe_lines(raw_content)
            items: list[dict[str, str]] = []
            if sec == "plan":
                for idx, cols in enumerate(parsed_rows[:5]):
                    if len(cols) >= 3:
                        items.append({"kicker": cols[0], "title": cols[1], "detail": cols[2]})
                    else:
                        items.append({"kicker": f"Stage 0{idx + 1}", "title": cols[0], "detail": cols[1]})
            elif sec == "tech":
                _roi_badges = ["Water & Stress ROI", "Precision Sensing", "Nutrient Savings", "Yield Defense"]
                for idx, cols in enumerate(parsed_rows[:4]):
                    ico = _TECH_ICONS[idx % len(_TECH_ICONS)]
                    if len(cols) >= 3:
                        items.append({
                            "icon": ico,
                            "title": cols[0],
                            "roi": cols[1],
                            "desc": cols[2],
                            "benefit": f"Field Benefit: {cols[2]}",
                        })
                    else:
                        items.append({
                            "icon": ico,
                            "title": cols[0],
                            "roi": _roi_badges[idx % len(_roi_badges)],
                            "desc": cols[1],
                            "benefit": f"Field Impact: {cols[1]}",
                        })
            else:
                for cols in parsed_rows[:6]:
                    items.append({"title": cols[0], "detail": " · ".join(cols[1:])})

            if len(items) >= 2:
                return items, model_name, None
            last_err = f"{model_name} produced insufficient structured rows (done_reason={data.get('done_reason')})"
        except urllib.error.HTTPError as he:
            last_err = f"{model_name} HTTP {he.code}"
        except Exception as exc:
            last_err = f"{model_name}: {exc}"

    return None, None, last_err
