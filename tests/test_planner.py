import shutil
from datetime import date

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import text

from planner import events, migrate
from planner.models import Base

from .conftest import submit


@pytest.fixture(autouse=True)
def fixed_today(request, monkeypatch):
    if "real_today" not in request.keywords:
        monkeypatch.setattr(events, "today", lambda: date(2026, 12, 25))


def rows(vault, table):
    with vault.engine.connect() as connection:
        return connection.execute(text(f"SELECT * FROM {table}")).all()


def part(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.text


def submit_part(client, page, url=None, **data):
    response = submit(client, page, url, **data)
    assert response.status_code == 200
    return response.text


def test_migrations_match_models(unlocked, vault):
    with vault.engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_forms_are_hidden_until_asked_for(unlocked):
    submit_part(unlocked, "/tasks/new", title="Sport")
    assert "<form hx-post" not in unlocked.get("/").text
    assert 'hx-post="/tasks/new"' in part(unlocked, "/tasks/new")
    assert 'hx-post="/tasks/1"' in part(unlocked, "/tasks/1")
    assert "<form" not in part(unlocked, "/tasks/")


def test_task_add_edit_delete(unlocked, vault):
    page = submit_part(unlocked, "/tasks/new", title="  Sport <b> ")
    assert "Sport &lt;b&gt;" in page and "<form" not in page
    assert "Sport &lt;b&gt;" in unlocked.get("/").text
    submit_part(unlocked, "/tasks/1", title="Study Spanish")
    assert rows(vault, "task") == [(1, "Study Spanish", 1, None)]
    submit_part(unlocked, "/tasks/1", "/tasks/1/delete")
    assert rows(vault, "task") == []


def test_skill_add_edit_delete(unlocked, vault):
    page = submit_part(unlocked, "/skills/new", title="Listening")
    assert "Listening" in page and "<form" not in page
    submit_part(unlocked, "/skills/1", title="Speaking")
    assert rows(vault, "skill") == [(1, "Speaking", 1)]
    submit_part(unlocked, "/skills/1", "/skills/1/delete")
    assert rows(vault, "skill") == []


def test_link_a_task_to_a_skill(unlocked, vault):
    dim = "text-neutral-500 hover:text-neutral-900"
    submit_part(unlocked, "/skills/new", title="Listening")
    assert dim in part(unlocked, "/skills/")

    page = submit_part(unlocked, "/tasks/new", title="Study Spanish", skill_id=9)
    assert "Not a valid choice" in page
    submit_part(unlocked, "/tasks/new", title="Study Spanish", skill_id=1)
    assert rows(vault, "task") == [(1, "Study Spanish", 1, 1)]
    assert dim not in part(unlocked, "/skills/")
    assert '<option selected value="1">Listening' in part(unlocked, "/tasks/1")

    submit_part(unlocked, "/tasks/1", title="Study Spanish", skill_id="")
    assert rows(vault, "task") == [(1, "Study Spanish", 1, None)]
    assert dim in part(unlocked, "/skills/")


def test_removing_a_linked_skill_or_task_keeps_the_other(unlocked, vault):
    submit_part(unlocked, "/skills/new", title="Listening")
    submit_part(unlocked, "/skills/new", title="Listening")
    submit_part(unlocked, "/tasks/new", title="Podcasts", skill_id=1)
    submit_part(unlocked, "/tasks/new", title="Films", skill_id=2)
    submit_part(unlocked, "/skills/new", "/skills/1/delete")
    submit_part(unlocked, "/skills/new", "/tasks/2/delete")
    assert rows(vault, "task") == [(1, "Podcasts", 1, None)]
    assert rows(vault, "skill") == [(2, "Listening", 2)]


@pytest.mark.parametrize("kind", ["tasks", "skills"])
def test_reorder(unlocked, kind):
    for title in ("Aaa", "Bbb", "Ccc"):
        submit_part(unlocked, f"/{kind}/new", title=title)

    def order(page):
        return sorted(("Aaa", "Bbb", "Ccc"), key=page.index)

    # 9 no longer exists, and 2 was added in another tab.
    page = submit_part(unlocked, f"/{kind}/new", f"/{kind}/order", id=[3, 9, 1])
    assert order(page) == ["Ccc", "Aaa", "Bbb"]
    submit_part(unlocked, f"/{kind}/new", title="Ddd")
    page = part(unlocked, f"/{kind}/")
    assert order(page) == ["Ccc", "Aaa", "Bbb"]
    assert page.index("Ddd") > page.index("Bbb")


def test_task_shows_its_skill(unlocked):
    submit_part(unlocked, "/skills/new", title="Listening")
    page = submit_part(unlocked, "/tasks/new", title="Study Spanish")
    assert "Listening" not in page
    page = submit_part(unlocked, "/tasks/1", title="Study Spanish", skill_id=1)
    assert "Listening" in page
    response = submit(unlocked, "/skills/1", title="Speaking")
    assert response.headers["HX-Trigger"] == "skills-changed"
    assert "Speaking" in part(unlocked, "/tasks/")


def test_task_changes_refresh_the_skills(unlocked):
    response = submit(unlocked, "/tasks/new", title="Sport")
    assert response.headers["HX-Trigger"] == "tasks-changed"
    assert 'hx-trigger="tasks-changed from:body"' in unlocked.get("/").text


def test_event_add_edit_delete(unlocked, vault):
    data = {"title": "Concert", "year": 2027, "month": 3, "day": 14}
    page = submit_part(unlocked, "/events/new", **data)
    assert "March 2027" in page and "Concert" in page and "<form" not in page

    submit_part(unlocked, "/events/1", **{**data, "day": ""})
    assert rows(vault, "event") == [(1, "Concert", 2027, 3, None)]
    assert '<option selected value="">' in part(unlocked, "/events/1")

    page = submit_part(unlocked, "/events/1", "/events/1/delete")
    assert rows(vault, "event") == []
    assert "March 2027" not in page


def test_event_order(unlocked):
    for title, year, month, day in [
        ("fourth", 2027, 3, ""),
        ("third", 2027, 3, 14),
        ("second", 2027, 3, 2),
        ("fifth", 2028, 1, 1),
        ("first", 2026, 12, 31),
    ]:
        submit_part(
            unlocked, "/events/new", title=title, year=year, month=month, day=day
        )
    page = unlocked.get("/").text
    order = ["first", "second", "third", "fourth", "fifth"]
    assert sorted(order, key=page.index) == order
    assert page.count("March 2027") == 1
    assert "January 2027" not in page  # months without events are left out


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"title": "   "}, "Enter a title."),
        ({"title": "x" * 201}, "at most 200"),
        ({"month": 2, "day": 29}, "February 2027 has 28 days."),
        ({"year": ""}, "Enter a year."),
        ({"year": 99999}, "Use 1900 to 2200."),
        ({"month": 13}, "Not a valid choice"),
        ({"day": "abc"}, "Invalid Choice"),
    ],
)
def test_event_validation(unlocked, vault, change, message):
    data = {"title": "Trip", "year": 2027, "month": 3, "day": 14, **change}
    page = submit_part(unlocked, "/events/new", **data)
    assert message.lower() in page.lower()
    assert "<form" in page  # stays open
    assert rows(vault, "event") == []


