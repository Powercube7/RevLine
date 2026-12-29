# RevLine

**Repository:** https://github.com/Powercube7/RevLine

RevLine is a web application built with Django for motorcycle track-day riders. It works as a personal lap-time journal combined with per-circuit leaderboards, live track weather conditions, rider pace analytics, PDF/CSV exports, and a lightweight JSON API.

## Technologies Used

- **Backend:** Python 3, Django
- **Database:** SQLite (local development and testing)
- **Dependency & enviroment management:** `uv`
- **External API:** Open-Meteo REST API (for live circuit weather)
- **Frontend:** Django Templates, HTML5, custom CSS3 (no heavy JS frameworks)

## Main Features

- **Circuits & Leaderboards:** browse circuits, filter/search tracks, view class records (`Supersport 300`, `Supersport`, `Superbike`), leave track comments, and check live weather conditions.
- **Lap-Time Journal:** log, edit, delete, filter and sort personal laps by circuit, class, or dry/wet track conditions, with automatic PB (Personal Best) and delta calculation.
- **Rider Telemetry Profile (`/profile/`, `/riders/<username>/`):** KPI overview, dry vs. wet ratio, garage summary, and per-circuit pace analytics (average speed, lap consistency via standard deviation, progression across sessions, and the MotoGP/F1 107% qualifying benchmark vs. track record).
- **Exports & JSON API:** downloadable PDF pilot report (`/report/pdf`), filterable CSV export from *My Laps*, plus public JSON endpoints (`/api/circuits/<id>/leaderboard/` and `/api/riders/<username>/stats/`).
- **Contact & Track Requests (`/contact/`):** support info and a pre-filled email template for requesting missing circuits.

## Local Setup

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Create your `.env` file:**
   Copy `.env.example` to `.env` and set `DJANGO_SECRET_KEY` to a random string. You can generate one with:
   ```bash
   uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

3. **Apply database migrations:**
   ```bash
   uv run python manage.py migrate
   ```

4. **Seed demo data (22 circuits, 12 riders, lap times, and comments):**
   ```bash
   uv run python manage.py seed_demo
   ```
   Pass `--reset` to wipe and regenerate demo data cleanly:
   ```bash
   uv run python manage.py seed_demo --reset
   ```
   Demo riders (e.g. `cosmin`, `andrei`, `marco_rossi`) share the local password `revline123`.

5. **Create an admin superuser (local only):**
   ```bash
   uv run python manage.py createsuperuser
   ```
   Follow the prompts to choose a username, email, and password. (This is stored only in your local, gitignored `db.sqlite3`.)

6. **Run the development server:**
   ```bash
   uv run python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` for the app or `http://127.0.0.1:8000/admin/` for the admin panel. You can log in with `cosmin` / `revline123` (or `andrei` / `revline123`) to explore existing laps, profiles, and exports right away.

## Running Tests

```bash
uv run python manage.py test
```

## Team Contributions

- **Moraru Mihnea Cosmin:**
  - Initial Django project architecture, authentication flow (register, login, logout), and base `UI/CSS` theme.
  - Core models (`Circuit`, `Comment`, `LapTime`), circuit listing/detail views, leaderboards, and lap CRUD operations.
  - Demo data seeding command (`seed_demo`), automated test suite, and collaborative work on the pilot PDF report (`reports` app).

- **Andrei Marciuc:**
  - Rider profile pages (`/profile/` and `/riders/<username>/`) with KPI cards, garage breakdown, condition stats, and recent laps.
  - Pace analytics module (`laptimes/analytics.py`): average speed, lap consistency, session-to-session improvement, and 107% track record benchmarking.
  - Collaborative work on the pilot PDF report (`reports` app), filterable CSV export for personal laps, and public JSON API endpoints (`laptimes/api.py`).
  - Improved circuit weather descriptions and tooltips (`circuits/weather.py`) plus the Contact / circuit request page (`/contact/`).

## Challenges & How We Solved Them

- **Lap-time storage and math accuracy:** Storing lap times as formatted strings made sorting and delta calculations messy and error-prone. We stored everything internally as integer milliseconds (`time_ms`) and wrote helper functions to format/parse `M:SS.mmm` only at the UI and form boundaries.
- **Avoiding slow queries on profile analytics:** Computing class track records seperately for every circuit in a rider's profile would have triggered a lot of extra DB queries (N+1 problem). We grouped the lookup into a single `Min('time_ms')` aggregation query per `(circuit_id, category)` pair and reused that map in both the HTML view and the JSON API.
- **Working in parallel without breaking each other's code:** To avoid stepping on each other's changes and minimize merge conflicts, we divided tasks into seperate modules (`analytics.py`, `api.py`, `reports`) and worked on dedicated `feat/` branches, merging everything back into `main` through Pull Requests after a quick review.
- **External weather API reliability:** Calling Open-Meteo on every page load slowed down the circuits list and could break the page if the API timed out. We added caching and safe fallback handling so the app still renders normally even without external connectivity.
- **Keeping branches clean while working in parallel:** Splitting the analytics and API logic into seperate modules (`analytics.py`, `api.py`) kept merge conflicts minimal when integrating everything back into `main`.

