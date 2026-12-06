"""Server-side multilingual CropSense AI Agronomy Concierge grounded on MySQL & Random Forest."""

from __future__ import annotations

import re
from typing import Any

_CROP_LABELS: dict[str, dict[str, str]] = {
    "rice": {"te": "వరి", "hi": "धान"},
    "maize": {"te": "మొక్కజొన్న", "hi": "मक्का"},
    "chickpea": {"te": "శనగలు", "hi": "चना"},
    "kidneybeans": {"te": "రాజ్మా", "hi": "राजमा"},
    "pigeonpeas": {"te": "కందులు", "hi": "अरहर"},
    "mothbeans": {"te": "మట్కీ బీన్స్", "hi": "मोठ"},
    "mungbean": {"te": "పెసలు", "hi": "मूंग"},
    "blackgram": {"te": "మినుములు", "hi": "उड़द"},
    "lentil": {"te": "మసూర్ పప్పు", "hi": "मसूर"},
    "pomegranate": {"te": "దానిమ్మ", "hi": "अनार"},
    "banana": {"te": "అరటి", "hi": "केला"},
    "mango": {"te": "మామిడి", "hi": "आम"},
    "grapes": {"te": "ద్రాక్ష", "hi": "अंगूर"},
    "watermelon": {"te": "పుచ్చకాయ", "hi": "तरबूज"},
    "muskmelon": {"te": "కర్బూజ", "hi": "खरबूजा"},
    "apple": {"te": "యాపిల్", "hi": "सेब"},
    "orange": {"te": "నారింజ", "hi": "संतरा"},
    "papaya": {"te": "బొప్పాయి", "hi": "पपीता"},
    "coconut": {"te": "కొబ్బరి", "hi": "नारियल"},
    "cotton": {"te": "పత్తి", "hi": "कपास"},
    "jute": {"te": "జనపనార", "hi": "जूट"},
    "coffee": {"te": "కాఫీ", "hi": "कॉफ़ी"},
}

_ALIASES = {
    "kidney beans": "kidneybeans",
    "pigeon peas": "pigeonpeas",
    "moth beans": "mothbeans",
    "mung bean": "mungbean",
    "black gram": "blackgram",
    "musk melon": "muskmelon",
    "water melon": "watermelon",
    "వరి": "rice",
    "धान": "rice",
    "మొక్కజొన్న": "maize",
    "मक्का": "maize",
    "పత్తి": "cotton",
    "कपास": "cotton",
    "కాఫీ": "coffee",
    "कॉफ़ी": "coffee",
    "మామిడి": "mango",
    "आम": "mango",
    "అరటి": "banana",
    "केला": "banana",
}


def _crop_display(crop_key: str, lang: str) -> str:
    clean = crop_key.strip().lower()
    if lang in ("te", "hi") and clean in _CROP_LABELS:
        return f"{_CROP_LABELS[clean][lang]} ({clean.capitalize()})"
    return clean.capitalize()


def detect_mentioned_crops(question: str, all_crops: list[str]) -> list[str]:
    """Return ordered crop keys mentioned in English, Telugu, or Hindi."""
    q_low = (question or "").lower()
    found: list[str] = []
    for alias, target in _ALIASES.items():
        if alias in q_low and target not in found:
            found.append(target)
    for cname in all_crops:
        if re.search(rf"\b{re.escape(cname)}\b", q_low) and cname not in found:
            found.append(cname)
    return found


