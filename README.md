# RevLine

Motorcycle track lap-time journal, circuit leaderboards, and track conditions platform built with Django.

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

4. **Seed demo data (12 circuits, 12 riders, lap times, and comments):**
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
   Open `http://127.0.0.1:8000/` for the app or `http://127.0.0.1:8000/admin/` for the admin panel.

## Running Tests

```bash
uv run python manage.py test
```
