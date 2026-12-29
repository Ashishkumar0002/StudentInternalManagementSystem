"""
Database Models for Student Management System
This file defines all database tables and their relationships
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# Initialize SQLAlchemy database
db = SQLAlchemy()


class User(UserMixin, db.Model):
    """
    User model for both teachers and students
    - Teachers have role='teacher'
    - Students have role='student'
    - All users must be approved to log in (approved=True)
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # 'teacher' or 'student'
    approved = db.Column(db.Boolean, default=False)  # Students need approval, teachers are auto-approved
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    student = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set the password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify the password against the hash"""
        return check_password_hash(self.password_hash, password)
    
    def is_teacher(self):
        """Check if user is a teacher"""
        return self.role == 'teacher'
    
    def is_student(self):
        """Check if user is a student"""
        return self.role == 'student'
    
    def __repr__(self):
        return f'<User {self.name} ({self.role})>'


class Student(db.Model):
    """
    Student detailed information with semester tracking
    Extends the User model with student-specific fields
    FEATURE: Semester support (1-8) for tracking academic progress
    """
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    father_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text, nullable=False)
    gender = db.Column(db.String(10), nullable=False)  # 'Male', 'Female', 'Other'
    dob = db.Column(db.Date, nullable=False)
    photo_path = db.Column(db.String(255), default='default.jpg')
    semester = db.Column(db.Integer, default=1, nullable=False)  # Semester 1-8
    is_graduated = db.Column(db.Boolean, default=False)  # Track graduation status
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    marks = db.relationship('Marks', backref='student', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Student {self.user.name} - Semester {self.semester}>'
    
    def promote_to_next_semester(self):
        """Promote student to next semester or mark as graduated"""
        if self.semester < 8:
            self.semester += 1
            return True, f"Promoted to Semester {self.semester}"
        else:
            self.is_graduated = True
            return False, "Student completed all semesters - marked as graduated"
    
    def is_valid_semester(self):
        """Validate semester is between 1-8"""
        return 1 <= self.semester <= 8


class Course(db.Model):
    """
    Course model - contains course information
    Teachers can create and manage courses
    """
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    course_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    marks = db.relationship('Marks', backref='course', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Course {self.course_name}>'


class Subject(db.Model):
    """
    Subject model with semester support
    Subjects are organized by semester within courses
    FEATURE: Semester field links subjects to specific semesters (1-8)
    """
    __tablename__ = 'subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    subject_name = db.Column(db.String(100), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    semester = db.Column(db.Integer, default=1, nullable=False)  # Subject semester (1-8)
    description = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    course = db.relationship('Course', backref='subjects')
    student_subjects = db.relationship('StudentSubject', backref='subject', cascade='all, delete-orphan')
    marks = db.relationship('Marks', backref='subject_rel', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Subject {self.subject_name} - Sem {self.semester}>'
    
    def __repr__(self):
        return f'<Subject {self.subject_name}>'


class StudentSubject(db.Model):
    """
    StudentSubject model - assigns subjects to students
    Links students with the subjects they are enrolled in
    """
    __tablename__ = 'student_subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    student = db.relationship('Student', backref='subject_enrollments')
    
    def __repr__(self):
        return f'<StudentSubject Student:{self.student_id} Subject:{self.subject_id}>'


class StudentCourse(db.Model):
    """
    StudentCourse model - assigns courses to students
    Links students with the courses they are enrolled in
    """
    __tablename__ = 'student_courses'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    student = db.relationship('Student', backref='course_enrollments')
    course = db.relationship('Course', backref='enrolled_students')
    
    def __repr__(self):
        return f'<StudentCourse Student:{self.student_id} Course:{self.course_id}>'


class Marks(db.Model):
    """
    Marks model with semester support
    Stores marks for each student in each subject with semester tracking
    FEATURE: Semester field ensures marks are organized semester-wise
    """
    __tablename__ = 'marks'
    __table_args__ = (
        db.UniqueConstraint('student_id', 'course_id', 'subject_id', 'semester',
                            name='uq_marks_student_course_subject_semester'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    semester = db.Column(db.Integer, default=1, nullable=False)  # Semester for which marks are recorded (1-8)
    subject = db.Column(db.String(100), nullable=False)  # Subject name (for backward compatibility)
    marks = db.Column(db.Float, default=0.0)  # Marks obtained (0-100)
    total_marks = db.Column(db.Float, default=100.0)  # Total possible marks
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_percentage(self):
        """Calculate percentage of marks"""
        if self.total_marks == 0:
            return 0
        return round((self.marks / self.total_marks) * 100, 2)
    
    def get_status(self):
        """Return Pass or Fail based on percentage (40% is pass)"""
        percentage = self.get_percentage()
        return 'Pass' if percentage >= 40 else 'Fail'
    
    def __repr__(self):
        return f'<Marks {self.student.user.name} - {self.subject} (Sem {self.semester})>'
