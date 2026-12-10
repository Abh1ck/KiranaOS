# KiranaOS — Setup Guide (Windows 11)

## Verified Local Environment (Phase 0 Audit)
- **OS:** Windows 11 Home
- **Node.js:** `v24.15.0` (`npm 11.12.1`)
- **Python 3:** `Python 3.13.7` at `C:\Users\abhis\AppData\Local\Programs\Python\Python313\python.exe`
  > **Important Windows PATH Note:** Running bare `python` in PowerShell currently resolves to an older `Python 2.7.11` (`MGLTools-1.5.7`). Always create and activate the `.venv` using the Python 3.13 path below.
- **Git:** `2.52.0.windows.1`
- **Ollama:** `0.40.21` installed at `C:\Users\abhis\AppData\Local\Programs\Ollama\ollama.exe` (needs to be started and `qwen3.5:4b` pulled before Phase 4).

---

## 1. Backend Setup (PowerShell — Phase 2+)

```powershell
cd c:\KiranaOS\backend

# Create virtual environment explicitly with Python 3.13
& "C:\Users\abhis\AppData\Local\Programs\Python\Python313\python.exe" -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Verify Python 3.13 inside venv
python --version

# Install dependencies
pip install -r requirements.txt

# Copy environment template
Copy-Item ..\.env.example .env

# Run database migrations & seed realistic kirana data
alembic upgrade head
python -m app.seed

# Start FastAPI backend
uvicorn app.main:app --reload --port 8000
```

---

## 2. Frontend Setup (PowerShell — Phase 1+)

```powershell
cd c:\KiranaOS\frontend

# Install npm packages
npm install

# Start Vite dev server
npm run dev
```
Open `http://localhost:5173`.

---

## 3. Local AI Setup (Ollama + Qwen3.5 4B — Phase 4+)

```powershell
# Start Ollama server if not already running in tray
Start-Process "C:\Users\abhis\AppData\Local\Programs\Ollama\ollama.exe" -ArgumentList "serve"

# Pull preferred quantized 4B model (~2.5-3.5 GB, fits comfortably in 16 GB RAM)
ollama pull qwen3.5:4b

# Verify model is listed
ollama list
```

---

## 4. Optional External Integrations (Mocked by Default)
All integrations work out-of-the-box in safe **Simulated / Mock Mode** for local development and hackathon demos:
- **Email:** Set `EMAIL_PROVIDER=mock` (writes to `backend/storage/outbox/`), or configure `smtp` / `resend` with `RESEND_API_KEY` or `SMTP_*` vars.
- **Telephony:** Set `TELEPHONY_PROVIDER=simulated` (uses simulated Hindi/English call flow), or configure Twilio/Exotel keys later.
- **Database:** Defaults to `sqlite:///./kiranaos.db`; switch `DATABASE_URL` to PostgreSQL for production.
