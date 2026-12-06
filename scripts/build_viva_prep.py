"""Generate the complete 40-Mark SDC-1 Evaluator Viva Preparation Handbook PDF for CropSense AI.

Tailored strictly to the official KMIT B.Tech II-I (KR24) SDC-1 Evaluation Parameters:
  - Note (-5M Guard): Rebuttal proving full-stack multi-module engineering
  - A. Presentation (5M)
  - B. Code Execution (20M)
  - C. Database Design (5M)
  - D. Stakeholder Usage (5M)
  - E. Project Innovation (5M)
  - Rapid-Fire Tough Evaluator Trap Q&As + Live Demo Runbook
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
META_PATH = ROOT / "ml" / "model" / "model_metadata.json"
OUT_PDF = ROOT / "docs" / "CropSense_Evaluator_Viva_Prep_Guide.pdf"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def build_html(meta: dict) -> str:
    clf_rows = "\n".join(
        f"<tr><td><b>{c['name']}</b></td>"
        f"<td class='num'>{c.get('cv_accuracy', c.get('cv_score', 0)) * 100:.2f}%</td>"
        f"<td class='num'><b>{c['test_accuracy'] * 100:.2f}%</b></td>"
        f"<td class='num'>{c['macro_f1']:.4f}</td></tr>"
        for c in meta.get("classifier_comparison", [])
    )
    fi_items = sorted(meta.get("feature_importances", {}).items(), key=lambda kv: -kv[1])
    fi_text = " &middot; ".join(f"<code>{k}</code>: <b>{v*100:.2f}%</b>" for k, v in fi_items)

    return (
        r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>CropSense AI — SDC-1 Evaluator Viva Prep Guide</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 20mm 15mm 19mm 15mm;
    @top-left {{
      content: "KMIT SDC-1 (KR24) | CropSense AI — Evaluator Prep & Complete Viva Bible";
      font-family: "Times New Roman", serif;
      font-size: 8.5pt;
      color: #475569;
      border-bottom: 0.75pt solid #cbd5e1;
      padding-bottom: 3pt;
    }}
    @top-right {{
      content: "40 Marks Rubric Edition";
      font-family: "Times New Roman", serif;
      font-size: 8.5pt;
      font-weight: bold;
      color: #14532d;
      border-bottom: 0.75pt solid #cbd5e1;
      padding-bottom: 3pt;
    }}
    @bottom-left {{
      content: "Live App: cropsense-theta.vercel.app  |  GitHub: raghav240508/cropsense";
      font-family: "Times New Roman", serif;
      font-size: 8.5pt;
      color: #64748b;
      border-top: 0.75pt solid #cbd5e1;
      padding-top: 3pt;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: "Times New Roman", serif;
      font-size: 8.5pt;
      font-weight: bold;
      color: #1e3a5f;
      border-top: 0.75pt solid #cbd5e1;
      padding-top: 3pt;
    }}
  }}
  @page :first {{
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Times New Roman", Georgia, serif;
    font-size: 10.5pt;
    line-height: 1.45;
    color: #0f172a;
    margin: 0;
  }}
  .hero {{
    background: linear-gradient(135deg, #0b2416 0%, #14532d 62%, #1e3a5f 100%);
    color: #ffffff;
    padding: 20px 24px;
    border-radius: 10px;
    border-bottom: 4px solid #f59e0b;
    margin-bottom: 14px;
  }}
  .hero .kicker {{
    font-size: 9pt;
    letter-spacing: 1.4px;
    text-transform: uppercase;
    color: #fde68a;
    font-weight: bold;
    margin-bottom: 4px;
  }}
  .hero h1 {{
    margin: 0 0 6px 0;
    font-size: 21pt;
    line-height: 1.15;
    color: #ffffff;
  }}
  .hero p {{
    margin: 0;
    font-size: 10.5pt;
    color: #e2e8f0;
  }}
  .badge-row {{
    margin-top: 10px;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .pill {{
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.28);
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 8.8pt;
    font-weight: bold;
    color: #fef08a;
  }}
  h2.sec {{
    font-size: 13.5pt;
    color: #14532d;
    border-bottom: 2px solid #14532d;
    padding-bottom: 3px;
    margin: 16px 0 8px 0;
    page-break-after: avoid;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .marks-tag {{
    background: #14532d;
    color: #ffffff;
    font-size: 9pt;
    padding: 2px 8px;
    border-radius: 4px;
    letter-spacing: 0.4px;
  }}
  .marks-tag.gold {{ background: #b45309; }}
  .marks-tag.navy {{ background: #1e3a5f; }}
  h3.sub {{
    font-size: 11.2pt;
    color: #1e3a5f;
    margin: 10px 0 4px 0;
    page-break-after: avoid;
  }}
  .alert {{
    background: #fef2f2;
    border: 1.5px solid #dc2626;
    border-left: 6px solid #dc2626;
    border-radius: 6px;
    padding: 10px 13px;
    margin: 10px 0 12px 0;
    break-inside: avoid;
  }}
  .alert-title {{
    color: #991b1b;
    font-weight: bold;
    font-size: 10.8pt;
    margin-bottom: 4px;
  }}
  .callout {{
    background: #f0fdf4;
    border: 1px solid #86efac;
    border-left: 5px solid #15803d;
    border-radius: 6px;
    padding: 9px 12px;
    margin: 8px 0 10px 0;
    break-inside: avoid;
  }}
  .callout.amber {{
    background: #fffbeb;
    border-color: #fcd34d;
    border-left-color: #d97706;
  }}
  .callout.blue {{
    background: #eff6ff;
    border-color: #bfdbfe;
    border-left-color: #1e3a5f;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 11px 0;
    font-size: 9.5pt;
  }}
  th {{
    background: #14532d;
    color: #ffffff;
    text-align: left;
    padding: 5.5px 7px;
    border: 1px solid #14532d;
    font-weight: bold;
  }}
  th.navy {{ background: #1e3a5f; border-color: #1e3a5f; }}
  td {{
    padding: 5px 7px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  tr {{ break-inside: avoid; }}
  td.num, th.num {{ text-align: center; white-space: nowrap; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.8pt;
    background: #f1f5f9;
    color: #0f172a;
    padding: 0.5px 4px;
    border-radius: 3px;
    border: 0.5px solid #cbd5e1;
  }}
  pre.flow {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.6pt;
    line-height: 1.38;
    background: #0f172a;
    color: #e2e8f0;
    padding: 9px 12px;
    border-radius: 6px;
    white-space: pre-wrap;
    margin: 6px 0 10px 0;
    break-inside: avoid;
  }}
  .qa {{
    border: 1px solid #cbd5e1;
    border-left: 4px solid #1e3a5f;
    border-radius: 5px;
    padding: 7px 10px;
    margin-bottom: 7px;
    background: #ffffff;
    break-inside: avoid;
  }}
  .qa .q {{
    font-weight: bold;
    color: #1e3a5f;
    margin-bottom: 3px;
  }}
  .qa .a {{
    color: #0f172a;
    margin: 0;
  }}
  ul {{ margin: 4px 0 8px 0; padding-left: 18px; }}
  li {{ margin-bottom: 3px; }}
  .pb {{ page-break-before: always; }}
  .grid2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    break-inside: avoid;
  }}
  .card {{
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 10px;
    background: #f8fafc;
  }}
</style>
</head>
<body>

<div class="hero">
  <div class="kicker">KMIT B.Tech II Year I Semester (KR24) &middot; SDC-1 A.Y. 2026-27 Evaluation Handbook</div>
  <h1>CropSense AI — Complete Evaluator Viva &amp; 40-Mark Master Guide</h1>
  <p>Structured strictly around the official KMIT 40-Mark Evaluator Rubric (Presentation &bull; Code Execution &bull; Database Design &bull; Stakeholder Usage &bull; Innovation) with exact file paths, SQL schemas, ML math, live demo script, and rapid-fire defense answers.</p>
  <div class="badge-row">
    <span class="pill">Total Score Target: 40 / 40 Marks</span>
    <span class="pill">Code Execution Heavyweight: 20 Marks</span>
    <span class="pill">-5M Toy-Wrapper Penalty Protected</span>
    <span class="pill">RF Test Acc: 99.55% | CV: 99.60%</span>
  </div>
</div>

<table>
  <tr>
    <th>Evaluation Parameter</th>
    <th>Official Criteria Summary</th>
    <th class="num">Marks</th>
    <th>Your Key CropSense Proof Point</th>
  </tr>
  <tr><td><b>A. Presentation</b></td><td>Problem statement, objectives, architecture, clarity &amp; PPT</td><td class="num"><b>5</b></td><td>9-slide animated deck + 4-tier architecture diagram</td></tr>
  <tr><td><b>B. Code Execution</b></td><td>Live execution, source code mastery, flow, integration, ML &amp; tests</td><td class="num"><b>20</b></td><td>FastAPI + NumPy RF/OOD + Ollama + 13/13 Pytest + Chrome E2E</td></tr>
  <tr><td><b>C. Database Design</b></td><td>Schema, relationships, normalization, CRUD &amp; integrity</td><td class="num"><b>5</b></td><td>7 InnoDB tables (<code>db/schema.sql</code>) + FK cascades + SQLite fallback</td></tr>
  <tr><td><b>D. Stakeholder Usage</b></td><td>User roles, workflow demo, UI/UX, accessibility &amp; real usability</td><td class="num"><b>5</b></td><td>Farmer vs Single Admin RBAC, 22-crop load table, EN/TE/HI UI</td></tr>
  <tr><td><b>E. Project Innovation</b></td><td>Novelty, unique features, problem solving, impact &amp; scalability</td><td class="num"><b>5</b></td><td>IsolationForest OOD guard + Ollama local GPU/cloud fallback + Three.js</td></tr>
  <tr><td colspan="2"><b>TOTAL EVALUATION SCORE</b></td><td class="num"><b>40</b></td><td><b>Zero -5M deduction risk when all 4 tiers are demoed</b></td></tr>
</table>

<div class="alert">
  <div class="alert-title">CRITICAL WARNING RULE (-5 MARKS PENALTY): Why Evaluators Cut 5 Marks &mdash; And Your Exact Shield</div>
  <b>Official Rule:</b> <i>"Projects that demonstrate only a simple input-and-prediction mechanism (i.e., taking basic user input and displaying a predicted output without substantial implementation, functionality, or integration) will be awarded a deduction of 5 marks (-5M)."</i>
  <p style="margin:5px 0 0 0;"><b>Your 20-Second Winning Rebuttal:</b> "Sir/Ma'am, CropSense is NOT a 10-line form calling <code>model.predict()</code>. Look at five integrated engineering layers: (1) Salted PBKDF2-SHA256 Auth &amp; Single-Admin RBAC; (2) A 7-table MySQL 8.0 database with Foreign Keys and automatic Vercel SQLite fallback; (3) Dual-stage Safety using Dataset Range Checks + <code>IsolationForest</code> + nearest-crop Z-distance OOD anomaly detection; (4) Local Ollama (<code>qwen3:4b</code>) AI Agronomy Blueprint &amp; Concierge Q&amp;A synced directly to the predicted crop; and (5) Live 22-crop Admin CMS + EN/TE/HI trilingual interface + 13 passing automated Pytest integration tests."</p>
</div>

<div class="pb"></div>

<h2 class="sec"><span>Section A: Presentation Mastery</span><span class="marks-tag">5 Marks (5 &times; 1M)</span></h2>
<table>
  <tr><th style="width:24%">Sub-Criterion (1M Each)</th><th>Exact 2-Sentence Evaluator-Ready Answer</th></tr>
  <tr><td><b>1. Problem Identification &amp; Objectives</b></td><td>Smallholders lack rapid soil-NPK/pH guidance, while naive ML models predict blindly even on impossible inputs and give English-only labels without cultivation steps. Our objectives: Best-3 ranked recommendations across 22 crops, OOD anomaly warnings, trilingual EN/TE/HI field plans, and persisted Farmer/Admin role workflows.</td></tr>
  <tr><td><b>2. Methodology &amp; Architecture</b></td><td>We implemented a 4-tier architecture: (1) Three.js + HTML/JS UI, (2) FastAPI + Pydantic validation + Bearer RBAC middleware, (3) ML &amp; AI tier combining GridSearchCV Random Forest + IsolationForest + Ollama LLM/Rule fallback, and (4) 7-table MySQL 8.0 locally / <code>/tmp</code> SQLite on Vercel.</td></tr>
  <tr><td><b>3. Technology Stack &amp; Tools</b></td><td>Python 3.14, FastAPI, Uvicorn, Pydantic v2, Scikit-learn 1.9.0, NumPy (zero-pandas inference), Joblib, PyMySQL, Cryptography/Hashlib PBKDF2, MySQL 8.0.46, Ollama (<code>qwen3:4b</code>), Three.js, Pytest, Node.js, Git/GitHub, and Vercel CLI.</td></tr>
  <tr><td><b>4. Clarity of Explanation</b></td><td>Never read paragraphs off slides. Use the Pattern: <i>Problem &rarr; Soil Values Enter &rarr; OOD Guard Checks &rarr; RF Ranks Best 3 &rarr; MySQL Logs Row &rarr; AI Search Generates Stages &rarr; Admin Audits Metrics</i>.</td></tr>
  <tr><td><b>5. PPT Structure &amp; Demo Readiness</b></td><td>Keep all 9 slides crisp (Slide 1 Title/Radar &rarr; Contents &rarr; Intro &rarr; Requirement &rarr; Architecture/DB &rarr; Modules/Tests &rarr; Benchmarks/Challenges &rarr; Live URLs &rarr; Thank You), then open browser tabs pre-loaded to Home, Crop Rec, AI Search, and Admin.</td></tr>
</table>

<div class="pb"></div>

<h2 class="sec"><span>Section B: Code Execution &amp; Deep Technical Viva</span><span class="marks-tag gold">20 Marks (Critical Core!)</span></h2>

<h3 class="sub">B1. Successful Complete Application Execution Runbook (4 Marks)</h3>
<div class="callout">
  <b>Keep 3 Verification Proof Points Ready Before Your Turn:</b>
  <ul>
    <li><b>Command 1 (Local Stack):</b> <code>.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000</code> (Check <code>http://127.0.0.1:8000/health</code> &rarr; proves <code>"model_loaded": true</code>, <code>"mysql_connected": true</code>, and <code>"ollama": {{"running": true, "active_model": "qwen3:4b"}}</code>).</li>
    <li><b>Demo Logins:</b> Farmer Account = <code>farmer@cropsense.in</code> / <code>farmer123</code> | Single Admin = <code>raghav24@gmail.com</code> / <code>raghav123456</code>.</li>
    <li><b>Cloud Fallback Proof:</b> Open <code>https://cropsense-theta.vercel.app</code> if asked about cloud hosting; explain how Vercel uses <code>SqliteFallbackManager</code> in <code>/tmp</code> and instant CropSense rule engine when local GPU Ollama is unreachable.</li>
    <li><b>Two Live Input Demos:</b> (a) <b>Normal Sample:</b> Click <b>Load values</b> on <i>Rice</i> in the 22-crop table &rarr; Top-1 <b>Rice</b>, Radar overlaps, Green <code>In range</code> badges; (b) <b>OOD Safety Demo:</b> Set <code>N=240, pH=1.5, rainfall=450</code> &rarr; triggers <b>OUT_OF_RANGE + UNUSUAL</b> amber caution banner &amp; shows closest centroid Z-distance warning!</li>
  </ul>
</div>

<h3 class="sub">B2. Complete Source Code Architecture Map (4 Marks)</h3>
<table>
  <tr><th class="navy">File Path</th><th class="navy">Key Symbols / Classes</th><th class="navy">Exact Role in Execution</th></tr>
  <tr><td><code>main.py</code></td><td>Imports <code>backend.app:app</code></td><td>Root ASGI entry point launching Uvicorn on port 8000.</td></tr>
  <tr><td><code>backend/app.py</code></td><td><code>_init_db_manager()</code>, <code>disable_static_stale_cache</code>, <code>predict_crop()</code>, <code>require_admin()</code></td><td>All REST API routes, Pydantic request validation, Bearer token resolution, no-store cache headers, static frontend HTML routing.</td></tr>
  <tr><td><code>backend/ml_service.py</code></td><td><code>CropModelService</code>, <code>INPUT_CAPS</code>, <code>check_feature_ranges()</code>, <code>check_unusual_combination()</code>, <code>predict()</code></td><td>Loads <code>cropRF.pkl</code> &amp; <code>ood_detector.pkl</code>; runs pure NumPy inference (no pandas!), Best-3 ranking, univariate bounds &amp; OOD flags.</td></tr>
  <tr><td><code>backend/ollama_service.py</code></td><td><code>_is_unreachable_vercel_local()</code>, <code>choose_candidate_models()</code>, <code>format_llm_markdown_to_html()</code></td><td>Selects fast &le;5.5 GB Ollama chat models (<code>qwen3:4b</code>); skips pointless localhost wait on <code>VERCEL=1</code>; falls back cleanly to deterministic CropSense rules.</td></tr>
  <tr><td><code>db/security.py</code></td><td><code>PBKDF2_ITERATIONS = 200_000</code>, <code>hash_password()</code>, <code>verify_password()</code></td><td>16-byte cryptographic random salt + 200k-round PBKDF2-HMAC-SHA256 + <code>hmac.compare_digest()</code> timing-safe verify.</td></tr>
  <tr><td><code>db/database.py</code> &amp; <code>db/sqlite_fallback.py</code></td><td><code>DatabaseManager</code>, <code>SqliteFallbackManager</code>, <code>SINGLE_ADMIN_EMAIL</code></td><td>Pooled PyMySQL parameterized queries locally (<code>cropsense_db</code>); thread-locked <code>sqlite3</code> auto-seeded fallback in <code>/tmp</code> on Vercel.</td></tr>
  <tr><td><code>ml/train_model.py</code></td><td><code>_build_ood_artifact()</code>, <code>_evaluate_classifiers()</code>, <code>_measure_stability()</code></td><td>80/20 stratified split on 2,200 rows; benchmarks 6 models; fits GridSearchCV RF + IsolationForest + 22 class Z-centroids; tests &plusmn;5%/&plusmn;10% noise stability.</td></tr>
  <tr><td><code>frontend/*.html</code> &amp; <code>js/*.js</code></td><td><code>shared-header.js</code>, <code>crops-data.js</code>, <code>i18n.js</code>, <code>admin-common.js</code></td><td>9 pages (Home, Login, Crop Rec, AI Search, Dashboard, 4 Admin views); shared header auth guard, EN/TE/HI dictionary &amp; 22-crop loader.</td></tr>
  <tr><td><code>tests/test_api.py</code></td><td>13 automated Pytest functions</td><td>End-to-end API, PBKDF2, RBAC, history isolation, SQL validation, and Ollama/fallback mock verification.</td></tr>
</table>

<h3 class="sub">B3. Exact End-to-End Execution Flow (3 Marks) — Trace This If Evaluator Asks "Walk Through a Request!"</h3>
<pre class="flow">1. Browser UI (crop-recommendation.html) collects 7 inputs [N, P, K, temp, hum, ph, rain] or loads 1 of 22 crop presets.
2. crops-data.js calls fetch("/predict", method="POST", headers={"Authorization": "Bearer &lt;token&gt;"}) with JSON body.
3. backend/app.py middleware parses CORS, validates payload via Pydantic CropPredictRequest (rejects invalid types with HTTP 422).
4. Optional Bearer dependency resolves caller from sessions JOIN users table; app calls ml_service.predict(features).
5. backend/ml_service.py orders features into float64 numpy array [[N, P, K, temp, hum, ph, rain]] (Shape 1x7).
6. cropRF.pkl outputs 22 class probabilities via predict_proba(); np.argsort(proba)[::-1][:3] selects Best-3 crops + confidence.
7. check_feature_ranges() flags values outside dataset min/max; check_unusual_combination() runs StandardScaler -> IsolationForest
   (threshold -0.0069) AND Euclidean RMS Z-distance to nearest of 22 crop centroids (threshold 1.2049).
8. backend/app.py logs full input row, top crop, confidence, alternatives JSON, warnings JSON into predictions table via %s SQL.
9. JSON returns to UI &rarr; Confidence ring animates, Best-3 bars update, Radar SVG draws field vs crop polygon, state saves per user.
10. Clicking "Next: Crop Growth &amp; Plan" routes to /ai-crop-search &rarr; POST /api/ai-plan &rarr; Ollama qwen3:4b (local) or Rule Fallback!</pre>

<h3 class="sub">B4. Module Integration &amp; Dual-Mode Cloud Adaptation (4 Marks)</h3>
<ul>
  <li><b>Database Auto-Switching (<code>_init_db_manager()</code> in <code>backend/app.py</code>):</b> Checks <code>VERCEL</code> env flag and <code>MYSQL_HOST</code>. Locally connects to MySQL 8.0.46 via <code>DatabaseManager</code>; on Vercel serverless containers with no remote MySQL host, swaps to <code>SqliteFallbackManager</code> automatically so every endpoint calls the exact same method signatures.</li>
  <li><b>Why No Pandas in Runtime?</b> Vercel Python serverless bundles fail or exceed cold-start/size limits if both <code>scikit-learn</code> and large <code>pandas</code> binaries are shipped. Inference in <code>backend/ml_service.py</code> uses lightweight NumPy <code>1x7</code> arrays directly while keeping pandas strictly inside offline training (<code>ml/train_model.py</code>).</li>
  <li><b>Stale Browser Cache Fix:</b> HTTP middleware <code>disable_static_stale_cache</code> attaches <code>Cache-Control: no-store, must-revalidate</code> to HTML/JS/CSS responses so UI updates propagate immediately without stale cached JS bounds.</li>
</ul>

<div class="pb"></div>

<h3 class="sub">B5. Machine Learning Algorithms &amp; Math Grilling (3 Marks)</h3>
<table>
  <tr><th>Classifier Benchmarked</th><th class="num">5-Fold CV</th><th class="num">Holdout Test (440)</th><th class="num">Macro-F1</th></tr>
  __CLF_ROWS__
</table>
<p><b>Feature Importances (Gini Impurity Reduction):</b> __FI_TEXT__.</p>

<div class="qa">
  <div class="q">Q: Why tuned Random Forest (<code>n_estimators=100, max_depth=10, min_samples_split=5</code>) over Decision Tree, SVM, or Deep Learning?</div>
  <p class="a">A single Decision Tree (97.95%) overfits noisy boundary splits. Random Forest averages 100 decorrelated trees trained on bootstrap samples with <code>sqrt(7)</code> random features per split, reducing variance and achieving the highest <b>99.55%</b> holdout test and <b>99.60%</b> CV accuracy. Restricting <code>max_depth=10</code> and <code>min_samples_split=5</code> prevents leaf memorization, executes in &lt;5 ms on CPU without needing GPU deep learning, and natively yields calibrated class probabilities for Best-3 ranking.</p>
</div>
<div class="qa">
  <div class="q">Q: Explain your two-part Out-of-Distribution (OOD) Guardrail math in <code>ml/train_model.py</code> &amp; <code>backend/ml_service.py</code>.</div>
  <p class="a"><b>Layer 1 (Univariate):</b> Checks each input against dataset min/max bounds (e.g., <code>N: 0–140</code>, <code>P: 5–145</code>, <code>K: 5–205</code>, <code>pH: 3.5–9.94</code>, <code>Temp: 8.83–43.68°C</code>, <code>Hum: 14.26–99.98%</code>, <code>Rain: 20.21–298.56 mm</code>).<br>
  <b>Layer 2 (Multivariate):</b> Even if every single value is inside min/max individually, an impossible combination (e.g., cactus desert temperature + rice flooding rainfall + high pH) is caught by (a) <code>IsolationForest(n_estimators=200, contamination=0.02)</code> trained on scaled features (<code>iso_threshold = -0.006883</code> at 1.5th percentile), AND (b) minimum Root-Mean-Square Z-distance across all 22 crop centroids <code>sqrt(mean(((vec - mu_c) / std_c)^2))</code> (using std floor <code>0.25 * global_std</code>; flagged if distance &gt; <code>1.2049</code> 99.5th percentile)!</p>
</div>
<div class="qa">
  <div class="q">Q: How did you validate stability against noisy sensor measurements?</div>
  <p class="a"><code>_measure_stability()</code> perturbs all 440 test rows by &plusmn;5% and &plusmn;10% Gaussian/multiplicative noise. At <b>&plusmn;5% noise</b>, Top-1 accuracy stays <b>85.45%</b> and true crop remains inside Top-3 <b>97.18%</b> of the time (at &plusmn;10% noise: 61.50% Top-1 / 85.36% Top-3). Single-feature &plusmn;5% stress shows 100.0% retention for pH and &ge;95.0% across Rainfall/NPK.</p>
</div>

<h3 class="sub">B6. Output Validation, Error Handling &amp; Testing (2 Marks)</h3>
<ul>
  <li><b>HTTP Status Discipline:</b> Invalid fields/DB names return HTTP <code>400</code>/<code>422</code>; failed login returns <code>401</code>; farmer attempting admin registration or admin endpoints returns <code>403 Forbidden</code>; unknown crop returns <code>404</code>; unavailable service degrades gracefully with HTTP <code>503</code> or safe rule-based fallback.</li>
  <li><b>Verified Automated Checks:</b> <b>13/13 Pytest tests pass</b> covering PBKDF2 hashing, health checks, real crop tuple predictions, catalog/advisories API, RBAC lockout, user history isolation, SQL injection regex/identifier checks, Ollama mocks &amp; fallback; plus <b><code>node --check</code> passed across all 4 JS files + 9 inline HTML scripts</b> and live Chrome CDP verification.</li>
</ul>

<div class="pb"></div>

<h2 class="sec"><span>Section C: Database Design &amp; CRUD Mastery</span><span class="marks-tag navy">5 Marks (5 &times; 1M)</span></h2>
<table>
  <tr><th>Table (InnoDB)</th><th>Primary &amp; Foreign Keys</th><th>Constraints / Indexes / Role</th></tr>
  <tr><td><code>1. users</code></td><td><b>PK:</b> <code>id</code> (AUTO_INCREMENT)</td><td><code>UNIQUE(email)</code>, <code>ENUM('farmer','admin')</code>, <code>ENUM('en','te','hi')</code>, <code>INDEX(role)</code>. Stores salted PBKDF2 hashes.</td></tr>
  <tr><td><code>2. sessions</code></td><td><b>PK:</b> <code>token</code> (VARCHAR 96)<br><b>FK:</b> <code>user_id &rarr; users(id)</code></td><td><code>ON DELETE CASCADE</code> (auto-cleans tokens if user removed); tracks <code>expires_at</code> (7 days).</td></tr>
  <tr><td><code>3. crops</code></td><td><b>PK:</b> <code>id</code></td><td><code>UNIQUE(crop_name)</code>; stores 22 crop guides (<code>season</code>, <code>duration</code>, <code>irrigation_method</code>, etc.) + 7 ideal DECIMAL targets.</td></tr>
  <tr><td><code>4. predictions</code></td><td><b>PK:</b> <code>id</code><br><b>FK:</b> <code>user_id &rarr; users(id)</code></td><td><code>ON DELETE SET NULL</code>; indexes on <code>predicted_crop</code>, <code>user_email</code>, <code>created_at</code>; logs 7 DECIMAL inputs + JSON alternatives/warnings.</td></tr>
  <tr><td><code>5. crop_statuses</code></td><td><b>PK:</b> <code>id</code></td><td>Tracks Admin-published regional advisories (<code>Optimal</code> / <code>Watch</code> / <code>Alert</code>) with <code>ON UPDATE CURRENT_TIMESTAMP</code>.</td></tr>
  <tr><td><code>6. teams</code></td><td><b>PK:</b> <code>id</code></td><td>Stores regional agronomy teams (Warangal, Hyderabad), lead agronomist, active status.</td></tr>
  <tr><td><code>7. ai_consultations</code></td><td><b>PK:</b> <code>id</code></td><td><code>INDEX(crop_name)</code>; logs user email, prompt question, generated answer &amp; engine tag (<code>ollama</code> / <code>smart-engine</code>).</td></tr>
</table>

<div class="grid2">
  <div class="callout">
    <b>Normalization &amp; Relationships Defense (2 Marks):</b>
    <ul>
      <li><b>1NF:</b> Every nutrient/climate column (<code>nitrogen..rainfall</code>) is atomic DECIMAL; no repeating columns like <code>crop1, crop2, crop3</code> in schema.</li>
      <li><b>2NF &amp; 3NF:</b> User attributes (<code>full_name, region</code>) live strictly in <code>users</code>, while crop guides live in <code>crops</code> &mdash; eliminating transitive/partial dependencies when logging predictions or sessions.</li>
      <li><b>Cascade Semantics:</b> Deleting a user cascades &amp; invalidates active <code>sessions</code> (<code>ON DELETE CASCADE</code>) while preserving statistical logs via <code>ON DELETE SET NULL</code>.</li>
    </ul>
  </div>
  <div class="callout blue">
    <b>Complete CRUD &amp; Integrity Proof (3 Marks):</b>
    <ul>
      <li><b>Create:</b> <code>POST /api/auth/register</code>, <code>POST /predict</code>, <code>POST /api/admin/teams</code>, <code>POST /api/admin/crop-status</code>, <code>POST /api/ai-consult</code>.</li>
      <li><b>Read:</b> Scoped <code>GET /api/predictions</code>, <code>GET /api/crops</code>, <code>GET /api/advisories</code>, <code>GET /api/admin/overview</code>.</li>
      <li><b>Update:</b> Admin <code>PUT /api/admin/crops/{{crop_name}}</code> updates DB crop guides/ideal targets live on Farmer pages.</li>
      <li><b>Delete / Integrity:</b> Token revocation/expiry cleanup + <code>utf8mb4_unicode_ci</code> + <code>%s</code> parameterized queries (zero SQL injection!).</li>
    </ul>
  </div>
</div>

<div class="pb"></div>

<h2 class="sec"><span>Section D: Stakeholder Usage &amp; Workflow</span><span class="marks-tag">5 Marks</span></h2>
<table>
  <tr><th>Stakeholder Role</th><th>Access Scope &amp; Real-World Workflow</th><th>UI/UX &amp; Accessibility Features</th></tr>
  <tr><td><b>1. Farmer / Grower</b><br>(<code>role='farmer'</code>)</td><td>Signs up/logs in via password &rarr; Enters 7 inputs OR clicks Load on any 22-crop row &rarr; Gets Best-3 ranked crops + OOD safety banner &rarr; Opens synced <b>AI Crop Search</b> for growth plan &amp; Q&amp;A &rarr; Tracks personal history on <b>Dashboard</b> (isolated from other users!).</td><td rowspan="2">
    &bull; Unified responsive navigation bar across all 9 views<br>
    &bull; <b>EN / &#3108;&#3142;&#3122;&#3137;&#3095;&#3137; / &#2361;&#2367;&#2344;&#2381;&#2342;&#2368;</b> trilingual dropdown in header<br>
    &bull; One-click 22-crop quick-load table (zero manual lookup friction)<br>
    &bull; Interactive Three.js hero &amp; colour-coded range badges
  </td></tr>
  <tr><td><b>2. System Admin / Agronomist</b><br>(Locked solely to <code>raghav24@gmail.com</code>)</td><td>Accesses 4 exclusive Admin tabs: (1) <b>Overview &amp; Advisories</b> (publish crop alerts &amp; add field teams), (2) <b>ML Model Details</b> (inspect 99.55% metrics &amp; test sandbox), (3) <b>API &amp; Condition</b> (latency &amp; table counts), (4) <b>22-Crop Editor</b> (live DB CRUD updates pushed to Farmers).</td></tr>
</table>

<h2 class="sec"><span>Section E: Project Innovation &amp; Future Scalability</span><span class="marks-tag gold">5 Marks (5 &times; 1M)</span></h2>
<div class="grid2">
  <div class="callout amber">
    <b>5 Key Differentiators Beyond Standard Student Projects (4M):</b>
    <ul>
      <li><b>Epistemic OOD Guardrails:</b> Dual <code>IsolationForest</code> + nearest-crop RMS Z-distance warns farmers instead of silently hallucinating crops on bad inputs.</li>
      <li><b>Hybrid Local GPU LLM + Cloud Rule Fallback:</b> Runs private <code>qwen3:4b</code> via Ollama locally while never crashing on Vercel serverless (switches in <code>&lt;15 ms</code>).</li>
      <li><b>Zero-Pandas Serverless Inference:</b> Stripped dataframe overhead so heavy scikit-learn models run inside lean Vercel Python 3.14 Lambdas.</li>
      <li><b>22-Crop Interactive Reference &amp; Live Admin CMS:</b> Farmers load verified baselines with 1 click; Admin updates guides live in DB without redeploying.</li>
    </ul>
  </div>
  <div class="callout">
    <b>Future Enhancements &amp; Scalability Roadmap (1M):</b>
    <ul>
      <li><b>Managed Cloud MySQL/Postgres:</b> Swap Vercel <code>/tmp</code> SQLite with Aiven/Neon Postgres/MySQL via single <code>.env</code> string for global persistent history.</li>
      <li><b>Live IoT &amp; IMD Telemetry:</b> Auto-ingest ESP32/LoRaWAN soil probes + live meteorological API feeds eliminating manual typing.</li>
      <li><b>Multimodal Crop Vision &amp; Cloud LLMs:</b> Add CNN leaf-disease photo classification and optional Groq/Gemini API keys alongside Ollama.</li>
    </ul>
  </div>
</div>

<div class="pb"></div>

<h2 class="sec"><span>Section F: Rapid-Fire Evaluator "Trap" Questions &amp; Winning Answers</span><span class="marks-tag navy">12 Core Trap Q&amp;As</span></h2>

<div class="qa"><div class="q">1. Your Random Forest accuracy is 99.55%. Isn't that overfitting or data leakage?</div>
<p class="a">No, Sir/Ma'am. Look at <code>ml/train_model.py</code>: we perform an 80/20 <b>stratified</b> split (1,760 train / 440 unseen holdout test rows) BEFORE fitting any scaler, grid search, or OOD detector, and report 5-fold Stratified CV (<b>99.60%</b>) alongside 6 models. Because the Kaggle 22-crop NPK/climate clusters are cleanly separated in 7D feature space (SVM &amp; Gradient Boosting also score 98.86%), 99.55% is expected — and we proved generalization under &plusmn;5% random input noise (97.18% Top-3 retention).</p></div>

<div class="qa"><div class="q">2. Why didn't you put feature scaling (StandardScaler) on your Random Forest pipeline?</div>
<p class="a">Decision Trees split axis-aligned feature thresholds (e.g., <code>rainfall &le; 148.5</code>) using Gini impurity, so monotonic feature scaling does not alter tree splits! We DO use <code>StandardScaler</code> explicitly for SVM (RBF), KNN (k=5), Logistic Regression, and our <code>IsolationForest</code> OOD detector where distances require normalized scales.</p></div>

<div class="qa"><div class="q">3. What happens if I turn off your local MySQL server right now during demo?</div>
<p class="a">Two graceful protections exist: Locally, <code>/predict</code> still succeeds using <code>cropRF.pkl</code> in memory and returns <code>db_logged: false</code> with clear error diagnostics while <code>/api/crops</code> and <code>/api/advisories</code> fall back cleanly to <code>model_metadata.json</code> and seed data. On Vercel (<code>VERCEL=1</code>), <code>SqliteFallbackManager</code> automatically activates all 7 tables inside <code>/tmp/cropsense_vercel.db</code> with zero downtime.</p></div>

<div class="qa"><div class="q">4. Can a farmer on your Vercel website run your local Ollama LLM? How did you solve that?</div>
<p class="a">A remote farmer hitting <code>cropsense-theta.vercel.app</code> cannot reach my laptop's <code>127.0.0.1:11434</code> Ollama daemon directly unless a public tunnel like ngrok exposes it. So in <code>backend/ollama_service.py</code>, <code>_is_unreachable_vercel_local()</code> detects <code>VERCEL=1</code> + localhost URL, skips any slow TCP timeout hang, and serves deterministic agronomic stage plans, Modern Tech ROI, and Q&amp;A immediately via our CropSense Rule Engine.</p></div>

<div class="qa"><div class="q">5. Why use <code>qwen3:4b</code> specifically instead of a huge 12B/70B model?</div>
<p class="a">Look at line 74 &amp; 88 of <code>backend/ollama_service.py</code>: <code>choose_candidate_models()</code> intentionally filters installed models &le;5.5 GB first (selecting <code>qwen3:4b</code> at 2.33 GB over <code>gemma4:12b</code> at 7.47 GB) so laptop 4–6 GB GPUs don't suffer CUDA out-of-memory timeouts during interactive demos. It also strips <code>&lt;think&gt;...&lt;/think&gt;</code> blocks and escapes HTML safely via <code>html.escape()</code>.</p></div>

<div class="qa"><div class="q">6. What stops a normal farmer from signing in and hitting Admin APIs like <code>PUT /api/admin/crops/rice</code>?</div>
<p class="a">Two defenses: (1) <code>/api/auth/register</code> rejects <code>role='admin'</code> with HTTP <code>403</code>; and (2) every admin route enforces <code>Depends(require_admin)</code> in <code>backend/app.py</code>, which checks BOTH <code>role == 'admin'</code> AND exact email match <code>email == 'raghav24@gmail.com'</code> (Single-Admin RBAC lock). UI guards in <code>shared-header.js</code> also redirect non-admins immediately.</p></div>

<div class="qa"><div class="q">7. Can Farmer A view Farmer B's prediction history via <code>/api/predictions?user_email=farmerB</code>?</div>
<p class="a">No! Tested explicitly by <code>TC-10 (test_user_scoped_history_isolation)</code>. Function <code>_resolve_history_email(user, requested_email)</code> ignores the query parameter completely for regular authenticated farmers and forces <code>user['email']</code>; only the verified Single Admin (<code>raghav24@gmail.com</code>) can inspect another user's records.</p></div>

<div class="qa"><div class="q">8. How do you hash passwords and prevent timing attacks or SQL injection?</div>
<p class="a"><code>db/security.py</code> generates a unique 16-byte random salt via <code>secrets.token_bytes(16)</code>, computes <code>hashlib.pbkdf2_hmac('sha256', ..., 200_000)</code> iterations, stores <code>pbkdf2_sha256$salt$hash</code>, and compares digests using constant-time <code>hmac.compare_digest()</code>. All MySQL/SQLite calls use parameterized placeholders (<code>%s</code> / <code>?</code>), and <code>/api/db/connect</code> regex-validates DB names to reject injection syntax.</p></div>

<div class="qa"><div class="q">9. What does your UI do if a user types invalid or extreme values like <code>pH = 1.0</code> or clears inputs?</div>
<p class="a">On the frontend, sliders use practical bounds (<code>N 0-250, P 0-250, K 0-300, pH 0-14, Temp 0-60, Hum 0-100, Rain 0-500</code>) with live green <code>In range</code> vs orange <code>Out (...)</code> dataset badges and safe zero/edit handling without cursor-jump lockups. In backend <code>ml_service.py</code>, it marks <code>status="OUT_OF_RANGE"</code>, lowers trust badge to <code>UNUSUAL</code>, and warns the farmer not to blindly trust extrapolation.</p></div>

<div class="qa"><div class="q">10. Show me in code where the 22-crop quick-load table talks to the prediction &amp; AI Search pages!</div>
<p class="a"><code>frontend/js/crops-data.js</code> stores the shared 22-crop ideal values and exposes <code>CropSenseShared.setFieldState()</code>. On <code>crop-recommendation.html</code>, clicking <b>Load values</b> or picking from the dropdown fills all 7 inputs, persists <code>cs_field_state::&lt;email&gt;</code> per user, triggers <code>predictApi()</code>, and when navigating to <code>/ai-crop-search</code>, reads that synced crop + live NPK/pH/Rainfall state to update KPI cards and regenerate the cultivation blueprint automatically.</p></div>

<div class="qa"><div class="q">11. Why did you keep <code>user_email</code> AND <code>user_id (FK)</code> in <code>predictions</code> — isn't that unnormalized?</div>
<p class="a">Intentional audit design: <code>user_id</code> has <code>FOREIGN KEY ... ON DELETE SET NULL</code> for strict referential integrity, while storing <code>user_email</code> preserves fast indexed queries (<code>idx_predictions_user</code>) and keeps anonymous/guest demo traces queryable without forcing mandatory registration to try the ML endpoint.</p></div>

<div class="qa"><div class="q">12. Why didn't you ship a React build or heavy CSS framework on the frontend?</div>
<p class="a">Zero-build modular HTML5 + ES6 modules (<code>shared-header.js</code>, <code>crops-data.js</code>, <code>i18n.js</code>, <code>admin-common.js</code>) load instantaneously over FastAPI/Vercel Edge with no Webpack/Vite compile pipeline, keeping total bundle overhead tiny alongside Three.js WebGL 3D scenes.</p></div>

<div class="callout" style="margin-top:10px;">
  <b>Final 60-Second Pre-Viva Checklist (Do This Right Before You Enter the Room!):</b>
  <ol style="margin:4px 0 0 0; padding-left:18px;">
    <li>Confirm Ollama is running (<code>ollama list</code> shows <code>qwen3:4b</code>) &amp; MySQL80 service is active.</li>
    <li>Start Uvicorn: <code>.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000</code> and verify <code>/health</code> shows all green.</li>
    <li>Run <code>.\.venv\Scripts\python.exe -m pytest -q</code> once to show evaluator <b>13 passed</b> in ~5 seconds if requested.</li>
    <li>Open 4 browser tabs: (1) <code>CropSense_Presentation.pptx</code>, (2) <code>http://127.0.0.1:8000/crop-recommendation</code>, (3) <code>http://127.0.0.1:8000/login</code>, and (4) <code>https://cropsense-theta.vercel.app</code>.</li>
  </ol>
</div>

</body>
</html>
"""
        .replace("{{", "{")
        .replace("}}", "}")
        .replace("__CLF_ROWS__", clf_rows)
        .replace("__FI_TEXT__", fi_text)
    )


def main() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    html_str = build_html(meta)
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cs_viva_") as tmpdir:
        tmp_path = pathlib.Path(tmpdir)
        html_file = tmp_path / "viva_prep.html"
        prof_dir = tmp_path / "prof"
        html_file.write_text(html_str, encoding="utf-8")
        subprocess.run(
            [
                CHROME_PATH,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--user-data-dir={prof_dir}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={OUT_PDF}",
                html_file.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    print(f"VIVA PDF CREATED: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
