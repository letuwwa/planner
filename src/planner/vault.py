"""The encrypted database file, and whether it is currently unlocked.

The password never reaches the disk and is not kept in memory. It is turned into
the SQLCipher key once, using SQLCipher's own default derivation, so the file can
also be opened by any SQLCipher 4 tool with the plain password.
"""

import hashlib
import hmac
import os
import secrets
import threading
import time
import unicodedata
from pathlib import Path

import sqlcipher3.dbapi2 as sqlcipher
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DatabaseError
from sqlalchemy.pool import QueuePool

from .migrate import upgrade

SALT_BYTES = 16
KDF_ITERATIONS = 256_000  # SQLCipher 4 default
FREE_ATTEMPTS = 5
MAX_DELAY_SECONDS = 60
IDLE_CHECK_SECONDS = 30


class VaultError(Exception):
    pass


class WrongPassword(VaultError):
    pass


class VaultExists(VaultError):
    pass


class TooManyAttempts(VaultError):
    def __init__(self, retry_after: int):
        super().__init__(f"Try again in {retry_after} seconds")
        self.retry_after = retry_after


def _derive_key(password: str, salt: bytes) -> bytes:
    normalized = unicodedata.normalize("NFC", password).encode()
    return hashlib.pbkdf2_hmac("sha512", normalized, salt, KDF_ITERATIONS, dklen=32)


class Vault:
    def __init__(self, path: Path, idle_seconds: float):
        self.path = path
        self.idle_seconds = idle_seconds
        self._mutex = threading.RLock()
        self._engine: Engine | None = None
        self._key: bytes | None = None
        self._token: str | None = None
        self._last_used = (0.0, 0.0)
        self._timer: threading.Timer | None = None
        self._failures = 0
        self._blocked_until = 0.0

    @property
    def exists(self) -> bool:
        return self.path.exists()

    @property
    def engine(self) -> Engine:
        engine = self._engine
        if engine is None:
            raise VaultError("The database is locked")
        return engine

    def create(self, password: str) -> str:
        """Create a new database, leave it unlocked and return a session token."""
        with self._mutex:
            if self.exists:
                raise VaultExists
            self.path.parent.mkdir(parents=True, exist_ok=True)
            salt = os.urandom(SALT_BYTES)
            key = _derive_key(password, salt)
            # Build under another name, so a failed setup leaves no broken database.
            draft = self.path.with_name(self.path.name + ".new")
            draft.unlink(missing_ok=True)
            engine = self._connect(draft, key, salt)
            try:
                upgrade(engine)
            finally:
                engine.dispose()
            draft.chmod(0o600)
            draft.rename(self.path)
            return self._open(self._connect(self.path, key, salt), key)

    def unlock(self, password: str) -> str:
        """Check the password, open the database and return a session token."""
        with self._mutex:
            wait = self._blocked_until - time.monotonic()
            if wait > 0:
                raise TooManyAttempts(int(wait) + 1)

            with self.path.open("rb") as file:
                salt = file.read(SALT_BYTES)
            key = _derive_key(password, salt)

            if self._key is not None and self._token is not None:
                # Already open, for example in another browser.
                if not hmac.compare_digest(key, self._key):
                    self._record_failure()
                    raise WrongPassword
                self._failures = 0
                self.touch()
                return self._token

            engine = self._connect(self.path, key, salt)
            try:
                with engine.connect() as connection:
                    connection.exec_driver_sql("SELECT count(*) FROM sqlite_master")
            except DatabaseError as error:
                engine.dispose()
                if "not a database" not in str(error):
                    raise
                self._record_failure()
                raise WrongPassword from None

            try:
                upgrade(engine)
            except Exception:
                engine.dispose()
                raise
            self._failures = 0
            return self._open(engine, key)

    def lock(self) -> None:
        with self._mutex:
            if self._timer is not None:
                self._timer.cancel()
            if self._engine is not None:
                self._engine.dispose()
            self._engine = self._key = self._token = self._timer = None

    def accepts(self, token: str | None) -> bool:
        with self._mutex:
            if self._token is None or token is None:
                return False
            if self._idle_left() <= 0:
                self.lock()
                return False
            return hmac.compare_digest(token, self._token)

    def touch(self) -> None:
        self._last_used = (time.monotonic(), time.time())

    def _connect(self, path: Path, key: bytes, salt: bytes) -> Engine:
        def creator():
            connection = sqlcipher.connect(str(path), check_same_thread=False)
            connection.execute(f"PRAGMA key = \"x'{key.hex()}{salt.hex()}'\"")
            connection.execute("PRAGMA foreign_keys = ON")
            # Overwrite deleted rows instead of leaving them in free pages.
            connection.execute("PRAGMA secure_delete = ON")
            # Keep temporary tables out of unencrypted files.
            connection.execute("PRAGMA temp_store = MEMORY")
            return connection

        return create_engine(
            "sqlite://", module=sqlcipher, creator=creator, poolclass=QueuePool
        )

    def _open(self, engine: Engine, key: bytes) -> str:
        self._engine = engine
        self._key = key
        self._token = secrets.token_urlsafe(32)
        self.touch()
        self._start_timer(self.idle_seconds)
        return self._token

    def _record_failure(self) -> None:
        self._failures += 1
        extra = self._failures - FREE_ATTEMPTS
        if extra >= 0:
            delay = min(2 ** min(extra, 10), MAX_DELAY_SECONDS)
            self._blocked_until = time.monotonic() + delay

    def _idle_left(self) -> float:
        # The monotonic clock stops while the computer sleeps, and the wall clock can
        # be set back, so trust whichever says that more time has passed.
        monotonic, wall = self._last_used
        idle = max(time.monotonic() - monotonic, time.time() - wall)
        return self.idle_seconds - idle

    def _start_timer(self, delay: float) -> None:
        # Timers also stop during sleep. Short ones lock soon after waking up.
        delay = min(delay, IDLE_CHECK_SECONDS)
        self._timer = threading.Timer(delay, self._on_timer)
        self._timer.daemon = True
        self._timer.start()

    def _on_timer(self) -> None:
        """Lock when idle, even if no browser is open to ask for it."""
        with self._mutex:
            if threading.current_thread() is not self._timer:
                return  # Replaced by a later unlock.
            left = self._idle_left()
            if left <= 0:
                self.lock()
            else:
                self._start_timer(left)
