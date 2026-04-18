@echo off
REM ═══════════════════════════════════════════════════════════════════
REM  Agentic RAG — clone → venv → requirements → .env → Ollama → pipeline → tests → Streamlit
REM  Always runs from this repo folder (safe if double-clicked).
REM  Needs: Python 3.10+, Ollama app running for pulls/chat (https://ollama.com)
REM ═══════════════════════════════════════════════════════════════════

cd /d "%~dp0"
title Agentic RAG System

echo.
echo ============================================
echo    Agentic RAG System — setup and launch
echo ============================================
echo.

echo [1/8] Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Install Python 3.10+ from https://python.org
    pause
    exit /b 1
)
python --version

if not exist "data\pdfs\" mkdir "data\pdfs" 2>nul
if not exist "data\urls.txt" (
    echo # Add one URL per line, or leave commented. > "data\urls.txt"
    echo     Created empty data\urls.txt — add URLs or put PDFs in data\pdfs\
)

echo.
echo [2/8] Virtual environment...
if not exist "venv\" python -m venv venv
call venv\Scripts\activate.bat

echo.
echo [3/8] pip + requirements.txt...
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt

echo.
echo [4/8] .env...
if exist ".env.example" (
    if not exist ".env" copy /Y ".env.example" ".env" >nul && echo     Copied .env from .env.example
)
if not exist ".env" (
    (
        echo OLLAMA_BASE_URL=http://localhost:11434
        echo OLLAMA_LLM_MODEL=mistral:7b-instruct
        echo OLLAMA_EMBED_MODEL=nomic-embed-text
        echo OLLAMA_SUMMARY_MODEL=phi3:mini
        echo REDIS_HOST=localhost
        echo REDIS_PORT=6379
        echo QDRANT_USE_EMBEDDED=true
        echo QDRANT_HOST=localhost
        echo QDRANT_PORT=6333
        echo SIMILARITY_THRESHOLD=0.35
    ) > .env
    echo     Created .env defaults ^(optional: edit; omit QDRANT_LOCAL_PATH for profile store^)
) else (
    echo     .env OK
)

echo.
echo [5/8] Ollama models ^(ensure Ollama app is running^)...
where ollama >nul 2>&1
if errorlevel 1 (
    echo     WARNING: ollama not in PATH. Install https://ollama.com then run:
    echo       ollama pull nomic-embed-text ^& ollama pull phi3:mini ^& ollama pull mistral:7b-instruct
) else (
    ollama pull nomic-embed-text
    ollama pull phi3:mini
    ollama pull mistral:7b-instruct
)

echo.
echo [6/8] Ingest PDFs + URLs into Qdrant...
echo     Put PDFs in data\pdfs\ and URLs in data\urls.txt — see README / how_to_run.md
python scripts\run_pipeline.py
if errorlevel 1 echo     ^(If lock error: stop Streamlit / other Python using Qdrant, then re-run.^)

echo.
echo [7/8] Offline tests...
python scripts\test_system.py

echo.
echo [8/8] Streamlit UI — http://localhost:8501 — Ctrl+C to stop
echo ============================================
python -m streamlit run ui\streamlit_app.py
