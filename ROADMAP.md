# Roadmap

Ideas agreed for later. Nothing here is built yet.

## Download an encrypted backup

A menu item that downloads a copy of the database, still encrypted and opened
with the same password.

- Hold off writers with `BEGIN IMMEDIATE` while reading the file, so the copy is
  consistent. This relies on SQLite's default rollback journal; in WAL mode the
  database file alone would be incomplete.
- Only available while unlocked. Name the file `planner-YYYY-MM-DD.db`.
- Test that the copy opens with the password.
- Document restoring: stop the app, replace `/data/planner.db` in the volume with
  the backup, start it again. A backup opens with the password it had when made.

## Phone view

A layout designed for small screens.
