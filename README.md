# Custom SQL Agent

Ask questions about a SQLite database in plain English. A five-node LangGraph
workflow reads the schema, writes SQL, runs it, retries on errors and answers.

## Workflow

```text
schema -> generate_sql -> execute -> answer
                            |  ^
                            v  |
                            retry   (at most 2 times)
```

## Read-only protection

1. **Query validation:** one `SELECT` or `WITH` statement, write keywords
   rejected (string literals and comments are ignored).
2. **Database enforcement:** SQLite is opened with `mode=ro`, and an authorizer
   allows only read operations.

Queries also stop after 20 seconds and return at most 100 rows.

## Stack

Python, LangGraph, a local model through Ollama (Gemini optional), SQLAlchemy,
SQLite, FastAPI, and plain HTML/CSS/JavaScript.

## Dataset

The Olist Brazilian e-commerce CSV files, zipped as `archive.zip` in the
project folder. `python -m app.database.setup_db` loads them into
`sql_agent.db` (the geolocation file is skipped).

## Changing the dataset

The new dataset must be a `.zip` of CSV files, each with a header row.

1. Put the zip in the project folder.
2. Edit `app/dataset.py`:

   | Setting | What to put there |
   |---|---|
   | `ARCHIVE` | Name of the zip file |
   | `REMOVE_FROM_NAMES` | Text to strip from file names, or `[]` |
   | `SKIP_FILES` | CSV files you don't want, or `[]` |
   | `FOREIGN_KEYS` | How the tables join, or `[]` for a single table |
   | `NOTES` | Facts the column names don't show, or `""` |
   | `EVAL_CASES`, `HOLDOUT_CASES` | New questions with their correct SQL (`[]` for none in the first) |

3. Rebuild: `python -m app.database.setup_db`
4. Check: `python evaluate.py`
5. Optional: change the example question in `frontend/index.html`, and this
   Dataset section.

The agent reads table and column names from the database itself, and the tests
use their own small database, so neither needs changing. For Excel or JSON
data, convert it to CSV first.

## Setup (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
ollama pull qwen2.5-coder:1.5b  # with the Ollama server running
python -m app.database.setup_db
```

## Run

```powershell
uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd frontend
python -m http.server 5500
```

Open http://127.0.0.1:5500.

## Test

```powershell
python -m pytest        # offline, no API key needed
python evaluate.py      # accuracy on the questions in app/dataset.py
```
