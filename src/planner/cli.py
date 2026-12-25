import click
from flask import Flask

from .db import get_vault
from .migrate import new_revision
from .vault import WrongPassword


def init_app(app: Flask) -> None:
    @app.cli.command("migration")
    @click.argument("message")
    @click.password_option(confirmation_prompt=False)
    def migration(message: str, password: str):
        """Generate a migration from changes in models.py."""
        vault = get_vault()
        if not vault.exists:
            raise click.ClickException("Run the app and set a password first.")
        try:
            vault.unlock(password)
        except WrongPassword:
            raise click.ClickException("Wrong password.") from None
        new_revision(vault.engine, message)
        vault.lock()
