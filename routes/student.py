"""
Student Routes
Handles student dashboard, profile, marks viewing, and password management
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, User, Student, Marks
from utils import validate_phone, validate_password
from functools import wraps

# Create blueprint
student_bp = Blueprint('student', __name__, url_prefix='/student')


def student_required(f):
    """Decorator to ensure only students can access the route"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_student():
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    """
    Student Dashboard
    Shows profile summary, current semester, marks, and result status
    """
    # Get student profile
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    
    # Get marks for current semester
    current_marks = Marks.query.filter_by(student_id=student.id, semester=student.semester).all()
    
    # Get all marks for overall statistics
    all_marks = Marks.query.filter_by(student_id=student.id).all()
    
    # Current semester statistics
    current_total_subjects = len(current_marks)
    current_marks_obtained = sum([m.marks for m in current_marks]) if current_marks else 0
    current_marks_possible = sum([m.total_marks for m in current_marks]) if current_marks else 0
    current_percentage = (current_marks_obtained / current_marks_possible * 100) if current_marks_possible > 0 else 0
    
    # Overall statistics
    total_subjects = len(all_marks)
    total_marks_obtained = sum([m.marks for m in all_marks]) if all_marks else 0
    total_marks_possible = sum([m.total_marks for m in all_marks]) if all_marks else 0
    overall_percentage = (total_marks_obtained / total_marks_possible * 100) if total_marks_possible > 0 else 0
    
    # Get unique courses
    courses = set([m.course.course_name for m in current_marks])
    
    # Count pass/fail for current semester
    passed = len([m for m in current_marks if m.get_status() == 'Pass'])
    failed = len([m for m in current_marks if m.get_status() == 'Fail'])
    
    # Semester-wise marks summary
    semester_data = {}
    for sem in range(1, student.semester + 1):
        sem_marks = [m for m in all_marks if m.semester == sem]
        if sem_marks:
            sem_obtained = sum([m.marks for m in sem_marks])
            sem_total = sum([m.total_marks for m in sem_marks])
            sem_percentage = (sem_obtained / sem_total * 100) if sem_total > 0 else 0
            semester_data[sem] = {
                'marks': sem_obtained,
                'total': sem_total,
                'percentage': round(sem_percentage, 2),
                'status': 'Pass' if sem_percentage >= 40 else 'Fail'
            }
    
    return render_template('student_dashboard.html',
                         student=student,
                         marks=current_marks,
                         all_marks=all_marks,
                         current_total_subjects=current_total_subjects,
                         current_marks_obtained=current_marks_obtained,
                         current_marks_possible=current_marks_possible,
                         current_percentage=round(current_percentage, 2),
                         total_subjects=total_subjects,
                         total_marks_obtained=total_marks_obtained,
                         total_marks_possible=total_marks_possible,
                         overall_percentage=round(overall_percentage, 2),
                         courses=courses,
                         passed=passed,
                         failed=failed,
                         semester_data=semester_data)


@student_bp.route('/profile')
@login_required
@student_required
def profile():
    """View and edit student profile"""
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    
    return render_template('student_profile.html', student=student)


@student_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
@student_required
def edit_profile():
    """Edit student profile"""
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        
        current_user.name = name
        student.phone = phone
        student.address = address
        
        # Validation
        errors = []
        
        if not all([name, phone, address]):
            errors.append('All fields are required.')
        
        if name and len(name) < 3:
            errors.append('Name must be at least 3 characters long.')
        
        if not validate_phone(phone):
            errors.append('Phone number must be 10-15 digits.')
        
        if address and len(address) < 5:
            errors.append('Address must be at least 5 characters long.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('student.edit_profile'))
        
        try:
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('student.profile'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating your profile. Please try again.', 'danger')
            return redirect(url_for('student.edit_profile'))
    
    return render_template('edit_profile.html', student=student)


@student_bp.route('/marks')
@login_required
@student_required
def view_marks():
    """
    View all marks and results with semester filtering
    Shows detailed view with percentage and status organized by semester
    """
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    semester = request.args.get('semester', '', type=str)
    
    # Get marks, optionally filtered by semester
    query = Marks.query.filter_by(student_id=student.id)
    
    if semester and semester.isdigit():
        sem_num = int(semester)
        if 1 <= sem_num <= 8:
            query = query.filter_by(semester=sem_num)
    
    marks = query.all()
    
    # Group marks by course
    marks_by_course = {}
    for mark in marks:
        course_name = mark.course.course_name
        if course_name not in marks_by_course:
            marks_by_course[course_name] = []
        marks_by_course[course_name].append(mark)
    
    return render_template('student_marks.html',
                         student=student,
                         marks=marks,
                         marks_by_course=marks_by_course,
                         current_semester=semester)


@student_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
@student_required
def change_password():
    """
    Change password for student
    Same route available in auth blueprint but accessible from student dashboard
    """
    if request.method == 'POST':
        current_password = request.form.get('current_password', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        # Validation
        errors = []
        
        if not current_password or not new_password or not confirm_password:
            errors.append('All fields are required.')
        
        # Verify current password
        if current_password and not current_user.check_password(current_password):
            errors.append('Current password is incorrect.')
        
        is_valid, pwd_error = validate_password(new_password)
        if new_password and not is_valid:
            errors.append(pwd_error)
        
        if new_password != confirm_password:
            errors.append('Passwords do not match.')
        
        if current_password == new_password:
            errors.append('New password must be different from current password.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('student.change_password'))
        
        try:
            # Update password
            current_user.set_password(new_password)
            db.session.commit()
            flash('Password changed successfully!', 'success')
            return redirect(url_for('student.dashboard'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while changing password. Please try again.', 'danger')
            return redirect(url_for('student.change_password'))
    
    return render_template('change_password.html')


# ==================== RESULTS VIEW ====================

@student_bp.route('/results')
@login_required
@student_required
def view_results():
    """
    Student Views Their Results
    Display marks obtained, percentage, and pass/fail status
    """
    # Get student profile
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    
    # Get all marks/results for this student
    results = Marks.query.filter_by(student_id=student.id).all()
    
    # Calculate overall statistics
    total_results = len(results)
    passed = sum(1 for r in results if r.get_status() == 'Pass')
    failed = sum(1 for r in results if r.get_status() == 'Fail')
    
    if total_results > 0:
        overall_percentage = sum([r.get_percentage() for r in results]) / total_results
    else:
        overall_percentage = 0
    
    # Group results by course
    results_by_course = {}
    for result in results:
        course_name = result.course.course_name
        if course_name not in results_by_course:
            results_by_course[course_name] = []
        results_by_course[course_name].append(result)
    
    return render_template('student_results.html',
                         results=results,
                         results_by_course=results_by_course,
                         total_results=total_results,
                         passed=passed,
                         failed=failed,
                         overall_percentage=round(overall_percentage, 2))
