# Planner

A private planner for personal plans and goals. It runs on your own computer and
keeps everything in a database encrypted with your password.

**There is no password reset. If you forget it, your data is lost.**

## What it does

- **Skills:** what you want to get better at. Those without an ongoing task are dimmed.
  Drag them to change the order.
- **Ongoing:** things without a deadline, like sport or learning a language. Each can
  be linked to a skill. Drag them to change the order.
- **Events:** one-time events on a day, or on any day of a month. Past ones move to
  "Outdated events".

Point at an item and press × to remove it. Removed items are gone for good.

To make everything larger or smaller, use the zoom in your browser.

## Run it

With Docker installed:

```sh
docker compose up -d --build
```

Open <http://localhost:8000> and choose a password. Set `PLANNER_PORT` to use
another port, and `PLANNER_IDLE_MINUTES` to change when it locks itself (15).

Your data is in a Docker volume and survives restarts and updates.
**`docker compose down -v` deletes it.**

## Develop

Needs [uv](https://docs.astral.sh/uv/).

```sh
uv run flask --app planner run --debug -p 8000
uv run pytest
uv run ruff check . && uv run ruff format .
```

Development data goes to `./data`. The app locks whenever the server reloads.

| Path in `src/planner` | What it holds |
|---|---|
| `__init__.py` | App setup and the home page |
| `vault.py` | Encryption, unlocking, idle lock |
| `auth.py` | Password pages, and locking |
| `skills.py`, `tasks.py`, `events.py` | Routes for the sections of the home page |
| `forms.py` | All forms and their checks |
| `models.py`, `db.py` | Tables, and the database session for a request |
| `migrate.py`, `migrations/` | Changes to the tables over time |
| `templates/`, `components/` | Pages, and JinjaX components such as `<Button>` |
| `static/app.css` | All styles, with the colours listed at the top, then the text size (`html`). No build step |

The page never reloads: HTMX asks for a section, and its route returns that whole
section in its new state, with or without an open form.

GitHub runs the same Ruff checks and tests on every push to `main` and on pull
requests.

After changing `models.py`, generate a migration and review it:

```sh
uv run flask --app planner migration "add goals"
```

Migrations run at the next unlock. No copy of the database is made first.
