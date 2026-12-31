"""Offline regression coverage; every database, image and account is synthetic."""
import io
import tempfile
import unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch

from PIL import Image
from sqlalchemy.exc import IntegrityError
from jinja2 import ChoiceLoader, DictLoader
from app import Config, create_app
from models import db, User, Student, Course, Subject, StudentCourse, StudentSubject, Marks
from utils import private_photo_path, save_uploaded_file

class PhotoDeletionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.static = self.root / 'static'
        self.static.mkdir()
        (self.static / 'uploads').mkdir()
        (self.static / 'uploads' / 'legacy.jpg').write_bytes(b'synthetic legacy')
        self.cfg = patch.multiple(Config, SQLALCHEMY_DATABASE_URI=f'sqlite:///{self.root / "test.db"}',
                                  SECRET_KEY='synthetic-only', PRIVATE_PHOTO_FOLDER=str(self.root / 'photos'))
        self.cfg.start()
        self.app = create_app()
        self.app.static_folder = str(self.static)
        self.app.jinja_loader = ChoiceLoader([self.app.jinja_loader, DictLoader({'404.html': 'Not found'})])
        self.app.config['TESTING'] = True
        with self.app.app_context():
            def user(name, role, approved=True):
                u = User(name=name, email=f'{name}@example.test', role=role, approved=approved)
                u.set_password('synthetic')
                db.session.add(u)
                db.session.flush()
                return u
            self.teacher = user('Teacher', 'teacher').id
            def student(name, approved=True):
                u = user(name, 'student', approved)
                s = Student(user_id=u.id, father_name='Synthetic', phone='0000000000', address='Synthetic',
                            gender='Other', dob=date(2000, 1, 1), photo_path='default.jpg')
                db.session.add(s)
                db.session.flush()
                return s.id, u.id
            self.one, self.one_user = student('One')
            self.two, self.two_user = student('Two')
            self.pending, self.pending_user = student('Pending', False)
            self.empty, self.empty_user = student('Empty')
            self.course = Course(course_name='Synthetic Course')
            self.empty_course = Course(course_name='Empty Course')
            db.session.add_all([self.course, self.empty_course])
            db.session.flush()
            self.course_id, self.empty_course_id = self.course.id, self.empty_course.id
            s = Subject(subject_name='Synthetic Subject', course_id=self.course_id, semester=1)
            e = Subject(subject_name='Empty Subject', course_id=self.course_id, semester=1)
            db.session.add_all([s, e])
            db.session.flush()
            self.subject_id, self.empty_subject_id = s.id, e.id
            db.session.add_all([
                StudentCourse(student_id=self.one, course_id=self.course_id),
                StudentSubject(student_id=self.pending, subject_id=self.subject_id),
                Marks(student_id=self.one, course_id=self.course_id, subject_id=self.subject_id,
                      semester=1, subject='Synthetic Subject', marks=75, total_marks=100)
            ])
            db.session.commit()
        self.client = self.login(self.teacher)

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.cfg.stop()
        self.tmp.cleanup()

    def login(self, uid):
        cli = self.app.test_client()
        with cli.session_transaction() as sess:
            sess['_user_id'] = str(uid)
            sess['_fresh'] = True
        return cli

    def photo(self, size=(60, 50), fmt='PNG'):
        buffer = io.BytesIO()
        Image.new('RGB', size, 'red').save(buffer, format=fmt)
        buffer.seek(0)
        return buffer

    def edit(self, sid, photo):
        return self.client.post(f'/teacher/students/{sid}/edit', data={
            'name':'Synthetic Student', 'father_name':'Synthetic', 'phone':'0000000000',
            'address':'Synthetic', 'gender':'Other', 'dob':'2000-01-01', 'photo':photo
        }, content_type='multipart/form-data')

    def create_payload(self, photo, email='new@example.test'):
        return dict(name='Synthetic New', email=email, password='synthetic', confirm_password='synthetic',
                    father_name='Synthetic', phone='0000000000', address='Synthetic', gender='Other',
                    dob='2000-01-01', semester='1', photo=photo)

    def test_uploads_private_owner_teacher_legacy_denied(self):
        r = self.edit(self.one, (self.photo(), 'original.png'))
        self.assertEqual(r.status_code, 302)
        with self.app.app_context():
            name = db.session.get(Student, self.one).photo_path
            self.assertRegex(name, r'^[a-f0-9]{32}\.jpg$')
            path = private_photo_path(name)
            self.assertTrue(path.is_file())
            with Image.open(path) as img:
                self.assertEqual(img.format, 'JPEG')
                self.assertEqual(img.size, (60,50))
            db.session.get(Student,self.two).photo_path = 'legacy.jpg'
            db.session.commit()
        route = f'/student-photo/{self.one}'
        self.assertEqual(self.app.test_client().get(route).status_code, 302)
        for cli in (self.client, self.login(self.one_user)):
            response = cli.get(route)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, 'image/jpeg')
            self.assertIn('no-store', response.headers['Cache-Control'])
            response.close()
        self.assertEqual(self.login(self.two_user).get(route).status_code, 404)
        self.assertEqual(self.login(self.pending_user).get(route).status_code, 404)
        self.assertEqual(self.client.get('/static/uploads/legacy.jpg').status_code, 404)
        self.assertEqual(self.client.get('/static/uploads/' + name).status_code, 404)
        self.assertEqual(self.client.get(f'/student-photo/{self.two}').mimetype, 'image/svg+xml')
        self.assertEqual((self.static/'uploads'/'legacy.jpg').read_bytes(), b'synthetic legacy')

    def test_invalid_upload_all_paths_and_edit_preserves_old(self):
        self.edit(self.one, (self.photo(), 'good.png'))
        with self.app.app_context():
            old = db.session.get(Student,self.one).photo_path
        for name, make in [('bad.jpg',lambda:io.BytesIO(b'<svg></svg>')),
                           ('big.png',lambda:self.photo((4097,1))),
                           ('huge.jpg',lambda:io.BytesIO(b'x'*(5*1024*1024+1))),
                           ('bad.svg',lambda:self.photo())]:
            with self.subTest(name=name):
                r = self.edit(self.one, (make(),name))
                self.assertTrue(r.location.endswith('/edit'))
                for cli,route in ((self.app.test_client(),'/auth/register'),(self.client,'/teacher/students/add')):
                    r = cli.post(route, data=self.create_payload((make(),name)), content_type='multipart/form-data')
                    self.assertTrue(r.location.endswith(route))
                with self.app.app_context():
                    self.assertEqual(db.session.get(Student,self.one).photo_path,old)
                    self.assertTrue(private_photo_path(old).exists())
                    self.assertIsNone(User.query.filter_by(email='new@example.test').first())

    def test_registration_and_teacher_add_store_valid_images(self):
        for cli,route,email in ((self.app.test_client(),'/auth/register','reg@example.test'),
                                (self.client,'/teacher/students/add','add@example.test')):
            r=cli.post(route,data=self.create_payload((self.photo(),'valid.png'),email),content_type='multipart/form-data')
            self.assertEqual(r.status_code,302)
            with self.app.app_context():
                student=User.query.filter_by(email=email).one().student
                self.assertTrue(private_photo_path(student.photo_path).is_file())

    def test_rollback_keeps_old_photo_and_cleans_new(self):
        self.edit(self.empty, (self.photo(),'old.png'))
        with self.app.app_context():
            old = db.session.get(Student,self.empty).photo_path
        with patch.object(db.session, 'commit', side_effect=IntegrityError('synthetic',{},Exception())):
            self.edit(self.empty,(self.photo(),'new.png'))
            self.client.post(f'/teacher/students/{self.empty}/delete')
        with self.app.app_context():
            self.assertEqual(db.session.get(Student,self.empty).photo_path, old)
            self.assertTrue(private_photo_path(old).exists())
            self.assertEqual(len(list((self.root/'photos').glob('*.jpg'))),1)
        self.edit(self.empty,(self.photo(),'new.png'))
        with self.app.app_context():
            self.assertFalse(private_photo_path(old).exists())
            new=db.session.get(Student,self.empty).photo_path
        self.client.post(f'/teacher/students/{self.empty}/delete')
        with self.app.app_context():
            self.assertIsNone(db.session.get(Student,self.empty))
            self.assertIsNone(db.session.get(User,self.empty_user))
            self.assertFalse(private_photo_path(new).exists())

    def test_deletion_and_rejection_preserve_academic_records(self):
        routes=[f'/teacher/students/{self.one}/delete',f'/teacher/approvals/{self.pending_user}/reject',
                f'/teacher/approvals/{self.one_user}/reject',f'/teacher/courses/{self.course_id}/delete',
                f'/teacher/subjects/{self.subject_id}/delete']
        for route in routes:
            self.assertEqual(self.client.post(route).status_code,302)
        with self.app.app_context():
            self.assertEqual(Marks.query.count(),1)
            self.assertEqual(StudentCourse.query.count(),1)
            self.assertEqual(StudentSubject.query.count(),1)
            self.assertIsNotNone(db.session.get(Student,self.one))
            self.assertIsNotNone(db.session.get(Student,self.pending))
            self.assertIsNotNone(db.session.get(Course,self.course_id))
            self.assertIsNotNone(db.session.get(Subject,self.subject_id))
        self.client.post(f'/teacher/subjects/{self.empty_subject_id}/delete')
        self.client.post(f'/teacher/courses/{self.empty_course_id}/delete')
        with self.app.app_context():
            self.assertIsNone(db.session.get(Subject,self.empty_subject_id))
            self.assertIsNone(db.session.get(Course,self.empty_course_id))

    def test_legacy_schema_fails_closed(self):
        from sqlalchemy import text
        with self.app.app_context():
            # Only alter the isolated synthetic table.
            db.session.execute(text('DROP TABLE marks'))
            db.session.execute(text('CREATE TABLE marks (id INTEGER PRIMARY KEY, student_id INTEGER, course_id INTEGER, subject_id INTEGER, semester INTEGER, subject TEXT, marks REAL, total_marks REAL, created_at DATETIME, updated_at DATETIME)'))
            db.session.commit()
        self.client.post(f'/teacher/students/{self.empty}/delete')
        self.client.post(f'/teacher/courses/{self.empty_course_id}/delete')
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Student,self.empty))
            self.assertIsNotNone(db.session.get(Course,self.empty_course_id))

    def test_database_restricts_bypassing_precheck(self):
        with self.app.app_context():
            for model, ident in ((Student,self.one),(Course,self.course_id),(Subject,self.subject_id)):
                with self.assertRaises(IntegrityError):
                    model.query.filter_by(id=ident).delete(synchronize_session=False)
                    db.session.commit()
                db.session.rollback()
            self.assertEqual(Marks.query.count(),1)

if __name__ == '__main__':
    unittest.main()
