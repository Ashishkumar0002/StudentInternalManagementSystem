# Marks integrity migration

Marks and Results use the same table. New databases created by SQLAlchemy have a
non-null canonical subject ID and a unique student/course/subject/semester key.
Both teacher forms validate finite scores, positive totals, approved student and
enrollment before saving. Existing course enrollment includes subjects in that
course; explicit subject assignments, when present for the course and semester,
restrict which subject the student can receive marks for. Students cannot receive
marks for a future semester. Historical semesters can still be edited.

**Existing SQLite databases:** `create_all()` does not modify old tables. Stop
the app, make a backup (including WAL files if any), and test the migration on a
copy before applying it to your actual database. The normal Flask default path
is `instance/database.db`; confirm yours before running anything.

```sh
python migrate_marks.py path/to/test-copy.db
python migrate_marks.py path/to/test-copy.db --apply
```

The default command only performs preflight and rolls back. It matches legacy
subject names (case-insensitive, trimmed) to one course/semester subject. A
missing/ambiguous mapping, conflicting canonical ID, invalid semester or
duplicate canonical key stops the migration without changes. No rows are
removed and no grades are changed. Review and resolve such conflicts manually
with the data owner; do not guess or delete records to make the migration pass.
The explicit apply command backfills subject IDs and adds a unique index plus
non-null guards in one transaction. Repeat runs are safe. The app refuses
marks writes to an unprotected legacy schema rather than silently allow duplicates.

An existing non-SQLite deployment requires a database-specific migration to the
same unique and NOT NULL constraints; do not run the SQLite script there.
