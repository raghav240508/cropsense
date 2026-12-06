"""Ollama LLM client (Local Daemon, Cloud API https://ollama.com, or Public Tunnel) for CropSense."""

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
_CLOUD_URL = "https://ollama.com"
_EMBED_HINTS = ("embed", "bge", "minilm", "nomic-embed")
_CLOUD_FAST_MODELS = (
    "glm-5.3-flash",
    "deepseek-v4.1-flash",
    "mimo-v2.6-flash",
    "nemotron-3-super",
    "gpt-oss:20b",
    "kimi-k3",
    "qwen3:4b",
    "llama3.2",
    "gemma3",
    "mistral",
)
_LANG_NAMES = {
    "en": "English",
    "te": "Telugu (తెలుగు script)",
    "hi": "Hindi (हिन्दी Devanagari script)",
}


def _is_local_url(url: str) -> bool:
    low = (url or "").lower()
    return "127.0.0.1" in low or "localhost" in low or "::1" in low


def _mode_for_url(url: str) -> str:
    low = (url or "").lower()
    if "ollama.com" in low:
        return "cloud"
    return "local" if _is_local_url(low) else "remote"


def _is_unreachable_vercel_local(url: str) -> bool:
    """Skip pointless localhost TCP waits when deployed in Vercel serverless without Cloud/tunnel."""
    return bool(os.getenv("VERCEL")) and _is_local_url(url)


def _load_config() -> tuple[str, str, float, str]:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=not bool(os.getenv("VERCEL")))
    api_key = os.getenv("OLLAMA_API_KEY", "").strip()
    raw_url = os.getenv("OLLAMA_URL", "").strip().rstrip("/")
    if api_key and (not raw_url or _is_unreachable_vercel_local(raw_url)):
        url = _CLOUD_URL
    else:
        url = raw_url or _DEFAULT_URL
    model = os.getenv("OLLAMA_MODEL", "").strip()
    try:
        timeout_s = max(5.0, float(os.getenv("OLLAMA_TIMEOUT", "24")))
    except ValueError:
        timeout_s = 24.0
    if os.getenv("VERCEL"):
        timeout_s = min(timeout_s, 22.0)
    return url, model, timeout_s, api_key


def _reload_config() -> tuple[str, str, float]:
    url, model, timeout_s, _ = _load_config()
    return url, model, timeout_s


def _build_headers(api_key: str = "") -> dict[str, str]:
    headers = {"Content-Type": "application/json", "User-Agent": "CropSense/2.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def list_installed_models(
    base_url: str | None = None, timeout: float = 1.5, api_key: str | None = None
) -> list[dict[str, Any]]:
    """Query Ollama /api/tags endpoint (local, cloud, or tunnel) for available models."""
    cfg_url, _, _, cfg_key = _load_config()
    url = (base_url or cfg_url).rstrip("/")
    key = cfg_key if api_key is None else api_key
    eff_timeout = max(timeout, 4.0) if not _is_local_url(url) else timeout
    req = urllib.request.Request(f"{url}/api/tags", headers=_build_headers(key), method="GET")
    with urllib.request.urlopen(req, timeout=eff_timeout) as resp:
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
    installed: list[dict[str, Any]], preferred: str = "", is_remote: bool = False
) -> list[str]:
    """Order available chat models cleanly for local GPUs (<=5.5 GB) or cloud/remote Ollama."""
    chat_models = [
        m for m in installed if not any(h in m["name"].lower() for h in _EMBED_HINTS)
    ]

    ordered: list[str] = []
    pref = preferred.strip()
    if pref:
        for m in chat_models:
            if m["name"] == pref or m["name"].split(":")[0] == pref:
                if m["name"] not in ordered:
                    ordered.append(m["name"])

    if is_remote:
        fast_remote = ("qwen3.5:4b", "qwen3.5", *_CLOUD_FAST_MODELS)
        for fast_name in fast_remote:
            for m in chat_models:
                if m["name"] == fast_name or m["name"].split(":")[0] == fast_name:
                    if m["name"] not in ordered:
                        ordered.append(m["name"])
        for m in chat_models:
            if m["name"] not in ordered:
                ordered.append(m["name"])
        return ordered

    # Prefer fast non-thinking local models (e.g. qwen3.5:4b) first, then ascending GPU size
    chat_models.sort(
        key=lambda m: (
            0 if m["name"].startswith("qwen3.5") else 1,
            int(m.get("size_bytes") or 0) or 10**12,
            m["name"],
        )
    )
    # Skip heavy >5.5 GB models (e.g. 8+ GB weights that trigger CUDA OOM on 4-6 GB GPUs) when smaller models exist
    fast_limit = int(5.5 * (1024**3))
    small_models = [m for m in chat_models if int(m.get("size_bytes") or 0) <= fast_limit]
    pool = small_models if (small_models or ordered) else chat_models
    for m in pool:
        if m["name"] not in ordered:
            ordered.append(m["name"])
    return ordered


