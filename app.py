"""
Student Management System - Main Flask Application
A beginner-friendly but professional student management system with authentication,
role-based access control, and complete CRUD operations.
"""

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime
import os

# Import database models
from models import db, User, Student, Course, Marks

# Configuration
class Config:
    """Application configuration"""
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///database.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-please-change-in-production')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'static/uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}


def allowed_file(filename):
    """Check if uploaded file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def create_app():
    """
    Application factory function
    Creates and configures the Flask application
    """
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize extensions
    db.init_app(app)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'  # Redirect to login if not authenticated
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        """Load user from database using user ID"""
        return User.query.get(int(user_id))
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Register blueprints (modular route organization)
    from routes.auth import auth_bp
    from routes.teacher import teacher_bp
    from routes.student import student_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(student_bp)
    
    # Home route - redirects based on user role
    @app.route('/')
    def home():
        """Home page - landing page or redirects to appropriate dashboard"""
        if current_user.is_authenticated:
            if current_user.is_teacher():
                return redirect(url_for('teacher.dashboard'))
            else:
                return redirect(url_for('student.dashboard'))
        return render_template('landing.html')
    
    # Landing page route
    @app.route('/landing')
    def landing():
        """Landing page with overview of the system"""
        return render_template('landing.html')
    
    # About page route
    @app.route('/about')
    def about():
        """About page with company information"""
        return render_template('about.html')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors"""
        return render_template('404.html'), 404
    
    @app.errorhandler(403)
    def forbidden(error):
        """Handle 403 errors"""
        flash('You do not have permission to access this page.', 'danger')
        return redirect(url_for('home')), 403
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors"""
        db.session.rollback()
        flash('An internal error occurred. Please try again later.', 'danger')
        return render_template('500.html'), 500
    
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
