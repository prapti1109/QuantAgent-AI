@echo off
REM ====================================================
REM QuantAgent AI — First-Time Setup Script (Windows)
REM ====================================================

echo.
echo  ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗████████╗
echo ██╔═══██╗██║   ██║██╔══██╗████╗  ██║╚══██╔══╝
echo ██║   ██║██║   ██║███████║██╔██╗ ██║   ██║   
echo ██║▄▄ ██║██║   ██║██╔══██║██║╚██╗██║   ██║   
echo ╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║   ██║   
echo  ╚══▀▀═╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝   
echo           AGENT AI — Setup Script
echo.

REM --- Check Python ---
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+
    exit /b 1
)
echo [OK] Python found.

REM --- Check Ollama ---
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Ollama not found. Please install from https://ollama.ai
    exit /b 1
)
echo [OK] Ollama found.

REM --- Create Virtual Environment ---
if not exist "venv" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
)
echo [OK] Virtual environment ready.

REM --- Activate and Install ---
echo [INFO] Installing dependencies...
call venv\Scripts\activate.bat
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo [OK] Dependencies installed.

REM --- Copy .env ---
if not exist ".env" (
    copy .env.example .env
    echo [OK] Created .env from template.
) else (
    echo [SKIP] .env already exists.
)

REM --- Create Data Directories ---
if not exist "data\chroma_db" mkdir data\chroma_db
if not exist "data\sqlite" mkdir data\sqlite
if not exist "data\documents" mkdir data\documents
if not exist "data\reports" mkdir data\reports
echo [OK] Data directories created.

REM --- Pull Ollama Models ---
echo.
echo [INFO] Pulling Ollama models (this may take a while)...
echo [INFO] Pulling llama3.1:8b (primary reasoning model)...
ollama pull llama3.1:8b
echo [INFO] Pulling mistral (fast analyst model)...
ollama pull mistral
echo [OK] Models ready.

echo.
echo ============================================
echo  QuantAgent AI setup complete!
echo ============================================
echo.
echo  To start the system:
echo    1. Start backend:   venv\Scripts\activate ^& uvicorn backend.main:app --reload --port 8000
echo    2. Start frontend:  venv\Scripts\activate ^& streamlit run frontend/app.py
echo.
echo  Or use: scripts\start.bat
echo.
pause
