import sqlite3
import time

import pytest
import sqlcipher3.dbapi2 as sqlcipher
from sqlalchemy import text

from planner import vault as vault_module
from planner.db import get_db
from planner.migrate import current_revision, head_revision
from planner.vault import TooManyAttempts, Vault, VaultError, VaultExists, WrongPassword

from .conftest import PASSWORD


def test_file_is_encrypted(vault):
    vault.create(PASSWORD)
    with vault.engine.begin() as connection:
        connection.execute(text("CREATE TABLE note (body TEXT)"))
        connection.execute(text("INSERT INTO note VALUES ('very secret goal')"))
    raw = vault.path.read_bytes()
    assert not raw.startswith(b"SQLite format 3")
    assert b"very secret goal" not in raw
    with pytest.raises(sqlite3.DatabaseError):
        sqlite3.connect(vault.path).execute("SELECT * FROM note")


def test_plain_password_opens_it_in_other_sqlcipher_tools(vault):
    vault.create(PASSWORD)
    connection = sqlcipher.connect(str(vault.path))
    connection.execute(f"PRAGMA key = '{PASSWORD}'")
    rows = connection.execute("SELECT version_num FROM alembic_version").fetchall()
    assert rows == [(head_revision(),)]


def test_data_survives_lock_and_unlock(vault):
    vault.create(PASSWORD)
    with vault.engine.begin() as connection:
        connection.execute(text("CREATE TABLE note (body TEXT)"))
        connection.execute(text("INSERT INTO note VALUES ('run 10k')"))
    vault.lock()
    with pytest.raises(VaultError):
        _ = vault.engine
    vault.unlock(PASSWORD)
    with vault.engine.connect() as connection:
        assert connection.scalar(text("SELECT body FROM note")) == "run 10k"


def test_wrong_password(vault):
    vault.create(PASSWORD)
    with pytest.raises(WrongPassword):  # while open
        vault.unlock("nope")
    vault.lock()
    with pytest.raises(WrongPassword):  # while locked
        vault.unlock("nope")
    assert not vault.accepts(None)


def test_repeated_failures_are_slowed_down(vault):
    vault.create(PASSWORD)
    vault.lock()
    for _ in range(vault_module.FREE_ATTEMPTS):
        with pytest.raises(WrongPassword):
            vault.unlock("nope")
    with pytest.raises(TooManyAttempts):
        vault.unlock(PASSWORD)


def test_create_never_overwrites(vault):
    vault.create(PASSWORD)
    with pytest.raises(VaultExists):
        vault.create("another password")


def test_failed_setup_leaves_no_database(vault, monkeypatch):
    def fail(_engine):
        raise RuntimeError

    monkeypatch.setattr(vault_module, "upgrade", fail)
    with pytest.raises(RuntimeError):
        vault.create(PASSWORD)
    assert not vault.exists


def test_locks_itself_when_idle(tmp_path):
    vault = Vault(tmp_path / "planner.db", idle_seconds=0.3)
    vault.create(PASSWORD)
    time.sleep(0.2)
    vault.touch()
    time.sleep(0.2)
    assert vault.engine  # activity extended it
    time.sleep(0.4)
    with pytest.raises(VaultError):
        _ = vault.engine


def test_upgrade_keeps_a_backup(vault):
    vault.create(PASSWORD)
    with vault.engine.begin() as connection:
        connection.execute(text("DROP TABLE event"))
        connection.execute(text("DROP TABLE task"))
        connection.execute(text("UPDATE alembic_version SET version_num = '0001'"))
    vault.lock()
    vault.unlock(PASSWORD)
    assert current_revision(vault.engine) == head_revision()
    assert list(vault.path.parent.glob("planner.db.before-upgrade-*"))


def test_request_session(app, vault):
    vault.create(PASSWORD)
    with app.app_context():
        assert get_db().scalar(text("PRAGMA foreign_keys")) == 1
