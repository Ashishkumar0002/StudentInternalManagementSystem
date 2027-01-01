"""Exercise real Flask routes using only synthetic temporary data."""
import unittest
import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch
from app import Config, create_app
from models import db, User, Student, Course, Subject, Marks
from grading import weighted_percentage
import routes.student as student_routes

class GradingAuthTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        path = Path(self.temp.name) / 'test.db'
        self.cfg = patch.multiple(Config, SQLALCHEMY_DATABASE_URI=f'sqlite:///{path}',
                                  SECRET_KEY='test-only', PRIVATE_PHOTO_FOLDER=self.temp.name)
        self.cfg.start()
        self.app = create_app()
        self.app.config['TESTING'] = True
        with self.app.app_context():
            user = User(name='Synthetic', email='student@example.test', role='student', approved=True)
            user.set_password('synthetic-only')
            pending = User(name='Pending', email='pending@example.test', role='student', approved=False)
            pending.set_password('synthetic-only')
            db.session.add_all([user,pending])
            db.session.flush()
            self.student_user = user.id
            student = Student(user_id=user.id, father_name='Dummy', phone='0000000000', address='Dummy address',
                              gender='Other', dob=date(2000,1,1), semester=2)
            course = Course(course_name='Dummy Course')
            db.session.add_all([student,course])
            db.session.flush()
            for name,mark,total in [('A',10,10),('B',0,90)]:
                subject = Subject(subject_name=name, course_id=course.id,semester=2)
                db.session.add(subject)
                db.session.flush()
                db.session.add(Marks(student_id=student.id, course_id=course.id, subject_id=subject.id,
                                     subject=name, semester=2, marks=mark,total_marks=total))
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.cfg.stop()
        self.temp.cleanup()

    def login(self, email, password='synthetic-only', role='student', client=None):
        client = client or self.app.test_client()
        res = client.post('/auth/login', data=dict(email=email,password=password,role=role))
        with client.session_transaction() as s:
            flashes = s.pop('_flashes',[])
        return res,flashes

    def test_weighted_dashboard_and_results(self):
        self.assertEqual(weighted_percentage([]),0)
        client = self.app.test_client()
        response,_ = self.login('student@example.test',client=client)
        self.assertTrue(response.location.endswith('/student/dashboard'))
        with patch.object(student_routes,'render_template', side_effect=lambda template,**kwargs: str(kwargs['overall_percentage'])):
            self.assertEqual(client.get('/student/dashboard').data,b'10.0')
            self.assertEqual(client.get('/student/results').data,b'10.0')

    def test_generic_login(self):
        outcomes=[]
        for email,password,role in [
                ('absent@example.test','synthetic-only','student'),
                ('student@example.test','wrong-password','student'),
                ('student@example.test','synthetic-only','teacher'),
                ('pending@example.test','synthetic-only','student')]:
            res,flashes=self.login(email,password,role)
            outcomes.append((res.status_code,res.location,flashes))
        self.assertTrue(all(value==outcomes[0] for value in outcomes))
        self.assertEqual(outcomes[0][2],[('danger','Invalid credentials or account unavailable.')])

    def test_login_limit(self):
        for _ in range(10):
            res,_=self.login('absent@example.test')
            self.assertEqual(res.status_code,302)
        res,_=self.login('absent@example.test')
        self.assertEqual(res.status_code,429)
        self.assertEqual(res.headers['Retry-After'],'300')

    def test_generic_registration_duplicate(self):
        outcomes=[]
        for email in ('new@example.test','student@example.test'):
            client=self.app.test_client()
            res=client.post('/auth/register', data=dict(name='Dummy User', email=email,password='synthetic-only',
                confirm_password='synthetic-only',father_name='Dummy',phone='0000000000',
                address='Dummy address',gender='Other',dob='2000-01-01',semester='1'))
            with client.session_transaction() as s:
                outcomes.append((res.status_code,res.location,s.get('_flashes')))
        self.assertEqual(outcomes[0],outcomes[1])
        self.assertTrue(outcomes[0][1].endswith('/auth/login'))
        with self.app.app_context():
            self.assertEqual(User.query.filter_by(email='new@example.test').count(),1)
            self.assertEqual(User.query.filter_by(email='student@example.test').count(),1)
