# Text Analytics & Word Frequency Analysis System

A Django REST Framework + PostgreSQL backend, paired with a vanilla
HTML/CSS/JS frontend, that implements the full pipeline described in the
project brief:

1. Process text datasets and extract word frequency statistics
2. Clean and transform text data before analysis
3. Generate ranked reports of the most frequent words/patterns
4. Use efficient SQL queries for analytical reporting

---

## 1. Project Structure

```
text_analytics_project/
├── manage.py
├── requirements.txt
├── text_analytics/          # Django project settings
│   ├── settings.py
│   └── urls.py
├── analyzer/                 # The core app
│   ├── models.py             # Document + WordFrequency tables
│   ├── text_utils.py         # Step 1 & 2: cleaning + frequency counting
│   ├── serializers.py        # Model <-> JSON conversion
│   ├── views.py               # Step 3 & 4: API endpoints + SQL queries
│   ├── urls.py
│   └── admin.py
└── frontend/                 # Vanilla HTML/CSS/JS client
    ├── index.html
    ├── style.css
    └── script.js
```

---

## 2. How the Pipeline Works (Step by Step)

### Step 1 — Text Cleaning & Transformation (`analyzer/text_utils.py`)
`clean_text()` lowercases the input, strips out everything that isn't a
letter (numbers, punctuation, symbols), and collapses whitespace. This
guarantees "Python", "python," and "PYTHON" all count as the same word.

### Step 2 — Word Frequency Extraction (`analyzer/text_utils.py`)
`tokenize()` splits the cleaned text into words and removes common
**stopwords** (e.g. "the", "is", "and") so the report highlights
meaningful words. `compute_word_frequencies()` then uses Python's
`collections.Counter` to count occurrences and produces a ranked list
(most frequent first, alphabetical tie-break).

### Step 3 — Upload & Processing Endpoint (`analyzer/views.py`)
`POST /api/documents/upload/` accepts a `.txt` file **or** pasted text.
It creates a `Document` row, runs the Step 1/2 pipeline, then
`bulk_create()`s one `WordFrequency` row per unique word — a single
efficient INSERT instead of one query per word.

### Step 4 — Ranked Reports & SQL Analytics (`analyzer/views.py`)
- `GET /api/documents/<id>/report/` — per-document ranked report,
  ordered using the database's own `ORDER BY rank`.
- `GET /api/analytics/top-words/` — most frequent words **across every
  document**, using Django ORM aggregation (`GROUP BY` + `SUM` + `COUNT
  DISTINCT`) compiled into one SQL query.
- `GET /api/analytics/summary/` — dataset-wide stats, written as **raw
  SQL** via `connection.cursor()` to demonstrate direct SQL alongside
  the ORM.

Storing word counts as rows in a `WordFrequency` table (instead of
recomputing frequencies in Python on every request) is what makes all of
this fast — the database itself does the sorting/aggregating.

---

## 3. Setup Instructions

### a) Install PostgreSQL and create a database
```bash
# inside the psql shell
CREATE DATABASE text_analytics_db;
```

### b) Create a virtual environment and install dependencies
```bash
cd text_analytics_project
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### c) Configure the database connection
The project reads these environment variables (defaults shown):
```bash
export DB_NAME=text_analytics_db
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_HOST=localhost
export DB_PORT=5432
```
(On Windows, use `set VAR=value` instead of `export`.)

> Tip: don't have Postgres installed yet and just want to try the
> project quickly? Temporarily swap the `ENGINE` in
> `text_analytics/settings.py` to `django.db.backends.sqlite3` (a
> commented-out block is already there for this).

### d) Run migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### e) (Optional) Create an admin user
```bash
python manage.py createsuperuser
```

### f) Start the backend server
```bash
python manage.py runserver
```
The API is now live at `http://127.0.0.1:8000/api/`.

### g) Open the frontend
Just open `frontend/index.html` directly in your browser (or serve it
with any static server, e.g. `python -m http.server 5500` from inside
the `frontend/` folder). The frontend talks to the API at
`http://127.0.0.1:8000/api` — change `API_BASE_URL` at the top of
`frontend/script.js` if your backend runs elsewhere.

---

## 4. API Reference

| Method | Endpoint                              | Purpose                                   |
|--------|----------------------------------------|--------------------------------------------|
| POST   | `/api/documents/upload/`               | Upload a file or paste text, run analysis |
| GET    | `/api/documents/`                      | List all documents                        |
| GET    | `/api/documents/<id>/`                 | Document detail + top 20 words            |
| GET    | `/api/documents/<id>/report/?top=N`    | Full ranked word-frequency report         |
| GET    | `/api/analytics/top-words/?top=N`      | Most frequent words across all documents  |
| GET    | `/api/analytics/summary/`              | Dataset-wide stats (raw SQL)              |

### Example: uploading text with curl
```bash
curl -X POST http://127.0.0.1:8000/api/documents/upload/ \
  -F "title=My Sample" \
  -F "text=Python is great. Python is powerful."
```

---

## 5. Resume Bullet Mapping

This project directly demonstrates each line of the original brief:

- *"Processed large text datasets and extracted word frequency
  statistics using Python"* → `text_utils.compute_word_frequencies()`
- *"Performed text data cleaning and transformation before analysis"*
  → `text_utils.clean_text()` / `tokenize()`
- *"Generated ranked reports identifying the most frequent words and
  patterns across datasets"* → `/report/` and `/analytics/top-words/`
  endpoints, plus the frontend report table
- *"Designed efficient SQL queries for analytical reporting and data
  retrieval"* → ORM aggregation (`GROUP BY`/`SUM`/`COUNT DISTINCT`) and
  raw SQL in `analytics_summary()`

---

## 6. Possible Extensions (good for interview talking points)

- Move processing into a Celery background task for very large files
- Add JWT authentication so each user only sees their own documents
- Add pagination to `/api/documents/` and `/report/` for large datasets
- Add a word-cloud or bar chart visualization on the frontend
- Support CSV/PDF dataset uploads in addition to plain `.txt`
