# 🍽️ Table for Four – Blind Lunch

**Mahlzeit!** is a FastAPI prototype created for the THWS Fit4Germany challenge *Table for Four*. It helps international and German students form small, balanced lunch groups.

## Features

- Short profile and lunch-time sign-up
- Passwordless email login
- Groups of four matched by campus, time, language, interests, and age preferences
- Table check-in codes and printable table cards
- Anonymous safety reports and post-lunch feedback
- Admin overview for matching rounds and participation

## Tech Stack

- Python and FastAPI
- Jinja2 templates and CSS
- SQLite
- Passwordless email sign-in

## Run Locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://localhost:8000>.

Demo mode does not require an SMTP server. The sign-in link is shown on the check-email page and printed in the terminal.

To add demo students and open the admin dashboard:

```powershell
python -m app.seed
```

Open <http://localhost:8000/admin> and select **Run matching**.

## Project Structure

```text
app/
├── main.py        Application routes
├── auth.py        Passwordless login
├── db.py          SQLite database
├── profiles.py    Profile validation and account data
├── matching.py    Lunch-table matching
├── rounds.py      Matching rounds and attendance
├── safety.py      Reports and safety controls
├── seed.py        Demo data
└── templates/     Jinja2 pages
```

## Configuration

- `MAHLZEIT_ALLOWED_DOMAINS`: allowed email domains; the default is `thws.de`
- `MAHLZEIT_DEMO`: set to `0` to disable demo behavior
- `MAHLZEIT_SECRET`: set a random secret for production sessions
- `MAHLZEIT_ADMINS`: comma-separated admin email addresses
- `MAHLZEIT_HTTPS`: set to `1` when running behind HTTPS
- `SMTP_*`: configure when demo mode is disabled

Only collect and store the information needed for matching. Review the privacy page and production settings before handling real student data.
