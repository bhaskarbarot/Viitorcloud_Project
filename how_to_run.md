### Easiest path (recommended after `git clone`)

From the repo folder, run **one** of: `run.bat` · `run.ps1` · `run.sh` — they create `venv`, install requirements, set up `.env`, pull Ollama models, run the pipeline, run offline tests, and start Streamlit. See **README → Quick start**.

---

Manual steps (same order as the scripts):

One-time (from project root)
cd D:\OneDrive\Desktop\Viitorcloud\Rag_project
.\venv\Scripts\activate
pip install -r requirements.txt
Start Ollama (app tray or terminal), then pull models:

ollama pull mistral:7b-instruct
ollama pull nomic-embed-text
ollama pull phi3:mini
(Redis is optional. Embedded Qdrant defaults to `%USERPROFILE%\.viitorcloud_rag\qdrant_data`.)

1 — Ingest data (PDFs + URLs → Qdrant)
Put PDFs in data\pdfs\ and URLs in data\urls.txt, then:

cd D:\OneDrive\Desktop\Viitorcloud\Rag_project
.\venv\Scripts\activate
python scripts\run_pipeline.py
2 — Chat UI (main app)
cd D:\OneDrive\Desktop\Viitorcloud\Rag_project
.\venv\Scripts\activate
streamlit run ui\streamlit_app.py
Open the URL Streamlit prints (usually http://localhost:8501). Use Run Pipeline in the sidebar if you prefer ingesting from the UI.

3 — Quick verification (no Ollama needed)
cd D:\OneDrive\Desktop\Viitorcloud\Rag_project
.\venv\Scripts\python.exe -m pytest scripts\test_system.py -v
Checked just now: pytest reports 12 passed; scripts\run_pipeline.py and ui\streamlit_app.py import cleanly. If Redis is not running you may see a Redis unavailable warning — caching turns off and the app still runs. Full Q&A requires Ollama running and the pipeline completed so Qdrant has vectors.

Summary
Goal	Command
Index documents
python scripts\run_pipeline.py
Run chat
streamlit run ui\streamlit_app.py
Unit tests
python -m pytest scripts\test_system.py -v
Final acceptance (Practical_Task-style + 10 KB queries; needs Ollama + pipeline for live part)
python -m pytest tests\test_final_acceptance.py -v -m "not integration"
python -m pytest tests\test_final_acceptance.py -v -s -m integration
Stop Streamlit before the **integration** run so embedded Qdrant is not locked.
Always run these from D:\OneDrive\Desktop\Viitorcloud\Rag_project with the venv activated (or use .\venv\Scripts\python.exe instead of python if you skip activate).

---

## Troubleshooting: `already accessed by another instance` / `AlreadyLocked` / `Permission denied`

Embedded Qdrant **locks its storage folder**. **Only one running program** may open it at a time.

**Default storage** (since this fix): `%USERPROFILE%\.viitorcloud_rag\qdrant_data` — **not** inside your OneDrive project folder, which avoids many Windows lock/sync issues.

**Fix (most common):** Fully stop **Streamlit** (`Ctrl+C`), close other terminals running this repo, run **Task Manager → End task** on stray `python.exe` if unsure, **then**:

`python scripts\run_pipeline.py`

After indexing finishes, start Streamlit again.

**Alternative:** Run Qdrant as a server — in `.env` set `QDRANT_USE_EMBEDDED=false`, start Docker (`docker run -p 6333:6333 qdrant/qdrant`).

**Old index:** If you previously built vectors under `./qdrant_data`, either copy that folder into `%USERPROFILE%\.viitorcloud_rag\qdrant_data` or set `QDRANT_LOCAL_PATH=D:\...\Rag_project\qdrant_data` in `.env`.

---

## Push this project to GitHub (existing folder)

Do **not** run `echo "# …" >> README.md` — that **appends** text and can ruin the real `README.md`. This repo already has a full README.

**Prerequisites:** [Git for Windows](https://git-scm.com/download/win) installed, and an **empty** new repo on GitHub (e.g. `Viitorcloud_Project`) — **do not** add a README/license on GitHub if you want a clean first push from here, or be ready to merge histories.

Open **PowerShell** or **Git Bash** in the project folder and run:

```powershell
cd D:\OneDrive\Desktop\Viitorcloud\Rag_project

git init
git add .
git status
git commit -m "Initial commit: Agentic RAG system"
git branch -M main
git remote add origin https://github.com/bhaskarbarot/Viitorcloud_Project.git
git push -u origin main
```

If **`remote origin already exists`**:

```powershell
git remote remove origin
git remote add origin https://github.com/bhaskarbarot/Viitorcloud_Project.git
git push -u origin main
```

GitHub **HTTPS** may ask for login: use your GitHub username and a **[Personal Access Token](https://github.com/settings/tokens)** (password auth for Git was removed).

`.env`, `venv/`, and `data/pdfs/` are listed in `.gitignore` — secrets and heavy files are **not** pushed.

If GitHub shows **“repository not empty”** or you added a README on the website:

```powershell
git pull origin main --allow-unrelated-histories
# resolve conflicts if any, then:
git push -u origin main
```