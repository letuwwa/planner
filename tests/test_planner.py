from datetime import date

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import text

from planner import dates, pages
from planner.models import Base

from .conftest import submit


def rows(vault, table):
    with vault.engine.connect() as connection:
        return connection.execute(text(f"SELECT * FROM {table}")).all()


def test_migrations_match_models(unlocked, vault):
    with vault.engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_task_add_edit_delete(unlocked, vault):
    assert submit(unlocked, "/tasks/new", title="  Sport <b> ").location == "/"
    assert "Sport &lt;b&gt;" in unlocked.get("/").text
    submit(unlocked, "/tasks/1", title="Study Spanish")
    assert rows(vault, "task") == [(1, "Study Spanish")]
    submit(unlocked, "/tasks/1", "/tasks/1/delete")
    assert rows(vault, "task") == []
    assert unlocked.get("/tasks/1").status_code == 404


def test_event_add_edit_delete(unlocked, vault):
    data = {"title": "Concert", "year": 2027, "month": 3, "day": 14}
    added = submit(unlocked, "/events/new", **data)
    assert added.location == "/?month=2027-03"
    assert "Concert" in unlocked.get("/?month=2027-03").text
    assert "Concert" not in unlocked.get("/?month=2027-04").text

    submit(unlocked, "/events/1", **{**data, "day": ""})
    assert rows(vault, "event") == [(1, "Concert", 2027, 3, None)]
    assert "Any day this month" in unlocked.get("/?month=2027-03").text
    assert '<option selected value="">' in unlocked.get("/events/1").text

    deleted = submit(unlocked, "/events/1", "/events/1/delete")
    assert deleted.location == "/?month=2027-03"
    assert rows(vault, "event") == []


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
    page = submit(unlocked, "/events/new", **data)
    assert page.status_code == 200
    assert message.lower() in page.text.lower()
    assert rows(vault, "event") == []


def test_day_link_prefills_the_form(unlocked):
    page = unlocked.get("/events/new?month=2027-03&day=14").text
    assert '<option selected value="14">' in page
    assert '<option selected value="3">March' in page
    assert 'value="2027"' in page


@pytest.mark.parametrize("month", ["1900-01", "2200-12", "2024-02"])
def test_calendar_edges(unlocked, month):
    assert unlocked.get(f"/?month={month}").status_code == 200


@pytest.mark.parametrize("month", ["", "nope", "2027-13", "0001-01"])
def test_bad_month_is_not_found(unlocked, month):
    assert unlocked.get(f"/?month={month}").status_code == 404


def test_today_is_marked(unlocked, monkeypatch):
    monkeypatch.setattr(pages, "today", lambda: date(2027, 3, 14))
    page = unlocked.get("/").text
    assert "March 2027" in page
    assert page.count('aria-current="date"') == 1


def test_today_uses_the_browser_time_zone(app):
    def on(zone):
        with app.test_request_context(headers={"Cookie": f"timezone={zone}"}):
            return dates.today()

    # These two zones are 25 hours apart, so their dates always differ.
    assert on("Pacific/Kiritimati") > on("Pacific/Pago_Pago")
    for bad in ("", "Not/AZone", "../../etc/passwd"):
        assert on(bad) == date.today()


def test_tasks_are_private_when_locked(client):
    for url in ("/tasks/new", "/tasks/1", "/events/new", "/events/1"):
        assert client.get(url).location == "/setup"
