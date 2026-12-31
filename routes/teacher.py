"""
Teacher Routes
Handles all teacher operations: student management, approvals, courses, and marks
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, User, Student, Course, Marks, Subject, StudentSubject, StudentCourse
from datetime import datetime
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from marks_validation import (validate_scores, resolve_mark_subject,
                              ensure_marks_schema, duplicate_mark)
from functools import wraps
import os
from utils import (
    save_uploaded_file, delete_uploaded_file, validate_phone
)

# Create blueprint
teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')


def teacher_required(f):
    """Decorator to ensure only teachers can access the route"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_teacher():
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


@teacher_bp.route('/dashboard')
@login_required
@teacher_required
def dashboard():
    """Teacher Dashboard - Shows overview of all students and approvals with semester stats"""
    total_students = Student.query.count()
    total_courses = Course.query.count()
    pending_approvals = User.query.filter_by(role='student', approved=False).count()
    
    # Semester-wise student distribution
    semester_stats = {}
    for sem in range(1, 9):
        count = Student.query.filter_by(semester=sem).count()
        semester_stats[f'sem_{sem}'] = count
    
    # Get recent registrations with their semester info
    recent_registrations = User.query.filter_by(role='student').order_by(User.created_at.desc()).limit(5).all()
    
    return render_template('teacher_dashboard.html',
                         total_students=total_students,
                         total_courses=total_courses,
                         pending_approvals=pending_approvals,
                         recent_registrations=recent_registrations,
                         semester_stats=semester_stats)


@teacher_bp.route('/students')
@login_required
@teacher_required
def view_students():
    """
    View all students in paginated table
    Supports search by name, email, or phone and filtering by semester
    """
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    semester = request.args.get('semester', '', type=str)
    
    query = User.query.filter_by(role='student', approved=True).join(Student)
    
    # Apply semester filter
    if semester and semester.isdigit():
        sem_num = int(semester)
        if 1 <= sem_num <= 8:
            query = query.filter(Student.semester == sem_num)
    
    # Apply search filter
    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%')) |
            (Student.phone.ilike(f'%{search}%'))
        )
    
    # Paginate results (10 students per page)
    pagination = query.paginate(page=page, per_page=10)
    students = [user.student for user in pagination.items]
    
    return render_template('view_students.html',
                         students=students,
                         pagination=pagination,
                         search=search,
                         current_semester=semester)


