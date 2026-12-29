"""Explicit, offline migration for the default SQLite database; dry-run by default.

Never guesses a missing subject, removes marks, or resolves duplicate records.
"""

import argparse
import sqlite3
from pathlib import Path


INDEX = 'uq_marks_student_course_subject_semester'
KEY = ('student_id', 'course_id', 'subject_id', 'semester')


def migrate(path, apply=False):
    uri = Path(path).resolve().as_uri() + '?mode=rw'
    connection = sqlite3.connect(uri, uri=True)
    try:
        # Keep checks, backfill and index creation in one transaction.
        connection.execute('BEGIN IMMEDIATE')
        subjects = connection.execute(
            'SELECT id, course_id, semester, subject_name FROM subjects').fetchall()
        by_id = {row[0]: row for row in subjects}
        by_name = {}
        for sid, course, semester, name in subjects:
            by_name.setdefault((course, semester, name.strip().casefold()), []).append(sid)

        keys = set()
        backfill = []
        rows = connection.execute(
            'SELECT id, student_id, course_id, subject_id, semester, subject FROM marks').fetchall()
        for row_id, student, course, sid, semester, name in rows:
            candidates = by_name.get((course, semester, name.strip().casefold()), [])
            if not 1 <= semester <= 8 or len(candidates) != 1:
                raise ValueError(f'Mark row {row_id} has a missing/ambiguous subject or invalid semester.')
            canonical_id = candidates[0]
            if sid is not None and (sid not in by_id or sid != canonical_id):
                raise ValueError(f'Mark row {row_id} has conflicting subject information.')
            key = (student, course, canonical_id, semester)
            if key in keys:
                raise ValueError(f'Mark row {row_id} conflicts with another canonical mark.')
            keys.add(key)
            if sid is None:
                backfill.append((canonical_id, row_id))

        if apply:
            connection.executemany('UPDATE marks SET subject_id=? WHERE id=?', backfill)
            connection.execute(f'CREATE UNIQUE INDEX IF NOT EXISTS {INDEX} '
                               'ON marks(student_id, course_id, subject_id, semester)')
            indexes = connection.execute('PRAGMA index_list(marks)').fetchall()
            idx = next((item for item in indexes if item[1] == INDEX), None)
            fields = tuple(item[2] for item in connection.execute(f'PRAGMA index_info({INDEX})'))
            if not idx or not idx[2] or idx[4] or fields != KEY:
                raise ValueError('Existing marks index conflicts with the expected unique index.')
            # Legacy SQLite columns cannot become NOT NULL without a table rewrite.
            # Triggers enforce non-null while preserving every existing row.
            for operation in ('INSERT', 'UPDATE'):
                trigger = f'marks_subject_required_{operation.lower()}'
                connection.execute(f'''
                    CREATE TRIGGER IF NOT EXISTS {trigger}
                    BEFORE {operation} ON marks
                    WHEN NEW.subject_id IS NULL
                    BEGIN SELECT RAISE(ABORT, 'canonical subject is required'); END
                ''')
            connection.commit()
        else:
            connection.rollback()
        return len(rows), len(backfill)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', help='Path to an existing SQLite database')
    parser.add_argument('--apply', action='store_true', help='Apply after backup and a successful dry-run')
    args = parser.parse_args()
    try:
        rows, backfilled = migrate(args.database, args.apply)
    except (ValueError, sqlite3.Error) as exc:
        parser.exit(1, f'Migration stopped without committing: {exc}\n')
    print(f'{"Applied" if args.apply else "Preflight only"}: {rows} marks validated; '
          f'{backfilled} subject IDs {"backfilled" if args.apply else "would be backfilled"}.')


if __name__ == '__main__':
    main()
