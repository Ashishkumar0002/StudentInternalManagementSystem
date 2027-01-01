"""Synthetic regression tests for both forms and the legacy SQLite migration."""
import sqlite3
import tempfile
import threading
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from app import Config, create_app
from models import db, User, Student, Course, Subject, StudentCourse, StudentSubject, Marks
from migrate_marks import migrate
from sqlalchemy.exc import IntegrityError
import routes.teacher as teacher


class MarksTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        db_path = Path(self.temp.name) / 'test.db'
        self.config = patch.multiple(Config, SQLALCHEMY_DATABASE_URI=f'sqlite:///{db_path}',
                                     SECRET_KEY='test-only', UPLOAD_FOLDER=self.temp.name)
        self.config.start()
        self.app = create_app()
        self.app.config['TESTING'] = True
        with self.app.app_context():
            def user(role, name, approved=True):
                item = User(name=name, email=f'{name}@example.test', role=role, approved=approved)
                item.set_password('synthetic-only')
                db.session.add(item)
                db.session.flush()
                return item
            self.teacher = user('teacher', 'Teacher').id
            def student(name, approved=True, semester=2):
                item = Student(user_id=user('student', name, approved).id, father_name='Synthetic',
                               phone='0000000000', address='Synthetic', gender='Other',
                               dob=date(2000, 1, 1), semester=semester)
                db.session.add(item)
                db.session.flush()
                return item.id
            self.enrolled = student('Enrolled')
            self.unenrolled = student('Unenrolled')
            self.pending = student('Pending', False)
            self.explicit = student('Explicit')
            self.course = Course(course_name='Synthetic Course')
            other = Course(course_name='Other Course')
            db.session.add_all([self.course, other])
            db.session.flush()
            self.course_id = self.course.id
            self.other_id = other.id
            math = Subject(subject_name='Mathematics', course_id=self.course_id, semester=2)
            physics = Subject(subject_name='Physics', course_id=self.course_id, semester=2)
            old = Subject(subject_name='History', course_id=self.course_id, semester=1)
            future = Subject(subject_name='Chemistry', course_id=self.course_id, semester=3)
            unrelated = Subject(subject_name='Different', course_id=self.other_id, semester=2)
            db.session.add_all([math, physics, old, future, unrelated])
            db.session.flush()
            self.subject_id = math.id
            for sid in (self.enrolled, self.pending, self.explicit):
                db.session.add(StudentCourse(student_id=sid, course_id=self.course_id))
            db.session.add(StudentSubject(student_id=self.explicit, subject_id=physics.id))
            db.session.commit()
        self.client = self.client_for_teacher()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.config.stop()
        self.temp.cleanup()

    def client_for_teacher(self):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session['_user_id'] = str(self.teacher)
            session['_fresh'] = True
        return client

    def payload(self, **changes):
        fields = dict(student_id=self.enrolled, course_id=self.course_id,
                      subject='Mathematics', semester='2', marks='75', total_marks='100')
        fields.update(changes)
        return fields

    def count(self):
        with self.app.app_context():
            return Marks.query.count()

    def post(self, route, payload, client=None):
        return (client or self.client).post(route, data=payload)

    def test_invalid_scores_all_add_paths(self):
        for route in ('/teacher/marks/add', '/teacher/results/add'):
            for fields in ({'marks': ''}, {'marks': 'nan'}, {'marks': 'inf'}, {'marks': '-1'},
                           {'marks': '101'}, {'marks': 'bad'}, {'total_marks': ''}, {'total_marks': '0'},
                           {'total_marks': '-5'}, {'total_marks': 'nan'}, {'total_marks': 'inf'},
                           {'total_marks': 'bad'}):
                with self.subTest(route=route, fields=fields):
                    response = self.post(route, self.payload(**fields))
                    self.assertEqual(response.status_code, 302)
                    self.assertTrue(response.location.endswith(route))
                    self.assertEqual(self.count(), 0)

    def test_invalid_enrollment_all_add_paths(self):
        for route in ('/teacher/marks/add', '/teacher/results/add'):
            for fields in ({'student_id': self.pending}, {'student_id': self.unenrolled},
                           {'student_id': 9999}, {'course_id': self.other_id},
                           {'subject': 'Different'}, {'subject': 'Mathematics', 'semester': '1'},
                           {'subject': 'Chemistry', 'semester': '3'}, {'semester': '0'},
                           {'student_id': self.explicit}, {'semester': 'NaN'}):
                with self.subTest(route=route, fields=fields):
                    response = self.post(route, self.payload(**fields))
                    self.assertEqual(response.status_code, 302)
                    self.assertTrue(response.location.endswith(route))
                    self.assertEqual(self.count(), 0)

    def test_valid_zero_canonical_and_cross_route_duplicate(self):
        response = self.post('/teacher/marks/add', self.payload(subject=' mathematics ', marks='0'))
        self.assertTrue(response.location.endswith('/teacher/marks'))
        response = self.post('/teacher/results/add', self.payload(subject='MATHEMATICS'))
        self.assertTrue(response.location.endswith('/teacher/results/add'))
        with self.app.app_context():
            mark = Marks.query.one()
            self.assertEqual((mark.subject_id, mark.subject, mark.marks, mark.semester),
                             (self.subject_id, 'Mathematics', 0, 2))

    def test_explicit_allowed_subject_and_required_result_semester(self):
        payload = self.payload(student_id=self.explicit, subject='Physics')
        payload.pop('semester')
        payload.pop('total_marks')
        response = self.post('/teacher/results/add', payload)
        self.assertTrue(response.location.endswith('/teacher/results/add'))
        self.assertEqual(self.count(), 0)
        payload['semester'] = '2'
        response = self.post('/teacher/results/add', payload)
        self.assertTrue(response.location.endswith('/teacher/results'))
        with self.app.app_context():
            mark = Marks.query.one()
            self.assertEqual((mark.semester, mark.total_marks), (2, 100))

    def test_explicit_semester_rejected_before_any_write(self):
        from werkzeug.datastructures import MultiDict
        for value in (None, '', '0', '9', '-1', '2.5', 'NaN', 'abc', ' 2 ', ['1', '2']):
            with self.subTest(semester=value):
                fields = self.payload()
                subject = dict(course_id=self.course_id, subject_name='New Subject')
                fields.pop('semester')
                if value is not None:
                    fields['semester'] = value
                    subject['semester'] = value
                mark_response = self.post('/teacher/results/add', MultiDict(fields))
                subject_response = self.post('/teacher/subjects/add', MultiDict(subject))
                self.assertTrue(mark_response.location.endswith('/teacher/results/add'))
                self.assertTrue(subject_response.location.endswith('/teacher/subjects/add'))
                self.assertEqual(self.count(), 0)
                with self.app.app_context():
                    self.assertIsNone(Subject.query.filter_by(subject_name='New Subject').first())

    def test_semester_history_and_subject_duplicates(self):
        for semester in ('1', '2', '8'):
            fields = dict(course_id=self.course_id, subject_name='Seminar', semester=semester)
            response = self.post('/teacher/subjects/add', fields)
            self.assertTrue(response.location.endswith('/teacher/subjects'))
            duplicate = self.post('/teacher/subjects/add', {**fields, 'subject_name':' seminar '})
            self.assertTrue(duplicate.location.endswith('/teacher/subjects/add'))
        with self.app.app_context():
            self.assertEqual(sorted(subject.semester for subject in
                                    Subject.query.filter_by(subject_name='Seminar')), [1, 2, 8])
        for semester in ('1', '2'):
            data = self.payload(semester=semester, subject='Seminar')
            response = self.post('/teacher/results/add', data)
            self.assertTrue(response.location.endswith('/teacher/results'))
            duplicate = self.post('/teacher/results/add', data)
            self.assertTrue(duplicate.location.endswith('/teacher/results/add'))
        future = self.post('/teacher/results/add', self.payload(semester='8', subject='Seminar'))
        self.assertTrue(future.location.endswith('/teacher/results/add'))
        with self.app.app_context():
            self.assertEqual(sorted(mark.semester for mark in Marks.query.all()), [1, 2])

    def test_edit_invalid_scores_no_mutation_and_edit_valid(self):
        self.post('/teacher/marks/add', self.payload())
        with self.app.app_context():
            mark_id = Marks.query.one().id
        for prefix in ('marks', 'results'):
            route = f'/teacher/{prefix}/{mark_id}/edit'
            for fields in ({'marks': ''}, {'marks': 'nan'}, {'marks': 'inf'},
                           {'marks': '101'}, {'total_marks': '0'}, {'total_marks': 'bad'},
                           {'total_marks': 'nan'}, {'marks': '-1'}):
                with self.subTest(prefix=prefix, fields=fields):
                    response = self.post(route, self.payload(**fields))
                    self.assertTrue(response.location.endswith(route))
                    with self.app.app_context():
                        self.assertEqual((Marks.query.one().marks, Marks.query.one().total_marks), (75, 100))
            response = self.post(route, self.payload(marks='50'))
            self.assertTrue(response.location.endswith(f'/teacher/{prefix}'))
            with self.app.app_context():
                self.assertEqual(Marks.query.one().marks, 50)
                Marks.query.one().marks = 75
                db.session.commit()

    def test_result_edit_subject_valid_and_duplicate_rejected(self):
        self.post('/teacher/marks/add', self.payload())
        self.post('/teacher/marks/add', self.payload(subject='Physics'))
        with self.app.app_context():
            mark_id = Marks.query.filter_by(subject='Mathematics').one().id
        route = f'/teacher/results/{mark_id}/edit'
        for subject in ('Physics', 'Unrelated', ''):
            response = self.post(route, self.payload(subject=subject, marks='20'))
            self.assertTrue(response.location.endswith(route))
            with self.app.app_context():
                mark = db.session.get(Marks, mark_id)
                self.assertEqual((mark.subject_id, mark.marks), (self.subject_id, 75))

    def test_database_constraint_after_precheck_race(self):
        # Two independent requests both pass the application duplicate pre-check.
        barrier = threading.Barrier(2)
        original = teacher.duplicate_mark
        responses, failures = [], []
        def concurrent_precheck(*args, **kwargs):
            found = original(*args, **kwargs)
            barrier.wait(timeout=5)
            return found
        def run():
            try:
                response = self.post('/teacher/marks/add', self.payload(), self.client_for_teacher())
                responses.append((response.status_code, response.location))
            except Exception as exc:
                failures.append(exc)
        with patch.object(teacher, 'duplicate_mark', side_effect=concurrent_precheck):
            first, second = threading.Thread(target=run), threading.Thread(target=run)
            first.start()
            second.start()
            first.join(10)
            second.join(10)
        self.assertFalse(first.is_alive() or second.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual(len(responses), 2)
        self.assertEqual(self.count(), 1)
        self.assertEqual(sum(location.endswith('/teacher/marks') for _, location in responses), 1)
        self.assertTrue(all(status == 302 for status, _ in responses))
        # Even direct inserts cannot bypass uniqueness on the canonical key.
        with self.app.app_context():
            db.session.add(Marks(student_id=self.enrolled, course_id=self.course_id, subject_id=self.subject_id,
                                 semester=2, subject='MATHEMATICS', marks=20, total_marks=100))
            with self.assertRaises(IntegrityError):
                db.session.commit()
            db.session.rollback()

    def test_unmigrated_legacy_table_refuses_writes(self):
        # This only replaces the disposable synthetic table, never a real database.
        from sqlalchemy import text
        with self.app.app_context():
            db.session.execute(text('DROP TABLE marks'))
            db.session.execute(text("""
                CREATE TABLE marks (id INTEGER PRIMARY KEY, student_id INTEGER,
                    course_id INTEGER, subject_id INTEGER, semester INTEGER, subject TEXT,
                    marks REAL, total_marks REAL, created_at DATETIME, updated_at DATETIME)
            """))
            db.session.commit()
        response = self.post('/teacher/marks/add', self.payload())
        self.assertTrue(response.location.endswith('/teacher/marks/add'))
        self.assertEqual(self.count(), 0)
        # Explicitly migrate the synthetic legacy schema and retry the real endpoint.
        migrate(Path(self.temp.name) / 'test.db', True)
        response = self.post('/teacher/marks/add', self.payload())
        self.assertTrue(response.location.endswith('/teacher/marks'))
        self.assertEqual(self.count(), 1)

    def test_add_forms_and_existing_subject_semester_ui_render(self):
        for route in ('/teacher/marks/add', '/teacher/results/add', '/teacher/subjects/add', '/teacher/subjects'):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Semester', response.data)
        response = self.post('/teacher/subjects/add',
                             dict(course_id=self.course_id, subject_name='Advanced AI', semester='2'))
        self.assertTrue(response.location.endswith('/teacher/subjects'))
        with self.app.app_context():
            self.assertEqual(Subject.query.filter_by(subject_name='Advanced AI').one().semester, 2)


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.file = Path(self.temp.name) / 'legacy.db'
        with sqlite3.connect(self.file) as connection:
            connection.executescript("""
                CREATE TABLE subjects (id INTEGER PRIMARY KEY, course_id INTEGER,
                                       semester INTEGER, subject_name TEXT);
                CREATE TABLE marks (id INTEGER PRIMARY KEY, student_id INTEGER,
                    course_id INTEGER, subject_id INTEGER, semester INTEGER, subject TEXT,
                    marks REAL, total_marks REAL);
                INSERT INTO subjects VALUES (7,1,2,'Mathematics');
                INSERT INTO marks VALUES (1,1,1,NULL,2,' mathematics ',80,100);
            """)
    def tearDown(self):
        self.temp.cleanup()

    def test_dry_run_then_atomic_apply_and_constraint(self):
        self.assertEqual(migrate(self.file), (1, 1))
        with sqlite3.connect(self.file) as connection:
            self.assertIsNone(connection.execute('SELECT subject_id FROM marks').fetchone()[0])
        self.assertEqual(migrate(self.file, True), (1, 1))
        self.assertEqual(migrate(self.file, True), (1, 0))
        with sqlite3.connect(self.file) as connection:
            self.assertEqual(connection.execute('SELECT subject_id, marks, total_marks FROM marks').fetchone(),
                             (7, 80, 100))
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO marks VALUES(2,1,1,7,2,'Math',9,10)")
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO marks VALUES(2,2,1,NULL,2,'Math',9,10)")

    def test_duplicate_legacy_aborts_without_changes(self):
        with sqlite3.connect(self.file) as connection:
            connection.execute("INSERT INTO marks VALUES(2,1,1,NULL,2,'MATHEMATICS',9,10)")
        with self.assertRaises(ValueError):
            migrate(self.file, True)
        with sqlite3.connect(self.file) as connection:
            self.assertEqual(connection.execute('SELECT subject_id FROM marks ORDER BY id').fetchall(),
                             [(None,), (None,)])
            self.assertEqual(connection.execute('PRAGMA index_list(marks)').fetchall(), [])

    def test_ambiguous_legacy_aborts(self):
        with sqlite3.connect(self.file) as connection:
            connection.execute("INSERT INTO subjects VALUES(8,1,2,'MATHEMATICS')")
        with self.assertRaises(ValueError):
            migrate(self.file, True)
        with sqlite3.connect(self.file) as connection:
            self.assertEqual(connection.execute('SELECT subject_id FROM marks').fetchone(), (None,))


if __name__ == '__main__':
    unittest.main()