@teacher_bp.route('/students/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_student():
    """Teacher can manually add a new student"""
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        father_name = request.form.get('father_name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        gender = request.form.get('gender', '')
        dob = request.form.get('dob', '')
        semester_str = request.form.get('semester', '1')
        
        # Validation
        errors = []
        
        if not all([name, email, password, father_name, phone, address, gender, dob, semester_str]):
            errors.append('All fields are required.')
        
        # Validate semester
        try:
            semester = int(semester_str)
            if semester < 1 or semester > 8:
                errors.append('Semester must be between 1 and 8.')
        except (ValueError, TypeError):
            errors.append('Invalid semester value.')
        
        if len(password) < 6:
            errors.append('Password must be at least 6 characters long.')
        
        if User.query.filter_by(email=email).first():
            errors.append('Email already in use.')
        
        if not validate_phone(phone):
            errors.append('Phone number must be 10-15 digits.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('teacher.add_student'))
        
        photo_filename = 'default.jpg'
        try:
            # Create new user (approved by default when teacher adds)
            user = User(
                name=name,
                email=email,
                role='student',
                approved=True  # Auto-approve when teacher adds
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            
            # Handle photo upload using utility function
            photo_filename = 'default.jpg'
            if 'photo' in request.files:
                photo_file = request.files['photo']
                photo_filename = save_uploaded_file(photo_file, user.id, prefix='student')
            
            # Create student profile
            student = Student(
                user_id=user.id,
                father_name=father_name,
                phone=phone,
                address=address,
                gender=gender,
                dob=datetime.strptime(dob, '%Y-%m-%d').date(),
                photo_path=photo_filename,
                semester=semester
            )
            db.session.add(student)
            db.session.commit()
            
            flash(f'Student {name} added successfully!', 'success')
            return redirect(url_for('teacher.view_students'))
        
        except ValueError as exc:
            db.session.rollback()
            delete_uploaded_file(photo_filename)
            flash(str(exc), 'danger')
            return redirect(url_for('teacher.add_student'))
        except Exception:
            db.session.rollback()
            delete_uploaded_file(photo_filename)
            flash('An error occurred while adding the student. Please try again.', 'danger')
            return redirect(url_for('teacher.add_student'))
    
    return render_template('add_student.html')


@teacher_bp.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_student(student_id):
    """Edit student information"""
    student = Student.query.get_or_404(student_id)
    
    if request.method == 'POST':
        # Get form data
        student.user.name = request.form.get('name', '').strip()
        student.father_name = request.form.get('father_name', '').strip()
        student.phone = request.form.get('phone', '').strip()
        student.address = request.form.get('address', '').strip()
        student.gender = request.form.get('gender', '')
        dob = request.form.get('dob', '')
        
        # Validation
        errors = []
        
        if not all([student.user.name, student.father_name, student.phone, student.address, student.gender, dob]):
            errors.append('All fields are required.')
        
        if not validate_phone(student.phone):
            errors.append('Phone number must be 10-15 digits.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('teacher.edit_student', student_id=student_id))
        
        old_photo = student.photo_path
        new_photo = None
        try:
            student.dob = datetime.strptime(dob, '%Y-%m-%d').date()
            photo_file = request.files.get('photo')
            if photo_file and photo_file.filename:
                new_photo = save_uploaded_file(photo_file, student.id, prefix='student')
                student.photo_path = new_photo

            db.session.commit()
            # The old photo is still needed if validation or commit fails.
            if new_photo:
                delete_uploaded_file(old_photo)
            flash(f'Student {student.user.name} updated successfully!', 'success')
            return redirect(url_for('teacher.view_students'))
        
        except ValueError as exc:
            db.session.rollback()
            delete_uploaded_file(new_photo)
            flash(str(exc), 'danger')
            return redirect(url_for('teacher.edit_student', student_id=student_id))
        except Exception:
            db.session.rollback()
            delete_uploaded_file(new_photo)
            flash('An error occurred while updating the student. Please try again.', 'danger')
            return redirect(url_for('teacher.edit_student', student_id=student_id))
    
    return render_template('edit_student.html', student=student)


def _require_restrictive_academic_schema():
    """Fail closed for old schemas without restrictive foreign keys.

    Application checks alone cannot stop a concurrent request creating a
    dependent row between check and deletion. No migration is run here.
    """
    inspector = inspect(db.session.connection())
    required = {
        'marks': {'student_id': 'students', 'course_id': 'courses', 'subject_id': 'subjects'},
        'student_courses': {'student_id': 'students', 'course_id': 'courses'},
        'student_subjects': {'student_id': 'students', 'subject_id': 'subjects'},
        'subjects': {'course_id': 'courses'},
        'students': {'user_id': 'users'},
    }
    for table, links in required.items():
        actual = inspector.get_foreign_keys(table)
        for column, target in links.items():
            if not any(fk.get('constrained_columns') == [column] and
                       fk.get('referred_table') == target and
                       fk.get('referred_columns') == ['id'] and
                       (fk.get('options', {}).get('ondelete') or 'NO ACTION').upper()
                       in {'NO ACTION', 'RESTRICT'} for fk in actual):
                raise ValueError('Deletion disabled: academic database requires an explicit schema review.')


def _student_dependencies(student_id):
    """Protect both marks and enrollment records from implicit cascades."""
    return (Marks.query.filter_by(student_id=student_id).first() is not None or
            StudentCourse.query.filter_by(student_id=student_id).first() is not None or
            StudentSubject.query.filter_by(student_id=student_id).first() is not None)


@teacher_bp.route('/students/<int:student_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_student(student_id):
    """Delete a student"""
    student = Student.query.get_or_404(student_id)
    user = student.user
    student_name = user.name
    
    photo = student.photo_path
    if _student_dependencies(student_id):
        flash('Student has academic records or enrollments and cannot be deleted.', 'warning')
        return redirect(url_for('teacher.view_students'))
    try:
        _require_restrictive_academic_schema()
        # Bulk deletes bypass ORM cascade; existing foreign keys enforce
        # the same restriction atomically, including concurrent requests.
        Student.query.filter_by(id=student_id).delete(synchronize_session=False)
        User.query.filter_by(id=user.id).delete(synchronize_session=False)
        db.session.commit()
        delete_uploaded_file(photo)
        flash(f'Student {student_name} deleted successfully!', 'success')
    except Exception:
        db.session.rollback()
        flash('An error occurred while deleting the student. Please try again.', 'danger')
    
    return redirect(url_for('teacher.view_students'))


@teacher_bp.route('/students/<int:student_id>/promote-semester', methods=['POST'])
@login_required
@teacher_required
def promote_student_semester(student_id):
    """Promote a student to the next semester"""
    student = Student.query.get_or_404(student_id)
    
    try:
        # Check if student can be promoted
        if student.semester >= 8:
            if not student.is_graduated:
                student.is_graduated = True
                db.session.commit()
                flash(f'{student.user.name} has graduated (Semester 8 completed)!', 'success')
            else:
                flash(f'{student.user.name} has already graduated.', 'warning')
        elif student.semester < 8:
            old_semester = student.semester
            student.semester += 1
            db.session.commit()
            flash(f'{student.user.name} promoted from Semester {old_semester} to Semester {student.semester}!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while promoting the student. Please try again.', 'danger')
    
    return redirect(url_for('teacher.view_students'))


@teacher_bp.route('/approvals')
@login_required
@teacher_required
def approvals():
    """View pending student registrations for approval"""
    pending_students = User.query.filter_by(role='student', approved=False).all()
    
    return render_template('approvals.html', pending_students=pending_students)


@teacher_bp.route('/approvals/<int:user_id>/approve', methods=['POST'])
@login_required
@teacher_required
def approve_student(user_id):
    """Approve a student registration"""
    user = User.query.get_or_404(user_id)
    
    if user.role != 'student':
        flash('Invalid request.', 'danger')
        return redirect(url_for('teacher.approvals'))
    
    try:
        user.approved = True
        db.session.commit()
        flash(f'{user.name} has been approved!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    
    return redirect(url_for('teacher.approvals'))


@teacher_bp.route('/approvals/<int:user_id>/reject', methods=['POST'])
@login_required
@teacher_required
def reject_student(user_id):
    """Reject a student registration"""
    user = User.query.get_or_404(user_id)
    student = Student.query.filter_by(user_id=user_id).first()
    user_name = user.name
    
    if user.role != 'student' or user.approved:
        flash('Only pending student registrations may be rejected.', 'danger')
        return redirect(url_for('teacher.approvals'))
    if student and _student_dependencies(student.id):
        flash('Student has academic records or enrollments and cannot be rejected.', 'warning')
        return redirect(url_for('teacher.approvals'))
    photo = student.photo_path if student else None
    try:
        _require_restrictive_academic_schema()
        if student:
            Student.query.filter_by(id=student.id).delete(synchronize_session=False)
        deleted = User.query.filter_by(id=user_id, approved=False, role='student').delete(synchronize_session=False)
        if deleted != 1:
            raise ValueError('Registration is no longer pending.')
        db.session.commit()
        delete_uploaded_file(photo)
        flash(f'{user_name} has been rejected and deleted.', 'success')
    except Exception:
        db.session.rollback()
        flash('An error occurred while rejecting the student. Please try again.', 'danger')
    
    return redirect(url_for('teacher.approvals'))


@teacher_bp.route('/courses')
@login_required
@teacher_required
def view_courses():
    """View all courses"""
    courses = Course.query.all()
    return render_template('view_courses.html', courses=courses)


@teacher_bp.route('/courses/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_course():
    """Add a new course"""
    if request.method == 'POST':
        course_name = request.form.get('course_name', '').strip()
        description = request.form.get('description', '').strip()
        
        # Validation
        if not course_name:
            flash('Course name is required.', 'danger')
            return redirect(url_for('teacher.add_course'))
        
        if len(course_name) < 3:
            flash('Course name must be at least 3 characters long.', 'danger')
            return redirect(url_for('teacher.add_course'))
        
        if Course.query.filter_by(course_name=course_name).first():
            flash('A course with this name already exists.', 'danger')
            return redirect(url_for('teacher.add_course'))
        
        try:
            course = Course(course_name=course_name, description=description)
            db.session.add(course)
            db.session.commit()
            flash(f'Course {course_name} added successfully!', 'success')
            return redirect(url_for('teacher.view_courses'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while adding the course. Please try again.', 'danger')
            return redirect(url_for('teacher.add_course'))
    
    return render_template('add_course.html')


@teacher_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_course(course_id):
    """Delete a course"""
    course = Course.query.get_or_404(course_id)
    
    if (Marks.query.filter_by(course_id=course_id).first() or
            StudentCourse.query.filter_by(course_id=course_id).first() or
            Subject.query.filter_by(course_id=course_id).first()):
        flash('Course has marks, enrollments or subjects and cannot be deleted.', 'warning')
        return redirect(url_for('teacher.view_courses'))
    try:
        _require_restrictive_academic_schema()
        Course.query.filter_by(id=course_id).delete(synchronize_session=False)
        db.session.commit()
        flash('Course deleted successfully!', 'success')
    except Exception:
        db.session.rollback()
        flash('Course could not be deleted. Academic records were preserved.', 'danger')
    
    return redirect(url_for('teacher.view_courses'))


@teacher_bp.route('/courses/<int:course_id>/assign-students', methods=['GET', 'POST'])
@login_required
@teacher_required
def assign_students_to_course(course_id):
    """Assign students to a course"""
    course = Course.query.get_or_404(course_id)
    
    if request.method == 'POST':
        selected_students = request.form.getlist('student_ids')
        
        try:
            # Clear existing assignments for this course
            StudentCourse.query.filter_by(course_id=course_id).delete()
            
            # Add new student assignments
            for student_id in selected_students:
                if student_id:  # Make sure student_id is not empty
                    student = Student.query.get(int(student_id))
                    if student:
                        # Check if not already assigned
                        existing = StudentCourse.query.filter_by(
                            student_id=int(student_id),
                            course_id=course_id
                        ).first()
                        if not existing:
                            assignment = StudentCourse(
                                student_id=int(student_id),
                                course_id=course_id
                            )
                            db.session.add(assignment)
            
            db.session.commit()
            flash(f'Successfully assigned {len(selected_students)} student(s) to {course.course_name}!', 'success')
            return redirect(url_for('teacher.view_courses'))
        
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
    
    # Get all students
    all_students = Student.query.all()
    
    # Get already assigned students for this course
    assigned_students = StudentCourse.query.filter_by(course_id=course_id).all()
    assigned_student_ids = [assignment.student_id for assignment in assigned_students]
    
    return render_template('assign_students.html', 
                         course=course, 
                         students=all_students,
                         assigned_student_ids=assigned_student_ids)


@teacher_bp.route('/marks')
@login_required
@teacher_required
def view_marks():
    """View marks for all students with semester filtering"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    semester = request.args.get('semester', '', type=str)
    
    query = Marks.query.join(Student).join(User)
    
    # Apply semester filter
    if semester and semester.isdigit():
        sem_num = int(semester)
        if 1 <= sem_num <= 8:
            query = query.filter(Marks.semester == sem_num)
    
    # Apply search filter
    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (Marks.subject.ilike(f'%{search}%'))
        )
    
    # Paginate results
    pagination = query.paginate(page=page, per_page=15)
    marks = pagination.items
    
    return render_template('view_marks.html',
                         marks=marks,
                         pagination=pagination,
                         search=search,
                         current_semester=semester)


def _save_new_mark(add_endpoint, view_endpoint, success_message, default_semester=False):
    """Both forms save the same canonical mark; no alternate write path."""
    try:
        student_id = request.form.get('student_id', type=int)
        course_id = request.form.get('course_id', type=int)
        student = db.session.get(Student, student_id) if student_id else None
        if student is None:
            raise ValueError('Select an approved student.')
        semester = request.form.get('semester')
        if semester is None and default_semester:
            semester = student.semester
        marks, total_marks = validate_scores(request.form)
        subject = resolve_mark_subject(student, course_id, semester,
                                       request.form.get('subject', ''))
        ensure_marks_schema()
        if duplicate_mark(student.id, course_id, subject, subject.semester):
            raise ValueError('Marks already exist for this subject and semester. Use edit to update.')
        db.session.add(Marks(student_id=student.id, course_id=course_id,
                             subject_id=subject.id, subject=subject.subject_name,
                             semester=subject.semester, marks=marks, total_marks=total_marks))
        db.session.commit()
        flash(success_message, 'success')
        return redirect(url_for(view_endpoint))
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), 'danger')
    except IntegrityError:
        db.session.rollback()
        flash('Marks already exist or the selected enrollment is no longer valid.', 'warning')
    except Exception:
        db.session.rollback()
        flash('An error occurred while adding marks. Please try again.', 'danger')
    return redirect(url_for(add_endpoint))


def _save_edited_mark(mark, add_endpoint, view_endpoint, success_message, allow_subject_change=False):
    """Validate everything before mutating the record."""
    try:
        scores = validate_scores(request.form)
        subject_name = request.form.get('subject', '') if allow_subject_change else mark.subject
        subject = resolve_mark_subject(mark.student, mark.course_id, mark.semester, subject_name)
        ensure_marks_schema()
        if duplicate_mark(mark.student_id, mark.course_id, subject, mark.semester, exclude_id=mark.id):
            raise ValueError('Marks already exist for this subject and semester.')
        mark.subject_id = subject.id
        mark.subject = subject.subject_name
        mark.marks, mark.total_marks = scores
        db.session.commit()
        flash(success_message, 'success')
        return redirect(url_for(view_endpoint))
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), 'danger')
    except IntegrityError:
        db.session.rollback()
        flash('Marks already exist or the selected enrollment is no longer valid.', 'warning')
    except Exception:
        db.session.rollback()
        flash('An error occurred while updating marks. Please try again.', 'danger')
    return redirect(url_for(add_endpoint, mark_id=mark.id))


def _approved_students():
    return Student.query.join(User).filter(User.approved.is_(True), User.role == 'student').all()


@teacher_bp.route('/marks/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_marks():
    """Add marks for a student with semester selection."""
    if request.method == 'POST':
        return _save_new_mark('teacher.add_marks', 'teacher.view_marks', 'Marks added successfully!')
    return render_template('add_marks.html', students=_approved_students(), courses=Course.query.all())


@teacher_bp.route('/marks/<int:mark_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_marks(mark_id):
    """Edit marks for a student."""
    mark = Marks.query.get_or_404(mark_id)
    if request.method == 'POST':
        return _save_edited_mark(mark, 'teacher.edit_marks', 'teacher.view_marks',
                                 'Marks updated successfully!')
    return render_template('edit_marks.html', mark=mark)


@teacher_bp.route('/marks/<int:mark_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_marks(mark_id):
    """Delete marks"""
    mark = Marks.query.get_or_404(mark_id)
    subject_name = mark.subject
    
    try:
        db.session.delete(mark)
        db.session.commit()
        flash(f'Marks for {subject_name} deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting marks. Please try again.', 'danger')
    
    return redirect(url_for('teacher.view_marks'))


# ==================== SUBJECTS MANAGEMENT ====================

@teacher_bp.route('/subjects')
@login_required
@teacher_required
def view_subjects():
    """View all subjects organized by course"""
    courses = Course.query.all()
    return render_template('view_subjects.html', courses=courses)


@teacher_bp.route('/subjects/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_subject():
    """Add a new subject to a course"""
    if request.method == 'POST':
        subject_name = request.form.get('subject_name', '').strip()
        course_id = request.form.get('course_id', type=int)
        description = request.form.get('description', '').strip()
        try:
            semester = int(request.form.get('semester', '1'))
        except (ValueError, TypeError):
            semester = 0

        # Validation
        if not 1 <= semester <= 8:
            flash('Semester must be between 1 and 8.', 'danger')
            return redirect(url_for('teacher.add_subject'))
        if not subject_name or not course_id:
            flash('Subject name and course are required.', 'danger')
            return redirect(url_for('teacher.add_subject'))
        
        # Check if course exists
        course = Course.query.get_or_404(course_id)
        
        # Check for duplicate subject in course
        existing = next((item for item in Subject.query.filter_by(course_id=course_id, semester=semester)
                         if item.subject_name.strip().casefold() == subject_name.casefold()), None)
        if existing:
            flash(f'Subject "{subject_name}" already exists in {course.course_name}.', 'warning')
            return redirect(url_for('teacher.add_subject'))
        
        try:
            subject = Subject(
                subject_name=subject_name,
                course_id=course_id,
                semester=semester,
                description=description
            )
            db.session.add(subject)
            db.session.commit()
            flash(f'Subject "{subject_name}" added successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while adding subject. Please try again.', 'danger')
        
        return redirect(url_for('teacher.view_subjects'))
    
    courses = Course.query.all()
    return render_template('add_subject.html', courses=courses)


@teacher_bp.route('/subjects/<int:subject_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_subject(subject_id):
    """Delete a subject"""
    subject = Subject.query.get_or_404(subject_id)
    subject_name = subject.subject_name
    
    if (Marks.query.filter_by(subject_id=subject_id).first() or
            StudentSubject.query.filter_by(subject_id=subject_id).first()):
        flash('Subject has marks or enrollments and cannot be deleted.', 'warning')
        return redirect(url_for('teacher.view_subjects'))
    try:
        _require_restrictive_academic_schema()
        Subject.query.filter_by(id=subject_id).delete(synchronize_session=False)
        db.session.commit()
        flash(f'Subject "{subject_name}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting subject. Please try again.', 'danger')
    
    return redirect(url_for('teacher.view_subjects'))


# ==================== RESULTS MANAGEMENT ====================

@teacher_bp.route('/results')
@login_required
@teacher_required
def view_results():
    """View all student results/marks"""
    page = request.args.get('page', 1, type=int)
    search = request.form.get('search', '').strip() if request.method == 'POST' else request.args.get('search', '').strip()
    
    query = Marks.query.join(Student).join(User)
    
    # Apply search filter
    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (Marks.subject.ilike(f'%{search}%'))
        )
    
    # Paginate results
    pagination = query.order_by(Marks.created_at.desc()).paginate(page=page, per_page=10)
    marks = pagination.items
    
    return render_template('view_results.html',
                         marks=marks,
                         pagination=pagination,
                         search=search)


@teacher_bp.route('/results/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_results():
    """Teacher adds marks/results for a student."""
    if request.method == 'POST':
        return _save_new_mark('teacher.add_results', 'teacher.view_results',
                              'Result added successfully!', default_semester=True)
    return render_template('add_results.html', students=_approved_students(), courses=Course.query.all())


@teacher_bp.route('/results/<int:mark_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_results(mark_id):
    """Edit existing marks/results."""
    mark = Marks.query.get_or_404(mark_id)
    if request.method == 'POST':
        return _save_edited_mark(mark, 'teacher.edit_results', 'teacher.view_results',
                                 'Result updated successfully!', allow_subject_change=True)
    return render_template('edit_results.html', mark=mark)


@teacher_bp.route('/results/<int:mark_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_results(mark_id):
    """Delete marks/results"""
    mark = Marks.query.get_or_404(mark_id)
    
    try:
        db.session.delete(mark)
        db.session.commit()
        flash('Result deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting result. Please try again.', 'danger')
    
    return redirect(url_for('teacher.view_results'))


# Note: allowed_file function is now in utils.py
