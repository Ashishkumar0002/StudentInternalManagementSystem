# Student Internal Management System

Flask/SQLite application for teacher-managed enrollment, marks and results with student dashboards. Use Python 3.12 for the tested dependency set.

## Local setup

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.lock.txt
```

Set a unique local SECRET_KEY environment variable and use a disposable database (`DATABASE_URL=sqlite:///demo.db`); never point test commands at a real student database. The app creates missing tables on startup, but does not migrate existing schemas. For a fresh local demo only, see the repository initialization script and review its demo credentials before using it. Run `flask --app app:create_app run` on localhost.

```sh
python -m unittest discover -s tests -v
```

Tests use generated identities and temporary SQLite databases. Login/register attempt limits are process-local, keyed by the directly connected IP, not forwarded headers; for multiple workers or internet hosting, use a shared limiter and a trusted proxy configuration. Do not run Flask development server publicly. Do not expose legacy static uploads through a reverse proxy. Back up and review migrations separately before operating on existing data.
