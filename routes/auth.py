"""
Authentication Routes
Handles login, logout, registration, and password management
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Student
from datetime import datetime
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from auth_limit import allow_attempt

# Match the hashing work performed for real accounts, without using account data.
_DUMMY_HASH = generate_password_hash('dummy-hash-only')
_LOGIN_ERROR = 'Invalid credentials or account unavailable.'
_REGISTRATION_MSG = 'If eligible, your registration is pending teacher approval. Please check back later.'
from utils import (
    save_uploaded_file, delete_uploaded_file, validate_email,
    validate_phone, validate_password
)

# Create blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    Login page for both teachers and students
    Validates credentials and redirects to appropriate dashboard
    """
    if current_user.is_authenticated:
        # If already logged in, redirect to home
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        if not allow_attempt('login'):
            return 'Too many attempts. Try again later.', 429, {'Retry-After': '300'}
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'student')  # 'teacher' or 'student'
        
        # Validation
        if not email or not password:
            flash('Email and password are required.', 'danger')
            return redirect(url_for('auth.login'))
        
        if not validate_email(email):
            flash('Please enter a valid email address.', 'danger')
            return redirect(url_for('auth.login'))
        
        # Identical visible failures for unknown, incorrect-role, wrong-password and pending accounts.
        user = User.query.filter_by(email=email, role=role).first()
        valid = user.check_password(password) if user else check_password_hash(_DUMMY_HASH, password)
        if not valid or not user or not user.approved:
            flash(_LOGIN_ERROR, 'danger')
            return redirect(url_for('auth.login'))

        # Login successful
        login_user(user)
        flash(f'Welcome back, {user.name}!', 'success')
        
        # Redirect to appropriate dashboard
        if user.is_teacher():
            return redirect(url_for('teacher.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))
    
    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    Student registration page
    Students register here and their accounts are pending teacher approval
    """
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        if not allow_attempt('register'):
            return 'Too many attempts. Try again later.', 429, {'Retry-After': '300'}
        # Get form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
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
        
        if name and len(name) < 3:
            errors.append('Full name must be at least 3 characters long.')
        
        if email and not validate_email(email):
            errors.append('Please enter a valid email address.')
        
        is_valid, pwd_error = validate_password(password)
        if password and not is_valid:
            errors.append(pwd_error)
        
        if password != confirm_password:
            errors.append('Passwords do not match.')
        
        if phone and not validate_phone(phone):
            errors.append('Phone number must be 10-15 digits.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash(_REGISTRATION_MSG, 'success')
            return redirect(url_for('auth.login'))

        photo_filename = 'default.jpg'
        try:
            # Create new user (not approved by default)
            user = User(
                name=name,
                email=email,
                role='student',
                approved=False  # Student accounts need teacher approval
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()  # Get user ID without committing
            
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
                semester=semester  # Add semester assignment
            )
            db.session.add(student)
            db.session.commit()
            
            flash(_REGISTRATION_MSG, 'success')
            return redirect(url_for('auth.login'))
        
        except IntegrityError:
            db.session.rollback()
            delete_uploaded_file(photo_filename)
            # A concurrent registration might have won the unique-email constraint.
            if User.query.filter_by(email=email).first():
                flash(_REGISTRATION_MSG, 'success')
                return redirect(url_for('auth.login'))
            flash('An error occurred during registration. Please try again later.', 'danger')
            return redirect(url_for('auth.register'))
        except ValueError as exc:
            db.session.rollback()
            delete_uploaded_file(photo_filename)
            flash(str(exc), 'danger')
            return redirect(url_for('auth.register'))
        except Exception:
            db.session.rollback()
            delete_uploaded_file(photo_filename)
            flash('An error occurred during registration. Please try again later.', 'danger')
            return redirect(url_for('auth.register'))
    
    return render_template('register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Logout the current user"""
    username = current_user.name
    logout_user()
    flash(f'You have been logged out. Goodbye, {username}!', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """
    Change password for logged-in user
    Works for both teachers and students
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
            return redirect(url_for('auth.change_password'))
        
        try:
            # Update password
            current_user.set_password(new_password)
            db.session.commit()
            flash('Password changed successfully!', 'success')
            return redirect(url_for('home'))
        
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while changing password. Please try again.', 'danger')
            return redirect(url_for('auth.change_password'))
    
    return render_template('change_password.html')
