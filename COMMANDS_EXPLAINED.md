## Commands to Run This App (and Why)

This document explains **all the commands you need to run** after cloning/forking this repo, and **why** each one matters.

Assumptions:
- You are in the project root: `cucumber-semantic-search`
- You have Python 3.9+ and Docker installed

---

### 0. (Optional) Create and Activate a Virtual Environment

**Command:**

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

**Why:**  
Keeps this project’s Python dependencies isolated from your global Python environment.

**When to re-run:**  
Only once per machine. After that, just run `source venv/bin/activate` whenever you work on this project.

---

### 1. Install Python Dependencies

**Command:**

```bash
pip install -r requirements.txt
```

**Why:**  
Installs all required Python libraries:
- `psycopg2-binary` for PostgreSQL
- `sentence-transformers` and friends for embeddings
- `gherkin-official` for parsing `.feature` files
- `streamlit` for the UI
- `openai` for talking to an OpenAI-compatible local LLM (e.g. Ollama)

**When to re-run:**
- After pulling changes that update `requirements.txt`
- After recreating your virtual environment

---

### 2. Start PostgreSQL with pgvector (via Docker)

**Command:**

```bash
docker-compose up -d
```

**Why:**  
Starts a PostgreSQL instance (with the `pgvector` extension) defined in `docker-compose.yml`.  
This database stores:
- Parsed scenarios
- Vector embeddings
- Full-text search (`tsvector`) data

**When to re-run:**
- After a reboot or any time containers are stopped
- Use `docker-compose ps` to check status

---

### 3. Set Up the Database Schema

**Command:**

```bash
python scripts/setup_database.py
```

**What it does:**
- Ensures the database exists
- Enables the `vector` extension
- **Creates or recreates** the `cucumber_scenarios` table with columns like:
  - `feature_file`, `feature_name`, `scenario_name`
  - `scenario_text` (normalized text for embeddings/search)
  - `scenario_gherkin` (raw Gherkin used for RAG context)
  - `embedding` (pgvector)
  - `scenario_tsv` (full-text index)
- Creates vector and full-text indexes

**Why:**  
You must run this at least once so the schema (including `scenario_gherkin`) exists before inserting data.

**When to re-run:**
- After changing the schema in `scripts/setup_database.py`
- After dropping the database or table

> Note: Re-running this script **drops and recreates** `cucumber_scenarios`, so you will need to regenerate embeddings afterward.

---

### 4. Generate and Store Embeddings

**Command:**

```bash
python scripts/generate_embeddings.py
```

**What it does:**
- Parses all `.feature` files in the `features/` directory using the Gherkin parser
- For each scenario:
  - Builds a combined `scenario_text` (used for embeddings + full-text search)
  - Builds `scenario_gherkin` (raw Gherkin block used when prompting the LLM)
- Generates vector embeddings using the configured sentence-transformers model
- **Truncates** the `cucumber_scenarios` table
- Inserts:
  - `scenario_text`
  - `scenario_gherkin`
  - `embedding`
  - `scenario_tsv` (via `to_tsvector` on `scenario_text`)

**Why:**  
Populates the database with data the app will search and use as context for RAG.  
Without this, the UI will show no scenarios or search results.

**When to re-run:**
- After adding, removing, or editing `.feature` files under `features/`
- After recreating the database schema

---

### 5. Start the Local LLM Server (Ollama)

There are two steps: **start the Ollama server**, then **run a model**.

**Commands:**

```bash
ollama serve
```

In another terminal:

```bash
ollama run llama3.2
```

**What they do:**
- `ollama serve` starts the Ollama HTTP server (by default on `http://localhost:11434`).
- `ollama run llama3.2`:
  - Downloads the `llama3.2` model (first time only)
  - Keeps it loaded for inference

**Why:**  
The app talks to an OpenAI-compatible API at `LLM_BASE_URL` (default `http://localhost:11434/v1`).  
Without `ollama serve` + a running model, the **“Generate test case”** tab cannot call the LLM.

**When to re-run:**
- `ollama serve`: after reboot, or if you close the Ollama server
- `ollama run llama3.2`: when you want that model loaded again (or you switch models)

> You can change the model by running a different `ollama run ...` command and updating `LLM_MODEL` in `.env` if needed.

---

### 6. Configure Environment (Optional but Recommended)

**Command (example `.env`):**

```bash
cat > .env << 'EOF'
DB_HOST=localhost
DB_PORT=5434
DB_NAME=cucumber_db
DB_USER=cucumber_user
DB_PASSWORD=cucumber_pass

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
RAG_TOP_K=5
EOF
```

**Why:**  
Lets you override defaults in `config.py` without changing code.  
This is particularly useful when:
- Using a remote database
- Changing the embedding model
- Pointing to a different LLM server or model

**When to re-run:**
- Only when you want to change configuration values

---

### 7. Run the Streamlit App

**Command:**

```bash
streamlit run app.py
```

**Why:**  
Starts the web UI at `http://localhost:8501`, providing:
- **Search tab**: semantic + full-text search over your Cucumber scenarios
- **Generate test case tab**: RAG-based Gherkin scenario generation using your existing scenarios as context

**Prerequisites before running this:**
- PostgreSQL container is running (`docker-compose up -d`)
- Database schema and data are in place (`scripts/setup_database.py` + `scripts/generate_embeddings.py`)
- Local LLM (via Ollama or similar) is running, if you plan to use the **Generate** tab

**When to re-run:**
- Any time you want to start the app; stop with `Ctrl+C` in the terminal

---

### Quick Start Cheat Sheet

From a fresh clone (assuming Docker + Python are installed):

```bash
cd cucumber-semantic-search

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

docker-compose up -d

python scripts/setup_database.py
python scripts/generate_embeddings.py

ollama serve                # in one terminal
ollama run llama3.2         # in another terminal

streamlit run app.py        # in your dev terminal
```

Follow these in order and you’ll have the full semantic search + RAG-backed test generation app running end-to-end.

