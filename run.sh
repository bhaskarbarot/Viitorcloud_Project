#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
#  Agentic RAG — full setup after git clone (Linux / macOS / Git Bash)
#  Usage:   chmod +x run.sh && ./run.sh
# ═══════════════════════════════════════════════════════════════════

set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
step() { echo -e "\n${CYAN}[$1]${NC} $2"; }
ok()   { echo -e "${GREEN}    OK${NC} $1"; }
warn() { echo -e "${YELLOW}    !!${NC} $1"; }

echo -e "${GREEN}=== Agentic RAG — venv, requirements, Ollama, pipeline, Streamlit ===${NC}\n"

# --- Python ---
step "1/8" "Python 3.10+"
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}Install python3 from your OS package manager${NC}"
    exit 1
fi
ok "$(python3 --version)"

# --- folders ---
mkdir -p data/pdfs
if [[ ! -f data/urls.txt ]]; then
    cat > data/urls.txt <<'EOF'
# One URL per line
https://huggingface.co/learn/nlp-course/chapter1
EOF
    warn "Created sample data/urls.txt — add PDFs under data/pdfs/ or edit URLs"
fi

# --- venv ---
step "2/8" "Virtual environment"
if [[ ! -d venv ]]; then
    python3 -m venv venv
    ok "Created venv"
else
    ok "venv exists"
fi
# shellcheck source=/dev/null
source venv/bin/activate

# --- pip ---
step "3/8" "pip install -r requirements.txt"
pip install -q --upgrade pip
pip install -q -r requirements.txt
ok "requirements installed"

# --- .env ---
step "4/8" "Environment (.env)"
if [[ -f .env.example && ! -f .env ]]; then
    cp .env.example .env
    ok "Copied .env from .env.example"
elif [[ ! -f .env ]]; then
    cat > .env <<'EOF'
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
EOF
    ok "Created .env defaults"
else
    ok ".env present"
fi

# --- Ollama ---
step "5/8" "Ollama models (https://ollama.com — start service first)"
if ! command -v ollama &>/dev/null; then
    warn "ollama not found. Install, then: ollama pull nomic-embed-text && ollama pull phi3:mini && ollama pull mistral:7b-instruct"
else
    ollama pull nomic-embed-text
    ollama pull phi3:mini
    ollama pull mistral:7b-instruct
    ok "pull commands finished"
fi

# --- pipeline ---
step "6/8" "Data pipeline"
set +e
python3 scripts/run_pipeline.py
PV=$?
set -e
if [[ $PV -ne 0 ]]; then
    warn "Pipeline exit $PV — stop other Qdrant users or check logs; re-run ./run.sh later for ingest only."
fi

# --- tests ---
step "7/8" "Offline tests"
set +e
python3 scripts/test_system.py
set -e

# --- Streamlit ---
step "8/8" "Streamlit → http://localhost:8501  (Ctrl+C to stop)"
echo ""
python3 -m streamlit run ui/streamlit_app.py
