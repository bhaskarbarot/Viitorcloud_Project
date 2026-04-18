# ═══════════════════════════════════════════════════════════════════
#  Agentic RAG — full setup after git clone (Windows PowerShell)
#  Usage (from repo root):  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force   # once
#                            .\run.ps1
# ═══════════════════════════════════════════════════════════════════

Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

function Step { param($n,$t) Write-Host "`n[$n] $t" -ForegroundColor Cyan }
function Ok   { param($m) Write-Host "    OK $m" -ForegroundColor Green }
function Warn { param($m) Write-Host "    !! $m" -ForegroundColor Yellow }

Clear-Host
Write-Host "`n=== Agentic RAG — venv, requirements, Ollama, pipeline, Streamlit ===`n" -ForegroundColor Magenta

# --- Python ---
Step "1/8" "Python 3.10+"
try {
    $v = python --version 2>&1
    Ok "$v"
} catch {
    Write-Host "    Install Python from https://python.org" -ForegroundColor Red
    exit 1
}

# --- folders ---
New-Item -ItemType Directory -Force -Path "data\pdfs" | Out-Null
if (-not (Test-Path "data\urls.txt")) {
    @"
# One URL per line (lines starting with # are ignored)
https://huggingface.co/learn/nlp-course/chapter1
"@ | Set-Content -Path "data\urls.txt" -Encoding utf8
    Warn "Created sample data\urls.txt — edit or add PDFs under data\pdfs\"
}

# --- venv ---
Step "2/8" "Virtual environment"
if (-not (Test-Path "venv")) {
    python -m venv venv
    Ok "Created venv"
} else {
    Ok "venv exists"
}
$activate = Join-Path $PSScriptRoot "venv\Scripts\Activate.ps1"
if (Test-Path $activate) {
    . $activate
    Ok "venv activated"
} else {
    Warn "Activate.ps1 missing — using python from PATH"
}

# --- pip ---
Step "3/8" "pip install -r requirements.txt"
python -m pip install --upgrade pip -q
python -m pip install -r requirements.txt -q
Ok "requirements installed"

# --- .env ---
Step "4/8" "Environment (.env)"
if ((Test-Path ".env.example") -and -not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Ok "Copied .env from .env.example"
}
elseif (-not (Test-Path ".env")) {
    @"
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_LLM_MODEL=mistral:7b-instruct
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_SUMMARY_MODEL=phi3:mini
REDIS_HOST=localhost
REDIS_PORT=6379
QDRANT_USE_EMBEDDED=true
QDRANT_HOST=localhost
QDRANT_PORT=6333
SIMILARITY_THRESHOLD=0.35
"@ | Set-Content -Path ".env" -Encoding utf8
    Ok "Created .env defaults"
} else {
    Ok ".env present"
}

# --- Ollama ---
Step "5/8" "Ollama models (start Ollama app first — https://ollama.com)"
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
    Warn "ollama not in PATH. Install Ollama, then run:"
    Warn "  ollama pull nomic-embed-text; ollama pull phi3:mini; ollama pull mistral:7b-instruct"
} else {
    Ok "Pulling models (first run downloads several GB)..."
    ollama pull nomic-embed-text
    ollama pull phi3:mini
    ollama pull mistral:7b-instruct
    Ok "pull commands finished (read output for errors)"
}

# --- pipeline ---
Step "6/8" "Data pipeline (PDFs in data\pdfs, URLs in data\urls.txt)"
python scripts\run_pipeline.py
if ($LASTEXITCODE -ne 0) {
    Warn "Pipeline exited with code $LASTEXITCODE — if 'already accessed', stop Streamlit/other Python and retry."
} else {
    Ok "pipeline step completed"
}

# --- tests ---
Step "7/8" "Offline tests"
python scripts\test_system.py
if ($LASTEXITCODE -ne 0) { Warn "Some tests failed (optional for demo)" }

# --- Streamlit ---
Step "8/8" "Streamlit — http://localhost:8501 — Ctrl+C to stop"
Write-Host "`n========================================`n" -ForegroundColor Green
python -m streamlit run ui\streamlit_app.py