def get_ollama_status(timeout: float = 1.2) -> dict[str, Any]:
    """Return live status of local Ollama, Ollama Cloud (ollama.com), or a public tunnel."""
    url, configured, _, api_key = _load_config()
    mode = _mode_for_url(url)
    if _is_unreachable_vercel_local(url):
        return {
            "running": False,
            "mode": mode,
            "api_key_configured": bool(api_key),
            "url": url,
            "configured_model": configured or None,
            "active_model": None,
            "models": [],
            "details": [],
            "error": "On Vercel cloud, set OLLAMA_API_KEY (from https://ollama.com/settings/keys) or a public OLLAMA_URL tunnel.",
        }
    if mode == "cloud" and not api_key:
        return {
            "running": False,
            "mode": mode,
            "api_key_configured": False,
            "url": url,
            "configured_model": configured or None,
            "active_model": None,
            "models": [],
            "details": [],
            "error": "Ollama Cloud (https://ollama.com) requires OLLAMA_API_KEY in .env or Vercel Environment Variables.",
        }
    try:
        installed = list_installed_models(url, timeout=timeout, api_key=api_key)
        candidates = choose_candidate_models(
            installed, preferred=configured, is_remote=(mode != "local")
        )
        return {
            "running": True,
            "mode": mode,
            "api_key_configured": bool(api_key),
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
            "mode": mode,
            "api_key_configured": bool(api_key),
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


def _soil_status_line(
    nutrient: str, farmer_val: float, ideal_val: float, fert_name: str, factor: float
) -> str:
    diff = farmer_val - ideal_val
    dose = max(0, round((ideal_val - farmer_val) * factor))
    if diff < -2.0 and dose > 0:
        return (
            f"{nutrient}: Farmer={round(farmer_val)} vs Target={round(ideal_val)} -> "
            f"LOW / DEFICIT (apply ~{dose} kg/ha {fert_name})"
        )
    if diff > 2.0:
        return (
            f"{nutrient}: Farmer={round(farmer_val)} vs Target={round(ideal_val)} -> "
            f"HIGH / SUFFICIENT (+{round(diff)} above target; 0 kg/ha {fert_name} needed)"
        )
    return (
        f"{nutrient}: Farmer={round(farmer_val)} vs Target={round(ideal_val)} -> "
        f"BALANCED (0 kg/ha {fert_name} needed)"
    )


def _grounding_facts(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    fields: dict[str, float],
    ml_result: dict[str, Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Build verified, unambiguous soil/crop facts shared by Q&A and Workspace generators."""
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
    id_temp = float(crop_data.get("ideal_temperature", 25.0))
    id_ph = float(crop_data.get("ideal_ph", 6.5))
    id_rain = float(crop_data.get("ideal_rainfall", 110))

    urea_kg = max(0, round((id_n - n_val) * 2.17))
    dap_kg = max(0, round((id_p - p_val) * 2.17))
    mop_kg = max(0, round((id_k - k_val) * 1.67))

    if ph_val < 5.6:
        ph_status = f"ACIDIC (below optimal 5.6-7.5; apply ~1.5 t/ha agricultural lime)"
    elif ph_val > 7.8:
        ph_status = f"ALKALINE (above optimal; apply agricultural gypsum + compost)"
    else:
        ph_status = f"OPTIMAL (no lime or gypsum needed)"

    top_ml = ""
    if ml_result and ml_result.get("top_3"):
        top_ml = ", ".join(
            f"{t['crop']} ({round(float(t['confidence']) * 100)}%)"
            for t in ml_result["top_3"][:3]
        )

    lines = [
        f"Crop: {crop_key} | Season: {crop_data.get('season', '')} | Cycle: {crop_data.get('duration', '')}",
        f"Seed / Planting Material: {crop_data.get('seed_rate', '')} | Spacing: {crop_data.get('spacing', '')}",
        f"Irrigation Method: {crop_data.get('irrigation_method', '')}",
        f"Pest & Disease Control (IPM): {crop_data.get('pest_management', '')}",
        f"Harvest Indicator: {crop_data.get('harvest_cue', '')}",
        _soil_status_line("Nitrogen (N)", n_val, id_n, "Urea", 2.17),
        _soil_status_line("Phosphorus (P)", p_val, id_p, "DAP", 2.17),
        _soil_status_line("Potassium (K)", k_val, id_k, "MOP", 1.67),
        f"Soil pH: Farmer={ph_val:.1f} vs Target={id_ph:.1f} -> {ph_status}",
        f"Climate: Temp={temp_val:.1f}C (Target {id_temp:.1f}C) | Humidity={round(hum_val)}% | Rain={round(rain_val)}mm (Target {round(id_rain)}mm)",
    ]
    if top_ml:
        lines.append(f"Random Forest Top-3 Crops for this soil: {top_ml}")

    summary = {"urea_kg": urea_kg, "dap_kg": dap_kg, "mop_kg": mop_kg, "ph_status": ph_status}
    return "\n".join(lines), summary


def _build_system_prompt(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    fields: dict[str, float],
    lang: str,
    ml_result: dict[str, Any] | None,
) -> str:
    facts, _ = _grounding_facts(
        crop_key=crop_key, crop_data=crop_data, fields=fields, ml_result=ml_result
    )
    lang_name = _LANG_NAMES.get(lang, "English")
    return (
        f"You are CropSense AI Agronomy Concierge. Write strictly in {lang_name} using 4 to 5 concise, accurate bullet points (no preamble).\n"
        f"STRICT ACCURACY RULES:\n"
        f"- Use ONLY the exact numbers, nutrient status labels, crop practices, and kg/ha fertilizer doses in VERIFIED FACTS below.\n"
        f"- NEVER reverse HIGH/SUFFICIENT vs LOW/DEFICIT (e.g., if a nutrient is marked HIGH / SUFFICIENT with 0 kg/ha, state clearly it is already sufficient and do NOT claim it is lacking).\n"
        f"- NEVER invent fertilizer amounts or merge irrigation/spacing with pest control.\n"
        f"- Answer the farmer's exact question first, citing exact field vs target values where helpful.\n"
        f"VERIFIED FACTS:\n{facts}"
    )


def _resolve_chat_targets() -> tuple[str, list[str], float, str, str | None]:
    """Load config, probe available models, and return (url, candidates, timeout_s, api_key, err)."""
    url, configured, timeout_s, api_key = _load_config()
    mode = _mode_for_url(url)
    if _is_unreachable_vercel_local(url):
        return url, [], timeout_s, api_key, "Local Ollama skipped on Vercel cloud without OLLAMA_API_KEY/tunnel"
    if mode == "cloud" and not api_key:
        return url, [], timeout_s, api_key, "OLLAMA_API_KEY required for Ollama Cloud (https://ollama.com)"
    try:
        installed = list_installed_models(url, timeout=2.5, api_key=api_key)
    except Exception as exc:
        return url, [], timeout_s, api_key, f"Ollama unreachable at {url}: {exc}"

    is_remote = mode != "local"
    candidates = choose_candidate_models(installed, preferred=configured, is_remote=is_remote)
    if not candidates:
        return url, [], timeout_s, api_key, "No chat models available in Ollama."
    if os.getenv("VERCEL"):
        candidates = candidates[:1]
    elif is_remote:
        candidates = candidates[:2]
    return url, candidates, timeout_s, api_key, None


def _strip_thinking_trace(raw_content: str) -> str:
    return re.sub(r"<think>.*?</think>", "", raw_content or "", flags=re.S | re.I).strip()


def _post_chat(
    *,
    url: str,
    model_name: str,
    sys_prompt: str,
    user_prompt: str,
    options: dict[str, Any],
    timeout_s: float,
    api_key: str,
) -> dict[str, Any]:
    """Post a non-streaming /api/chat request supporting both local daemon and Ollama Cloud."""
    is_cloud = _mode_for_url(url) == "cloud"
    payload: dict[str, Any] = {
        "model": model_name,
        "stream": False,
        "think": False,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "options": options,
    }
    if not is_cloud:
        payload["keep_alive"] = "15m"

    def _send(body_dict: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            f"{url}/api/chat",
            data=json.dumps(body_dict).encode("utf-8"),
            headers=_build_headers(api_key),
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))

    try:
        return _send(payload)
    except urllib.error.HTTPError as he:
        err_body = ""
        try:
            err_body = he.read().decode("utf-8", errors="replace")[:220]
        except Exception:
            pass
        if he.code == 400 and "think" in err_body.lower():
            retry_payload = dict(payload)
            retry_payload.pop("think", None)
            return _send(retry_payload)
        raise RuntimeError(f"HTTP {he.code}: {err_body}") from he


def generate_agronomy_reply(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    fields: dict[str, float],
    question: str,
    lang: str = "en",
    ml_result: dict[str, Any] | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Call Ollama (local, Cloud, or tunnel) and return (answer_html, model_used, error_msg)."""
    url, candidates, timeout_s, api_key, target_err = _resolve_chat_targets()
    if target_err:
        return None, None, target_err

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
        token_cap = 1300 if lang == "te" else 900
        try:
            data = _post_chat(
                url=url,
                model_name=model_name,
                sys_prompt=sys_prompt,
                user_prompt=user_prompt,
                options={"temperature": 0.15, "num_ctx": 2048, "num_predict": token_cap},
                timeout_s=timeout_s,
                api_key=api_key,
            )
            raw_content = _strip_thinking_trace(str((data.get("message") or {}).get("content", "")))
            formatted = format_llm_markdown_to_html(raw_content)
            if formatted:
                return formatted, model_name, None
            last_err = f"{model_name} returned empty content (done_reason={data.get('done_reason')})"
        except Exception as exc:
            last_err = f"{model_name}: {exc}"

    return None, None, last_err


_TECH_ICONS = ["💧", "🚁", "📡", "🌾"]
_PLACEHOLDER_PREFIXES = (
    "stage name",
    "tool name",
    "kit item",
    "kit item name",
    "input item",
    "stage title",
    "format only",
    "the input item format",
    "we are to write",
)
_SEPARATOR_CELL_RE = re.compile(r"^[-:=_.\s]+$")


def _parse_pipe_lines(raw_content: str) -> list[list[str]]:
    cleaned = _strip_thinking_trace(raw_content)
    rows: list[list[str]] = []
    for raw_line in cleaned.splitlines():
        line = re.sub(r"^(?:[-*•]|\d+[.)])\s*", "", raw_line.strip())
        if "|" not in line:
            continue
        parts = [re.sub(r"\*\*(.+?)\*\*", r"\1", p).strip() for p in line.split("|")]
        parts = [p for p in parts if p]
        if len(parts) == 1 and ":" in parts[0]:
            k, v = parts[0].split(":", 1)
            if k.strip() and v.strip():
                parts = [k.strip(), v.strip()]
        if (
            len(parts) >= 2
            and parts[0].lower() not in _PLACEHOLDER_PREFIXES
            and not any(parts[0].lower().startswith(pfx) for pfx in _PLACEHOLDER_PREFIXES)
            and not all(_SEPARATOR_CELL_RE.match(p) for p in parts)
        ):
            rows.append(parts)
    if len(rows) == 1 and len(rows[0]) >= 3 and all(":" in cell for cell in rows[0]):
        expanded: list[list[str]] = []
        for cell in rows[0]:
            k, v = cell.split(":", 1)
            if k.strip() and v.strip() and k.strip().lower() not in _PLACEHOLDER_PREFIXES:
                expanded.append([k.strip(), v.strip()])
        if len(expanded) >= 2:
            return expanded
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
    """Generate structured Cultivation Blueprint / Modern Tech / Precision Kit items via Ollama."""
    sec = (section or "plan").strip().lower()
    if sec not in {"plan", "tech", "kit"}:
        sec = "plan"

    url, candidates, timeout_s, api_key, target_err = _resolve_chat_targets()
    if target_err:
        return None, None, target_err

    facts, summary = _grounding_facts(
        crop_key=crop_key, crop_data=crop_data, fields=fields, ml_result=ml_result
    )
    lang_name = _LANG_NAMES.get(lang, "English")

    if sec == "plan":
        sys_prompt = (
            f"Write strictly in {lang_name} using ONLY 4 lines formatted with `|` separators (NO markdown table headers, NO `---`, NO intro):\n"
            f"Stage Name | Short Title | Specific action using ONLY the exact numbers/practices in VERIFIED FACTS\n"
            f"Cover: 1) Land prep & Soil pH, 2) Exact Seed Rate & Spacing, 3) Exact Irrigation & computed Urea/DAP/MOP kg/ha, 4) Exact IPM & Harvest Cue."
        )
        user_prompt = f"VERIFIED FACTS:\n{facts}\n\nGenerate the 4 grounded cultivation stages for {crop_key}."
    elif sec == "tech":
        sys_prompt = (
            f"Write strictly in {lang_name} using ONLY 4 lines formatted with `|` separators (NO intro, NO `---`):\n"
            f"Tool Name | ROI or Benefit Tag | Practical field benefit tailored to {crop_key} irrigation ({crop_data.get('irrigation_method', '')}) and IPM ({crop_data.get('pest_management', '')})"
        )
        user_prompt = f"VERIFIED FACTS:\n{facts}\n\nGenerate 4 modern agriculture technologies for {crop_key}."
    else:
        sys_prompt = (
            f"Write strictly in {lang_name} putting EACH of the 4 items on its OWN line (4 lines total, NO markdown table headers, NO `---`, NO intro).\n"
            f"Format EVERY line with ONE middle `|` like:\n"
            f"Seed & Spacing | <exact seed rate & spacing>\n"
            f"Cover 4 lines: 1) Seed & Spacing, 2) Urea (~{summary['urea_kg']} kg/ha), "
            f"3) DAP (~{summary['dap_kg']} kg/ha) & MOP (~{summary['mop_kg']} kg/ha), 4) Soil pH & IPM Pack."
        )
        user_prompt = f"VERIFIED FACTS:\n{facts}\n\nGenerate 4 separate lines for {crop_key} input kit."

    eff_timeout = min(timeout_s, 22.0) if os.getenv("VERCEL") else max(timeout_s, 60.0)
    last_err = None
    for model_name in candidates:
        token_cap = 1400 if lang == "te" else 950
        try:
            data = _post_chat(
                url=url,
                model_name=model_name,
                sys_prompt=sys_prompt,
                user_prompt=user_prompt,
                options={"temperature": 0.15, "num_ctx": 2048, "num_predict": token_cap},
                timeout_s=eff_timeout,
                api_key=api_key,
            )
            raw_content = _strip_thinking_trace(str((data.get("message") or {}).get("content", "")))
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
        except Exception as exc:
            last_err = f"{model_name}: {exc}"

    return None, None, last_err
