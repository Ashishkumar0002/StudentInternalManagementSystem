"""
Teacher Routes
Handles all teacher operations: student management, approvals, courses, and marks
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, User, Student, Course, Marks, Subject, StudentSubject, StudentCourse
from datetime import datetime
from functools import wraps
import os
from utils import (
    allowed_file, save_uploaded_file, delete_uploaded_file,
    validate_phone, UPLOAD_FOLDER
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
        
        except Exception as e:
            db.session.rollback()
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
        
        try:
            student.dob = datetime.strptime(dob, '%Y-%m-%d').date()
            
            # Handle photo upload
            if 'photo' in request.files:
                photo_file = request.files['photo']
                if photo_file and photo_file.filename != '':
                    # Delete old photo if not default
                    if student.photo_path != 'default.jpg':
                        delete_uploaded_file(student.photo_path)
                    
                    # Save new photo
                    new_photo = save_uploaded_file(photo_file, student.id, prefix='student')
                    student.photo_path = new_photo
            
            db.session.commit()
            flash(f'Student {student.user.name} updated successfully!', 'success')
            return redirect(url_for('teacher.view_students'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating the student. Please try again.', 'danger')
            return redirect(url_for('teacher.edit_student', student_id=student_id))
    
    return render_template('edit_student.html', student=student)


@teacher_bp.route('/students/<int:student_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_student(student_id):
    """Delete a student"""
    student = Student.query.get_or_404(student_id)
    user = student.user
    student_name = user.name
    
    try:
        # Delete photo if not default
        if student.photo_path != 'default.jpg':
            delete_uploaded_file(student.photo_path)
        
        # Delete related marks
        Marks.query.filter_by(student_id=student_id).delete()
        
        # Delete student and user
        db.session.delete(student)
        db.session.delete(user)
        db.session.commit()
        
        flash(f'Student {student_name} deleted successfully!', 'success')
    except Exception as e:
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
    
    if user.role != 'student':
        flash('Invalid request.', 'danger')
        return redirect(url_for('teacher.approvals'))
    
    try:
        # Delete student profile and photo
        if student:
            if student.photo_path != 'default.jpg':
                delete_uploaded_file(student.photo_path)
            db.session.delete(student)
        
        # Delete user
        db.session.delete(user)
        db.session.commit()
        flash(f'{user_name} has been rejected and deleted.', 'success')
    except Exception as e:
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
    
    try:
        # Delete all marks associated with this course
        Marks.query.filter_by(course_id=course_id).delete()
        
        # Delete course
        db.session.delete(course)
        db.session.commit()
        flash('Course deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    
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


@teacher_bp.route('/marks/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_marks():
    """Add marks for a student with semester selection"""
    if request.method == 'POST':
        student_id = request.form.get('student_id', type=int)
        course_id = request.form.get('course_id', type=int)
        subject = request.form.get('subject', '').strip()
        marks = request.form.get('marks', type=float)
        total_marks = request.form.get('total_marks', type=float, default=100.0)
        semester_str = request.form.get('semester', '')
        
        # Validation
        errors = []
        
        if not all([student_id, course_id, subject, marks is not None, semester_str]):
            errors.append('All fields are required.')
        
        if marks is not None and (marks < 0 or marks > total_marks):
            errors.append(f'Marks must be between 0 and {total_marks}.')
        
        if subject and len(subject) < 3:
            errors.append('Subject name must be at least 3 characters long.')
        
        # Validate semester
        try:
            semester = int(semester_str)
            if semester < 1 or semester > 8:
                errors.append('Semester must be between 1 and 8.')
        except (ValueError, TypeError):
            errors.append('Invalid semester value.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('teacher.add_marks'))
        
        student = Student.query.get_or_404(student_id)
        course = Course.query.get_or_404(course_id)
        
        try:
            # Check if marks already exist for this subject in this semester
            existing_marks = Marks.query.filter_by(
                student_id=student_id,
                course_id=course_id,
                subject=subject,
                semester=semester
            ).first()
            
            if existing_marks:
                flash('Marks already exist for this subject in this semester. Use edit to update.', 'warning')
                return redirect(url_for('teacher.add_marks'))
            
            mark = Marks(
                student_id=student_id,
                course_id=course_id,
                subject=subject,
                marks=marks,
                total_marks=total_marks,
                semester=semester
            )
            db.session.add(mark)
            db.session.commit()
            
            flash(f'Marks added successfully for Semester {semester}!', 'success')
            return redirect(url_for('teacher.view_marks'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while adding marks. Please try again.', 'danger')
            return redirect(url_for('teacher.add_marks'))
    
    # Get data for dropdown menus
    students = Student.query.join(User).filter(User.approved == True).all()
    courses = Course.query.all()
    
    return render_template('add_marks.html', students=students, courses=courses)


@teacher_bp.route('/marks/<int:mark_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_marks(mark_id):
    """Edit marks for a student"""
    mark = Marks.query.get_or_404(mark_id)
    
    if request.method == 'POST':
        new_marks = request.form.get('marks', type=float)
        total_marks = request.form.get('total_marks', type=float, default=100.0)
        
        # Validation
        errors = []
        
        if new_marks is None:
            errors.append('Marks are required.')
        
        if new_marks is not None and (new_marks < 0 or new_marks > total_marks):
            errors.append(f'Marks must be between 0 and {total_marks}.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('teacher.edit_marks', mark_id=mark_id))
        
        try:
            mark.marks = new_marks
            mark.total_marks = total_marks
            db.session.commit()
            flash('Marks updated successfully!', 'success')
            return redirect(url_for('teacher.view_marks'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating marks. Please try again.', 'danger')
            return redirect(url_for('teacher.edit_marks', mark_id=mark_id))
    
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
        
        # Validation
        if not subject_name or not course_id:
            flash('Subject name and course are required.', 'danger')
            return redirect(url_for('teacher.add_subject'))
        
        # Check if course exists
        course = Course.query.get_or_404(course_id)
        
        # Check for duplicate subject in course
        existing = Subject.query.filter_by(subject_name=subject_name, course_id=course_id).first()
        if existing:
            flash(f'Subject "{subject_name}" already exists in {course.course_name}.', 'warning')
            return redirect(url_for('teacher.add_subject'))
        
        try:
            subject = Subject(
                subject_name=subject_name,
                course_id=course_id,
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
    
    try:
        db.session.delete(subject)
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
    """Teacher adds marks/results for a student"""
    if request.method == 'POST':
        student_id = request.form.get('student_id', type=int)
        course_id = request.form.get('course_id', type=int)
        subject = request.form.get('subject', '').strip()
        marks = request.form.get('marks', type=float)
        total_marks = request.form.get('total_marks', type=float, default=100)
        
        # Validation
        errors = []
        if not student_id or not course_id or not subject or marks is None:
            errors.append('All fields are required.')
        if marks < 0 or total_marks <= 0:
            errors.append('Marks must be valid positive numbers.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('teacher.add_results'))
        
        try:
            mark = Marks(
                student_id=student_id,
                course_id=course_id,
                subject=subject,
                marks=marks,
                total_marks=total_marks
            )
            db.session.add(mark)
            db.session.commit()
            flash('Result added successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while adding result. Please try again.', 'danger')
        
        return redirect(url_for('teacher.view_results'))
    
    students = Student.query.all()
    courses = Course.query.all()
    return render_template('add_results.html', students=students, courses=courses)


@teacher_bp.route('/results/<int:mark_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_results(mark_id):
    """Edit existing marks/results"""
    mark = Marks.query.get_or_404(mark_id)
    
    if request.method == 'POST':
        mark.subject = request.form.get('subject', '').strip()
        mark.marks = float(request.form.get('marks', 0))
        mark.total_marks = float(request.form.get('total_marks', 100))
        mark.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            flash('Result updated successfully!', 'success')
            return redirect(url_for('teacher.view_results'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating result. Please try again.', 'danger')
    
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