def build_concierge_answer(
    *,
    crop_key: str,
    crop_data: dict[str, Any],
    all_crops: list[str],
    fields: dict[str, float],
    question: str,
    lang: str = "en",
    ml_result: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Generate actionable, field-specific HTML answer in en / te / hi."""
    lang = lang if lang in ("en", "te", "hi") else "en"
    q = (question or "").strip()
    ql = q.lower()

    mentioned = detect_mentioned_crops(q, all_crops)
    active_crop = mentioned[0] if len(mentioned) == 1 else crop_key
    label = _crop_display(active_crop, lang)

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

    dn = round(id_n - n_val)  # positive = deficit to add
    dp = round(id_p - p_val)
    dk = round(id_k - k_val)
    urea_kg = max(0, round(dn * 2.17))
    dap_kg = max(0, round(dp * 2.17))
    mop_kg = max(0, round(dk * 1.67))

    season = crop_data.get("season", "Kharif / Rabi")
    dur = crop_data.get("duration", "90–120 days")
    seed = crop_data.get("seed_rate", "Certified seed")
    space = crop_data.get("spacing", "Recommended spacing")
    irr = crop_data.get("irrigation_method", "Precision irrigation")
    pest = crop_data.get("pest_management", "Integrated pest management")
    harv = crop_data.get("harvest_cue", "Physiological maturity")

    best_ml = (ml_result or {}).get("crop", active_crop)
    best_conf = round(float((ml_result or {}).get("confidence", 0.9)) * 100)
    top3_list = (ml_result or {}).get("top_3") or [{"crop": best_ml, "confidence": best_conf / 100}]
    top3_fmt = ", ".join(
        f"{_crop_display(str(item['crop']), lang)} ({round(float(item['confidence']) * 100)}%)"
        for item in top3_list[:3]
    )

    is_compare = len(mentioned) >= 2 or any(
        w in ql for w in ("compare", "best crop", "which crop", "recommend", "suitable", "better", "instead", "ఏ పంట", "పోలిక", "कौन सी फसल", "तुलना", "बेहतर")
    )
    is_greet = bool(re.match(r"^(hi|hello|hey|namaste|namaskaram|help)\b", ql)) or any(
        w in ql for w in ("నమస్కారం", "సహాయం", "नमस्ते", "मदद")
    )
    is_seed = any(w in ql for w in ("seed", "sow", "plant", "spac", "variety", "nurser", "germin", "విత్తన", "నాటు", "దూరం", "बीज", "बुवाई", "दूरी"))
    is_water = any(w in ql for w in ("water", "irrigat", "rain", "drip", "sprinkler", "drought", "drain", "moisture", "నీరు", "నీటి", "డ్రిప్", "వర్ష", "सिंचाई", "पानी", "ड्रिप", "बारिश"))
    is_fert = any(w in ql for w in ("fertil", "npk", "nitrogen", "phosph", "potass", "urea", "dap", "mop", "soil", "ph", "lime", "gypsum", "manure", "compost", "ఎరువు", "నత్రజని", "భాస్వరం", "పొటాషియం", "నేల", "సున్నం", "खाद", "उर्वरक", "नाइट्रोजन", "मिट्टी", "यूरिया"))
    is_pest = any(w in ql for w in ("pest", "disease", "insect", "fung", "spray", "weed", "blight", "borer", "aphid", "control", "పురుగు", "తెగులు", "కలుపు", "मందు", "कीट", "रोग", "बीमारी", "खरपतवार"))
    is_tech = any(w in ql for w in ("tech", "drone", "sensor", "modern", "machine", "roi", "profit", "income", "cost", "టెక్", "డ్రోన్", "లాభం", "ఖర్చు", "तकनीक", "ड्रोन", "मुनाफा", "लागत"))
    is_harv = any(w in ql for w in ("harvest", "time", "days", "duration", "yield", "market", "price", "stor", "dry", "season", "కోత", "ధర", "మార్కెట్", "రోజులు", "కटाई", "बाजार", "भाव", "दिन", "कब"))

    if is_compare:
        if lang == "te":
            return (
                f"<b>{label}</b> vs మీ పొలం ML విశ్లేషణ:<br>"
                f"• మీ ప్రస్తుత నేల (N:{round(n_val)}, P:{round(p_val)}, K:{round(k_val)}, pH:{ph_val:.1f}, వర్షం:{round(rain_val)}mm) ప్రకారం మోడల్ టాప్-3 సిఫార్సు: <b>{top3_fmt}</b>.<br>"
                f"• <b>{label}</b> ఆదర్శ లక్ష్యాలు: N:{round(id_n)}, P:{round(id_p)}, K:{round(id_k)}, pH:{id_ph:.1f}, వర్షం:{round(id_rain)}mm ({season}, {dur})."
            ), active_crop
        if lang == "hi":
            return (
                f"<b>{label}</b> बनाम आपके खेत का ML विश्लेषण:<br>"
                f"• आपकी वर्तमान मिट्टी (N:{round(n_val)}, P:{round(p_val)}, K:{round(k_val)}, pH:{ph_val:.1f}, वर्षा:{round(rain_val)}mm) के आधार पर मॉडल की शीर्ष-3 सिफ़ारिश: <b>{top3_fmt}</b>.<br>"
                f"• <b>{label}</b> के आदर्श मान: N:{round(id_n)}, P:{round(id_p)}, K:{round(id_k)}, pH:{id_ph:.1f}, वर्षा:{round(id_rain)}mm ({season}, {dur})।"
            ), active_crop
        return (
            f"Field Suitability Analysis for <b>{label}</b>:<br>"
            f"• Based on your current readings (N:{round(n_val)}, P:{round(p_val)}, K:{round(k_val)}, pH:{ph_val:.1f}, Rain:{round(rain_val)}mm), Random Forest Top-3 picks are: <b>{top3_fmt}</b>.<br>"
            f"• Target benchmarks for <b>{label}</b>: N:{round(id_n)}, P:{round(id_p)}, K:{round(id_k)}, pH:{id_ph:.1f}, Rainfall:{round(id_rain)}mm ({season}, {dur})."
        ), active_crop

    if is_greet:
        if lang == "te":
            return (
                f"నమస్కారం! మీ పొలం విలువలు (N:{round(n_val)}, P:{round(p_val)}, K:{round(k_val)}, pH:{ph_val:.1f}, ఉష్ణోగ్రత:{temp_val:.1f}°C, వర్షం:{round(rain_val)}mm) ఆధారంగా <b>{label}</b> కోసం సిద్ధంగా ఉన్నాను. విత్తనాలు, ఎరువుల మోతాదు (Urea/DAP/MOP), నీటిపారుదల, తెగుళ్ళు లేదా కోత గురించి అడగండి.",
                active_crop,
            )
        if lang == "hi":
            return (
                f"नमस्ते! मैं आपके खेत के मान (N:{round(n_val)}, P:{round(p_val)}, K:{round(k_val)}, pH:{ph_val:.1f}, तापमान:{temp_val:.1f}°C, वर्षा:{round(rain_val)}mm) के साथ <b>{label}</b> की सहायता के लिए तैयार हूँ। मुझसे बीज, सटीक खाद मात्रा (यूरिया/DAP/MOP), सिंचाई, कीट या कटाई के बारे में पूछें।",
                active_crop,
            )
        return (
            f"Hello! I am analyzing live MySQL crop records for <b>{label}</b> against your field (N:{round(n_val)}, P:{round(p_val)}, K:{round(k_val)}, pH:{ph_val:.1f}, Temp:{temp_val:.1f}°C, Rain:{round(rain_val)}mm). Ask me about exact fertilizer kg/ha dosages, seed spacing, irrigation/drip, pest control, or harvest timing.",
            active_crop,
        )

    if is_seed:
        if lang == "te":
            return (
                f"<b>{label}</b> విత్తన & నాటు ప్రణాళిక ({season}):<br>"
                f"• విత్తన మోతాదు: <b>{seed}</b><br>"
                f"• మొక్కల మధ్య దూరం: <b>{space}</b><br>"
                f"• చిట్కా: నాటే ముందు విత్తనాలకు ట్రైకోడెర్మా విరిడి లేదా రైజోబియం జీవ ఎరువుతో విత్తన శుద్ధి చేయండి.",
                active_crop,
            )
        if lang == "hi":
            return (
                f"<b>{label}</b> बुवाई और बीज योजना ({season}):<br>"
                f"• बीज दर: <b>{seed}</b><br>"
                f"• पौधों की दूरी: <b>{space}</b><br>"
                f"• सलाह: बेहतर अंकुरण के लिए बुवाई से पहले ट्राइकोडर्मा या राइजोबियम जैव-उपचार करें।",
                active_crop,
            )
        return (
            f"<b>{label}</b> Sowing &amp; Spacing Guide ({season}):<br>"
            f"• Seed rate: <b>{seed}</b><br>"
            f"• Target spacing: <b>{space}</b><br>"
            f"• Tip: Treat seeds with <i>Trichoderma viride</i> / Rhizobium or PSB bio-inoculant before sowing for stronger early root vigor.",
            active_crop,
        )

    if is_water:
        rain_gap = round(rain_val - id_rain)
        if lang == "te":
            w_note = "వర్షం తక్కువగా ఉంది — డ్రిప్ మరియు మల్చింగ్ వాడండి." if rain_gap < -30 else ("వర్షం ఎక్కువగా ఉంది — పొలంలో నీటి పారుదల కాలువలు ఉంచండి." if rain_gap > 40 else "వర్షపాతం ఈ పంటకు అనుకూలంగా ఉంది.")
            return (
                f"<b>{label}</b> నీటిపారుదల ప్రణాళిక:<br>"
                f"• సిఫార్సు: <b>{irr}</b><br>"
                f"• మీ వర్షపాతం <b>{round(rain_val)} mm</b> (ఆదర్శం: {round(id_rain)} mm) — {w_note}",
                active_crop,
            )
        if lang == "hi":
            w_note = "वर्षा कम है — मल्चिंग के साथ ड्रिप सिंचाई अपनाएँ।" if rain_gap < -30 else ("वर्षा अधिक है — खेत में जल निकासी नालियाँ बनाएँ।" if rain_gap > 40 else "वर्षा इस फ़सल के लिए उपयुक्त है।")
            return (
                f"<b>{label}</b> सिंचाई व जल प्रबंधन:<br>"
                f"• अनुशंसित विधि: <b>{irr}</b><br>"
                f"• आपकी वर्षा <b>{round(rain_val)} mm</b> (आदर्श: {round(id_rain)} mm) — {w_note}",
                active_crop,
            )
        w_note = "Rainfall is below crop ideal — combine mulching with scheduled drip pulses." if rain_gap < -30 else ("Rainfall is high — maintain raised beds or drainage channels to prevent root hypoxia." if rain_gap > 40 else "Rainfall aligns well with crop moisture demand.")
        return (
            f"<b>{label}</b> Water &amp; Irrigation Schedule:<br>"
            f"• Recommended system: <b>{irr}</b><br>"
            f"• Your rainfall is <b>{round(rain_val)} mm</b> vs. target <b>{round(id_rain)} mm</b> — {w_note}",
            active_crop,
        )

    if is_fert:
        if lang == "te":
            ph_fix = f"pH ({ph_val:.1f}) ఆమ్లంగా ఉంది — ఎకరాకు సుమారు 600–800 kg సున్నం వేయండి." if ph_val < 5.6 else (f"pH ({ph_val:.1f}) క్షారంగా ఉంది — జిప్సం + సేంద్రీయ ఎరువు వేయండి." if ph_val > 7.8 else f"నేల pH ({ph_val:.1f}) సమతుల్యంగా ఉంది (లక్ష్యం {id_ph:.1f}).")
            n_txt = f"కొరత {dn} mg/kg (~{urea_kg} kg/ha యూరియా 2-3 విడతల్లో)" if dn > 10 else "సరిపడా ఉంది (స్వల్ప నిర్వహణ మోతాదు చాలు)"
            p_txt = f"కొరత {dp} mg/kg (~{dap_kg} kg/ha DAP విత్తే సమయంలో)" if dp > 8 else "సమతుల్యంగా ఉంది"
            k_txt = f"కొరత {dk} mg/kg (~{mop_kg} kg/ha MOP పూత దశలో)" if dk > 10 else "సరిపడా ఉంది"
            return (
                f"<b>{label}</b> కోసం మీ ఖచ్చితమైన ఎరువులు &amp; pH మోతాదు:<br>"
                f"• నత్రజని (N {round(n_val)} vs {round(id_n)}): <b>{n_txt}</b><br>"
                f"• భాస్వరం (P {round(p_val)} vs {round(id_p)}): <b>{p_txt}</b><br>"
                f"• పొటాషియం (K {round(k_val)} vs {round(id_k)}): <b>{k_txt}</b><br>"
                f"• {ph_fix}",
                active_crop,
            )
        if lang == "hi":
            ph_fix = f"pH ({ph_val:.1f}) अम्लीय है — 1.5–2 टन/हेक्टेयर कृषि चूना डालें।" if ph_val < 5.6 else (f"pH ({ph_val:.1f}) क्षारीय है — जिप्सम और गोबर की खाद मिलाएँ।" if ph_val > 7.8 else f"मिट्टी का pH ({ph_val:.1f}) संतुलित है (आदर्श {id_ph:.1f})।")
            n_txt = f"कमी {dn} mg/kg (~{urea_kg} kg/ha यूरिया किस्तों में दें)" if dn > 10 else "पर्याप्त है (हल्की टॉप-ड्रेसिंग काफी)"
            p_txt = f"कमी {dp} mg/kg (~{dap_kg} kg/ha DAP बुवाई के समय दें)" if dp > 8 else "संतुलित है"
            k_txt = f"कमी {dk} mg/kg (~{mop_kg} kg/ha MOP फूल आने पर दें)" if dk > 10 else "संतुलित है"
            return (
                f"<b>{label}</b> के लिए सटीक खाद व pH सलाह:<br>"
                f"• नाइट्रोजन (N {round(n_val)} vs {round(id_n)}): <b>{n_txt}</b><br>"
                f"• फ़ॉस्फ़ोरस (P {round(p_val)} vs {round(id_p)}): <b>{p_txt}</b><br>"
                f"• पोटैशियम (K {round(k_val)} vs {round(id_k)}): <b>{k_txt}</b><br>"
                f"• {ph_fix}",
                active_crop,
            )
        ph_fix = f"pH ({ph_val:.1f}) is acidic — incorporate 1.5–2 t/ha agricultural lime 14 days pre-sowing." if ph_val < 5.6 else (f"pH ({ph_val:.1f}) is alkaline — apply agricultural gypsum + organic compost." if ph_val > 7.8 else f"Soil pH ({ph_val:.1f}) is near ideal target ({id_ph:.1f}).")
        n_txt = f"Deficit {dn} mg/kg (~{urea_kg} kg/ha Urea in split doses)" if dn > 10 else "Adequate (light split maintenance only)"
        p_txt = f"Deficit {dp} mg/kg (~{dap_kg} kg/ha DAP as basal band placement)" if dp > 8 else "Adequate"
        k_txt = f"Deficit {dk} mg/kg (~{mop_kg} kg/ha MOP during flowering/fruiting)" if dk > 10 else "Adequate"
        return (
            f"Precise Fertilizer &amp; Soil Prescription for <b>{label}</b>:<br>"
            f"• Nitrogen (Your {round(n_val)} vs Ideal {round(id_n)}): <b>{n_txt}</b><br>"
            f"• Phosphorus (Your {round(p_val)} vs Ideal {round(id_p)}): <b>{p_txt}</b><br>"
            f"• Potassium (Your {round(k_val)} vs Ideal {round(id_k)}): <b>{k_txt}</b><br>"
            f"• Soil Reaction: {ph_fix}",
            active_crop,
        )

    if is_pest:
        if lang == "te":
            return (
                f"<b>{label}</b> సమగ్ర తెగులు &amp; వ్యాధి నియంత్రణ:<br>"
                f"• ముఖ్య చర్యలు: <b>{pest}</b><br>"
                f"• వారానికి ఒకసారి ఆకులు, కాండం పరిశీలించండి. రసాయన ఖర్చు తగ్గించడానికి ఫెరోమోన్ ఉచ్చులు, పసుపు అంటు అట్టలు మరియు వేప నూనె (Azadirachtin) ముందుగా వాడండి.",
                active_crop,
            )
        if lang == "hi":
            return (
                f"<b>{label}</b> एकीकृत कीट व रोग सुरक्षा:<br>"
                f"• मुख्य उपाय: <b>{pest}</b><br>"
                f"• सप्ताह में एक बार फसल की निगरानी करें। कीटनाशक खर्च कम रखने के लिए फेरोमोन ट्रैप, स्टिकी कार्ड और नीम तेल (Azadirachtin) का पहले प्रयोग करें।",
                active_crop,
            )
        return (
            f"<b>{label}</b> IPM Pest &amp; Disease Defense:<br>"
            f"• Core protocol: <b>{pest}</b><br>"
            f"• Scout canopies weekly; install solar pheromone/sticky traps early and prioritize neem oil / Trichoderma biocontrols before synthetic sprays.",
            active_crop,
        )

    if is_tech:
        if lang == "te":
            return (
                f"<b>{label}</b> కోసం అధిక రాబడి టెక్నాలజీ:<br>"
                f"• డ్రిప్ + ఫెర్టిగేషన్: 30–50% నీరు &amp; 20% ఎరువుల ఖర్చు ఆదా.<br>"
                f"• అగ్రి-డ్రోన్ పిచికారీ &amp; నేల తేమ సెన్సార్లు: 15 నిమిషాల్లో ఎకరా స్ప్రే మరియు 15–20% అధిక దిగుబడి.<br>"
                f"• నాటిన విధానం: {space}, నీటి పద్ధతి: {irr}.",
                active_crop,
            )
        if lang == "hi":
            return (
                f"<b>{label}</b> के लिए अधिक मुनाफ़े की आधुनिक तकनीक:<br>"
                f"• ड्रिप व फर्टिगेशन: 30–50% पानी और ~20% उर्वरक लागत की बचत।<br>"
                f"• एग्री-ड्रोन और मिट्टी नमी सेंसर: तेज़ छिड़काव और 15–20% बेहतर उपज।<br>"
                f"• खेती आधार: {space}, सिंचाई: {irr}।",
                active_crop,
            )
        return (
            f"High-ROI Modern Technology for <b>{label}</b>:<br>"
            f"• Drip Fertigation + Mulch: Cuts water usage 30–50% and fertilizer waste ~20%.<br>"
            f"• Agri-Drone Foliar Spray &amp; Soil Moisture IoT: Sprays 1 acre in 12 mins while timing {irr}.<br>"
            f"• Switch to the <b>Modern Tech &amp; Benefits</b> tab on the left for crop-specific ROI cards.",
            active_crop,
        )

    if is_harv:
        if lang == "te":
            return (
                f"<b>{label}</b> కోత &amp; మార్కెట్ రాబడి:<br>"
                f"• సీజన్ &amp; వ్యవధి: <b>{season}</b> ({dur})<br>"
                f"• కోత గుర్తు: <b>{harv}</b><br>"
                f"• మార్కెట్ చిట్కా: కోత తర్వాత సరిగ్గా ఎండబెట్టి గ్రేడింగ్ చేస్తే 15–25% ఎక్కువ ధర వస్తుంది.",
                active_crop,
            )
        if lang == "hi":
            return (
                f"<b>{label}</b> कटाई और बाज़ार लाभ:<br>"
                f"• मौसम व अवधि: <b>{season}</b> ({dur})<br>"
                f"• कटाई का संकेत: <b>{harv}</b><br>"
                f"• मंडी सलाह: कटाई के बाद सुखाकर ग्रेडिंग करने से 15–25% तक बेहतर भाव मिलता है।",
                active_crop,
            )
        return (
            f"<b>{label}</b> Harvest &amp; Value Capture:<br>"
            f"• Season &amp; Cycle: <b>{season}</b> ({dur})<br>"
            f"• Harvest indicator: <b>{harv}</b><br>"
            f"• Post-harvest: Solar-dry to safe moisture and sort grades cleanly to earn 15–25% higher farmgate returns.",
            active_crop,
        )

    # Rich comprehensive overview for open-ended questions
    if lang == "te":
        return (
            f"<b>{label}</b> పూర్తి క్షేత్ర సలహా ({season} · {dur}):<br>"
            f"• <b>విత్తనం &amp; దూరం:</b> {seed}, {space}.<br>"
            f"• <b>నీరు:</b> {irr}.<br>"
            f"• <b>ఎరువుల అంతరం:</b> యూరియా ~{urea_kg} kg/ha, DAP ~{dap_kg} kg/ha, MOP ~{mop_kg} kg/ha (pH {ph_val:.1f}).<br>"
            f"• <b>రక్షణ &amp; కోత:</b> {pest} · కోత: {harv}.",
            active_crop,
        )
    if lang == "hi":
        return (
            f"<b>{label}</b> संपूर्ण कृषि सलाह ({season} · {dur}):<br>"
            f"• <b>बीज व दूरी:</b> {seed}, {space}।<br>"
            f"• <b>सिंचाई:</b> {irr}।<br>"
            f"• <b>खाद गणना:</b> यूरिया ~{urea_kg} kg/ha, DAP ~{dap_kg} kg/ha, MOP ~{mop_kg} kg/ha (pH {ph_val:.1f})।<br>"
            f"• <b>सुरक्षा व कटाई:</b> {pest} · कटाई: {harv}।",
            active_crop,
        )
    return (
        f"Comprehensive Field Guidance for <b>{label}</b> ({season} · {dur}):<br>"
        f"• <b>Sowing:</b> {seed} at {space}.<br>"
        f"• <b>Water:</b> {irr}.<br>"
        f"• <b>Soil Prescription:</b> Est. Urea ~{urea_kg} kg/ha, DAP ~{dap_kg} kg/ha, MOP ~{mop_kg} kg/ha (your pH {ph_val:.1f} vs ideal {id_ph:.1f}).<br>"
        f"• <b>IPM &amp; Harvest:</b> {pest} · Harvest at: {harv}.",
        active_crop,
    )
