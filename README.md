# Custom SQL Agent

Ask questions about a SQLite database in plain English. This project uses a
schema-aware LangGraph workflow and an LLM to turn a question into a read-only
SQL query, run it, and explain the result.

> **Built with:** Python · LangGraph · LangChain · SQLite · SQLAlchemy ·
> FastAPI · Ollama (Gemini is also supported)

## What it does

- **Inspects the live database schema**—tables, columns, and foreign keys are
  added to the SQL-generation context.
- **Writes and runs SQLite queries** from natural-language questions.
- **Retries SQL execution errors**, with up to two repair attempts. Missing
  column errors can include a hint about which tables contain that column.
- **Answers from query results**, rather than asking the model to invent data.
- **Supports local inference** with Ollama, with Gemini available as an
  alternative provider.
- **Includes an evaluation harness** that compares generated-query results
  against hand-written reference queries.

## How a question flows

```mermaid
flowchart LR
    A[Question] --> B[Read schema]
    B --> C[Generate SQL]
    C --> D[Execute query]
    D -->|SQL error, up to 2 retries| E[Repair SQL]
    E --> D
    D -->|Success or retries exhausted| F[Answer from results]
    F --> G[Response]
```

The graph has five nodes: `schema`, `generate_sql`, `execute`, `retry`, and
`answer`. Retries are **error-driven**: a query that executes successfully but
returns the wrong result will not automatically be retried.

## Read-only safeguards and execution limits

The application has two independent database protections:

1. **SQL validation** accepts one `SELECT` or `WITH` statement and rejects
   write operations.
2. **SQLite enforcement** opens the database in read-only mode and uses an
   SQLite authorizer to deny non-read actions.

Queries are interrupted after **20 seconds** and return at most **100 rows**.
These limits apply to query execution; database setup is a separate command
that creates or replaces the database.

## Dataset

The project is configured for the **Olist Brazilian e-commerce dataset**.
Place its CSV archive at the project root as `archive.zip`, then run the
database loader. The loader imports CSV files as SQLite tables and skips the
large geolocation file by default.

The archive and generated database are intentionally excluded from Git. You
need to provide the dataset archive locally before building the database.

### Change or rebuild the dataset

Dataset-specific configuration is kept in [`app/dataset.py`](app/dataset.py):

| Setting | Purpose |
| --- | --- |
| `ARCHIVE` | Zip filename, relative to the project root |
| `REMOVE_FROM_NAMES` | Text removed from CSV filenames when making table names |
| `SKIP_FILES` | CSV files not to import |
| `FOREIGN_KEYS` | Table relationships supplied to the agent and indexed by the loader |
| `NOTES` | Dataset facts that cannot be inferred from column names alone |
| `EVAL_CASES` | Development questions and their reference SQL |
| `HOLDOUT_CASES` | Held-out questions and their reference SQL |

For a different dataset, use a zip of CSV files with header rows, update these
settings, and rebuild:

```powershell
python -m app.database.setup_db
```

The command replaces the existing SQLite database. Review the settings before
running it, especially `FOREIGN_KEYS` and `SKIP_FILES`.

## Quick start (Windows PowerShell)

### Requirements

- Python
- [Ollama](https://ollama.com/) for the default local model, **or** a Gemini API
  key if using Gemini
- The dataset archive at the project root to build and query the Olist database

### 1. Install the project

```powershell
git clone https://github.com/rajakdisham-code/custom-sql-agent-V2.git
cd custom-sql-agent-V2

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### 2. Configure a model

The default provider is Ollama. Ensure the Ollama server is running, then fetch
the configured model:

```powershell
ollama pull qwen2.5-coder:1.5b
```

To select another Ollama model, edit `OLLAMA_MODEL` in `.env`.

To use Gemini instead, set `LLM_PROVIDER=gemini` and provide `GOOGLE_API_KEY`
in `.env`. The model name is controlled by `GEMINI_MODEL`. Keep `.env` private;
it is excluded from Git.

### 3. Build the database

Put `archive.zip` in the project root, then run:

```powershell
python -m app.database.setup_db
```

The loader prints the imported tables and row counts. It creates
`sql_agent.db`, which is also excluded from Git.

### 4. Start the API and web page

In the first terminal:

```powershell
uvicorn app.main:app --reload
```

In a second terminal, from the project root:

```powershell
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Open [http://127.0.0.1:5500](http://127.0.0.1:5500) and ask a question.
The API is available at [http://127.0.0.1:8000](http://127.0.0.1:8000).

## API

`POST /query` accepts a question up to 500 characters:

```json
{
  "question": "Which payment type is used most often?"
}
```

Example response:

```json
{
  "answer": "..."
}
```

`GET /` is a simple API health endpoint. The interactive page uses the
`/query` endpoint.

## Tests and evaluation

Run the automated tests:

```powershell
python -m pytest
```

The tests are offline and use a small synthetic SQLite database and scripted
LLM responses. They cover workflow behavior, retry limits, SQL validation,
SQLite-level write protection, query timeouts, and dataset loading.

For a model-based evaluation on the configured database, run:

```powershell
python evaluate.py
```

This evaluates the development and held-out questions configured in
`app/dataset.py`. It runs the reference SQL and generated SQL against the
database, then compares their result rows. It measures **query-result
correctness**, not the quality of the final natural-language wording. The
held-out questions are project-authored, not a standardized benchmark; keep
them separate from prompt tuning if you want the score to remain meaningful.

### Previously reported local run

A run described in the project development chat used **Qwen2.5-Coder 3B** and
reported:

| Set | Result |
| --- | ---: |
| Development | 8/8 |
| Held-out | 26/32 (81%) |

Treat this as a result from that particular local run—not a guaranteed,
independently reproduced score. Results can vary with the model, database, and
environment.

## Project layout

```text
app/
  agent.py                 LangGraph workflow and prompts
  llm.py                   Ollama and Gemini provider configuration
  dataset.py               Dataset relationships, notes, and evaluation cases
  database/
    db.py                  Read-only SQLite engine
    setup_db.py            CSV-archive-to-SQLite loader
  tools/
    sql_tools.py           Schema inspection, validation, and query execution
frontend/
  index.html               Chat page
  script.js                API requests and chat behavior
  style.css                Page styling
tests/                     Offline tests using a synthetic database
evaluate.py                Model-based result comparison
```

## Configuration and generated files

- `.env` — local model/API settings; do not commit secrets.
- `archive.zip` — local dataset input; not committed.
- `sql_agent.db` — generated database; not committed.

These are excluded by `.gitignore`. The safe configuration template is
`.env.example`.
