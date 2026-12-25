# Planner

A private planner for personal plans and goals. It runs on your own computer and
keeps everything in a database encrypted with your password.

**There is no password reset. If you forget it, your data is lost.**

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
scripts/tailwind.sh --watch                      # rebuilds the CSS, keep running
uv run flask --app planner run --debug -p 8000   # in a second terminal
uv run pytest
uv run ruff check . && uv run ruff format .
```

Development data goes to `./data`. The app locks whenever the server reloads.

| Path in `src/planner` | What it holds |
|---|---|
| `vault.py` | Encryption, unlocking, idle lock |
| `models.py`, `migrations/` | Tables and their history |
| `auth.py`, `pages.py` | Password pages, and the home page with the calendar |
| `tasks/`, `events/` | Ongoing tasks, and events on a day or in a month |
| `templates/`, `components/` | Pages, and JinjaX components such as `<Button>` |

After changing `models.py`, generate a migration and review it:

```sh
uv run flask --app planner migration "add goals"
```

Migrations run at the next unlock, after an automatic copy of the database.
