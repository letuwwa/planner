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

## Current month board

A board for the current month that includes tasks.

- To decide: a calendar grid by day, or columns that tasks are dragged between.
- To decide: which tasks appear and where, as tasks have no dates today, and
  whether events appear too.

## Recurring tasks

Tasks that come back on a schedule.

- To decide: which schedules (daily, weekly, monthly), and what happens when one
  is done, without adding progress tracking.
- Decide this before the month board: recurring tasks would have days to show
  on it.

## Delayed messages to yourself

Write a message now and have it appear in the planner on a later date.

- It can only appear once the planner is unlocked and open; there are no
  notifications outside it.
- To decide: whether a waiting message is completely hidden until its date, or
  listed with its date but not its text.
- To decide: whether a message stays after being read until it is removed.

## Books and movies

A list of books to read and movies to watch.

- To decide: one list or two, and whether an entry is only a title or also has a
  note, such as the author or who recommended it.
- To decide: where it goes on the page, which already has three sections.
- To decide: whether finished entries are simply removed, like tasks.

## Notes for events

Write a note that belongs to an event. The event links to its note, and the notes
are shown at the bottom of the page.

- To decide: one note per event, or several.
- To decide: whether the bottom shows every note, or only the one that was opened.
- To decide: whether removing an event removes its note too, and whether notes of
  outdated events still show.
- To decide: plain text only, or also simple formatting such as lists and links.
