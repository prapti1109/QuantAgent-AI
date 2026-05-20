@echo off
REM QuantAgent AI — Start all services
echo [INFO] Starting QuantAgent AI...

REM Start FastAPI backend in background
start "QuantAgent Backend" cmd /k "cd /d %~dp0.. && venv\Scripts\activate && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"

REM Wait 3 seconds for backend to initialize
timeout /t 3 /nobreak >nul

REM Start Streamlit frontend
start "QuantAgent Frontend" cmd /k "cd /d %~dp0.. && venv\Scripts\activate && streamlit run frontend/app.py --server.port 8501"

echo [OK] Both services started.
echo  Backend:  http://localhost:8000
echo  Frontend: http://localhost:8501
echo  API Docs: http://localhost:8000/docs
