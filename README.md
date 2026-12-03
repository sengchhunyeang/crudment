# crudment

A small Django app for managing students (list, search, pagination, detail, add).

## Run locally

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/students/

The database URL is read from `.env.local` (`DATABASE_URL`, a Neon Postgres database).
Without it, the app falls back to a local `db.sqlite3`.

## Deploy (Vercel)

Pushing to `main` on GitHub deploys automatically once the repo is imported in Vercel.
Set these environment variables in Vercel -> Project -> Settings -> Environment Variables:

| Name | Value |
|---|---|
| `DATABASE_URL` | your Neon Postgres connection string |
| `DJANGO_SECRET_KEY` | a long random string |