def test_new_event_starts_in_the_current_month(unlocked, monkeypatch):
    monkeypatch.setattr(events, "today", lambda: date(2027, 3, 14))
    page = part(unlocked, "/events/new")
    assert '<option selected value="3">March' in page
    assert 'value="2027"' in page


@pytest.mark.parametrize("url", ["/tasks/9", "/events/9", "/skills/9"])
def test_item_deleted_in_another_tab(unlocked, url):
    submit_part(unlocked, "/tasks/new", title="Sport")
    assert "<form" not in part(unlocked, url)
    page = submit_part(unlocked, url.replace("9", "new"), f"{url}/delete")
    assert "<form" not in page


def test_outdated_events(unlocked, monkeypatch):
    def add(title, day):
        submit_part(unlocked, "/events/new", title=title, year=2027, month=2, day=day)

    def outdated():
        _, found, after = unlocked.get("/").text.partition("Outdated events")
        return [title for title in ("Dentist", "Trip") if title in after]

    add("Dentist", 14)
    add("Trip", "")
    for now, expected in [
        (date(2027, 2, 14), []),
        (date(2027, 2, 15), ["Dentist"]),
        (date(2027, 2, 28), ["Dentist"]),
        (date(2027, 3, 1), ["Dentist", "Trip"]),
    ]:
        monkeypatch.setattr(events, "today", lambda now=now: now)
        assert outdated() == expected

    page = unlocked.get("/").text
    assert "February 2027" not in page and "Any day" not in page  # no dates
    submit_part(unlocked, "/events/1", "/events/1/delete")
    submit_part(unlocked, "/events/2", "/events/2/delete")
    assert "Outdated events" not in unlocked.get("/").text


def test_every_item_has_a_remove_button(unlocked):
    submit_part(unlocked, "/tasks/new", title="Sport")
    submit_part(unlocked, "/events/new", title="Trip", year=2027, month=2, day=1)
    page = unlocked.get("/").text
    assert 'hx-post="/tasks/1/delete"' in page
    assert 'hx-post="/events/1/delete"' in page


@pytest.mark.parametrize("kind", ["tasks", "events"])
def test_titles_are_escaped(unlocked, kind):
    title = """<script>alert("x")</script>' onclick='y"""
    data = {"title": title, "year": 2027, "month": 2, "day": 1}
    submit_part(unlocked, f"/{kind}/new", **data)
    for url in ("/", f"/{kind}/1"):
        page = unlocked.get(url).text
        assert "&lt;script&gt;alert(" in page
        assert ">" + title not in page
        assert '"x"' not in page


def test_migration_command(app, monkeypatch, tmp_path):
    shutil.copytree(migrate.MIGRATIONS, tmp_path / "migrations")
    monkeypatch.setattr(migrate, "MIGRATIONS", tmp_path / "migrations")
    result = app.test_cli_runner().invoke(args=["migration", "nothing new"])
    assert result.exit_code == 0, result.output
    assert list(tmp_path.glob("migrations/versions/*_nothing_new.py"))


@pytest.mark.real_today
def test_today_uses_the_browser_time_zone(app):
    def on(zone):
        with app.test_request_context(headers={"Cookie": f"timezone={zone}"}):
            return events.today()

    # These two zones are 25 hours apart, so their dates always differ.
    assert on("Pacific/Kiritimati") > on("Pacific/Pago_Pago")
    for bad in ("", "Not/AZone", "../../etc/passwd"):
        assert on(bad) == date.today()


def test_tasks_are_private_when_locked(client):
    for url in ("/tasks/new", "/tasks/1", "/events/new", "/events/1"):
        assert client.get(url).location == "/setup"
