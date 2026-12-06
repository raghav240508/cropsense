# CropSense (`Seed · Rain · Sun`) — Full-Stack Smart Farming AI

Connects the **Random Forest crop classifier (`ml/RAndom_forest_crop.ipynb`)**, the **3D CropSense web app (`frontend/index.html`)**, **FastAPI (`backend/app.py`)**, and **MySQL 8.0 (`db/schema.sql`)**.

## Folder Structure

```text
cropsense/
├── main.py                      # FastAPI server launcher (http://127.0.0.1:8000)
├── .env                         # MySQL connection settings (set MYSQL_PASSWORD here)
├── .env.example                 # MySQL settings template
├── setup_mysql.bat              # Interactive Windows MySQL DB creator & seeder
├── start_server.bat             # Windows server launcher
├── requirements.txt             # Python dependencies
├── backend/
│   ├── app.py                   # FastAPI routes, Pydantic validation & auth
│   └── ml_service.py            # Random Forest inference (cropRF.pkl) & guardrails
├── db/
│   ├── schema.sql               # MySQL 8.0 DDL (cropsense_db & 7 InnoDB tables)
│   ├── seed_data.py             # 22 crop agronomy guides & default Farmer/Admin users
│   └── database.py              # PyMySQL connection manager & PBKDF2 auth
├── frontend/
│   └── index.html               # 3D Journey + CropSense + AI Agent + 3D Login UI
├── ml/
│   ├── RAndom_forest_crop.ipynb # Original Jupyter notebook (99.60% CV / 99.55% test)
│   ├── train_model.py           # Reproducible training script -> cropRF.pkl
│   ├── data/Crop(1).csv         # 2,200-row dataset across 22 crops
│   └── model/                   # cropRF.pkl + model_metadata.json
├── scripts/
│   └── db_setup.py              # CLI database initializer
├── docs/
│   └── PROJECT_EXPLANATION.txt  # Complete plain-text documentation
└── tests/
    └── test_api.py              # Pytest verification suite
```

## Quick Start

1. **Create & seed the MySQL database (`cropsense_db`):**
   ```powershell
   .\.venv\Scripts\python.exe scripts\db_setup.py --user root --password YOUR_MYSQL_PASSWORD --save-env
   ```
   *(Or double-click `setup_mysql.bat`)*

2. **Start FastAPI:**
   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```
   *(Or double-click `start_server.bat`)*

3. **Open in browser:**
   - Web App: http://127.0.0.1:8000
   - API Docs: http://127.0.0.1:8000/docs
   - Health & DB Check: http://127.0.0.1:8000/health

## Vercel Cloud Setup (Shared MySQL + Online Ollama AI)

Vercel serverless functions run in the cloud and cannot reach `localhost:3306` or `127.0.0.1:11434` on a laptop:
- **Shared MySQL between Vercel & MySQL Workbench:** Point Vercel Environment Variables (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`) — and MySQL Workbench on your laptop — to a cloud MySQL server (e.g. TiDB Cloud Serverless or Aiven MySQL; TLS is auto-enabled for non-localhost hosts). Without `MYSQL_HOST`, Vercel falls back to temporary `/tmp` SQLite (`TEMP CLOUD DB`).
- **24/7 Online Ollama AI for any visitor:** Create an API key at `https://ollama.com/settings/keys`, then add `OLLAMA_API_KEY`, `OLLAMA_URL=https://ollama.com`, and `OLLAMA_MODEL=glm-5.3-flash` in Vercel Environment Variables and redeploy (`npx vercel --prod --yes`).
- **Free Local `qwen3:4b` Tunnel (while your laptop is on):** Double-click `start_online_ollama.bat` (uses free Cloudflare Tunnel `cloudflared`), which exposes local Ollama, updates Vercel `OLLAMA_URL`, and redeploys automatically.
