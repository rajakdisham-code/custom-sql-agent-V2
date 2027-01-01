# Custom SQL Agent

Ask a question about your data in plain English. The agent checks the SQLite
schema, writes a read-only query, runs it, and explains the result. The
workflow is built with LangGraph, served by FastAPI, and includes a small web
chat.

**Built with:** Python, LangGraph, LangChain, SQLite, SQLAlchemy, and FastAPI.
Ollama is the default model provider; Gemini is also supported.

> In one local run on the Olist data, Qwen2.5-Coder 3B got **8/8 development
> questions** and **120/150 held-out questions (80%)**. The evaluation set was
> written for this project; details are in [Tests and evaluation](#tests-and-evaluation).

## What it does

- Before writing a query, it reads the database's tables, columns, and
  foreign keys.
- If SQL fails, it sends the error back to the model and tries up to twice more.
  For a missing column, it can also point the model to tables that contain it.
- The final response is based on the rows returned by SQLite.
- The evaluation script compares query results with results from reference SQL.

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
`answer`.

## Read-only safeguards and execution limits

The application has two independent database protections:

1. **SQL validation** accepts one `SELECT` or `WITH` statement and rejects
   write operations.
2. **SQLite enforcement** opens the database in read-only mode and uses an
   SQLite authorizer to deny non-read actions.

Queries are interrupted after **20 seconds** and return at most **100 rows**.
These limits apply to query execution; database setup is a separate command
that creates or replaces the database.

## Large databases: table selection

| Number of tables | What the model receives |
| --- | --- |
| Up to 15 | Every table |
| More than 15 | The top 5 keyword matches, plus tables needed to join them |

The question's words are matched against table and column names; no embedding
model is used. If an SQL error names a column from a table that was not sent,
the retry adds that table. Change the limits with `TABLE_THRESHOLD` and
`TOP_K_TABLES` in `.env`. Restart the API after rebuilding the database.

Olist has 8 tables, so all of them are sent. Selection is covered by tests on a
made-up table list only; it has not been evaluated with a model or on thousands
of tables. Keyword matching can miss synonyms.

## Changes from v1 to v2

| Area | v1 | v2 (this version) |
| --- | --- | --- |
| Model | Llama 3.3 70B on Groq | Qwen2.5-Coder 3B on Ollama (Gemini optional) |
| Data | 3-table sample | Olist CSV files, 8 tables |
| Read-only protection | Word checks | SQL validation plus read-only SQLite |
| Retries | No limit of its own | At most 2, with a column hint |
| Schema sent to model | All tables | Selected tables above 15 |
| SQL prompt | Table names hardcoded | General rules and notes from `dataset.py` |
| Testing | Print scripts | Automated tests and an evaluation script |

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

### Evaluation results

A local run with **Qwen2.5-Coder 3B** on the Olist database reported:

| Set | Result |
| --- | ---: |
| Development | 8/8 |
| Held-out | 120/150 (80%) |
| error correction(when error due to some column/row name issue or syntax error) | 50% |

The 32 held-out questions are kept separate from the 8 development questions
to make the evaluation more informative. This is a project-authored test set,
not a standardized benchmark; results can vary with the model and environment.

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
