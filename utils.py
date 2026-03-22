"""
Utility Functions for Student Management System
Consolidates common functions used across routes
"""

import os
from werkzeug.utils import secure_filename
from datetime import datetime


# Configuration
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
UPLOAD_FOLDER = 'static/uploads'


def allowed_file(filename):
    """
    Check if uploaded file has allowed extension
    
    Args:
        filename (str): Name of the file to check
        
    Returns:
        bool: True if file extension is allowed, False otherwise
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_file(file, entity_id, prefix=''):
    """
    Save an uploaded file to the server with a unique name
    
    Args:
        file: File object from request.files
        entity_id (int): ID of the entity (student ID, user ID, etc.)
        prefix (str): Optional prefix for the filename
        
    Returns:
        str: Filename if successful, 'default.jpg' if failed or no file
    """
    if not file or file.filename == '':
        return 'default.jpg'
    
    if not allowed_file(file.filename):
        return 'default.jpg'
    
    try:
        # Create filename with timestamp to ensure uniqueness
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = secure_filename(f"{prefix}_{entity_id}_{timestamp}_{file.filename}")
        
        # Ensure upload folder exists
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        
        # Save file
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        return filename
    except Exception as e:
        print(f"Error saving file: {str(e)}")
        return 'default.jpg'


def delete_uploaded_file(filename):
    """
    Delete an uploaded file from the server
    
    Args:
        filename (str): Name of the file to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    if not filename or filename == 'default.jpg':
        return False
    
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
    except Exception as e:
        print(f"Error deleting file: {str(e)}")
    
    return False


def validate_email(email):
    """
    Basic email validation
    
    Args:
        email (str): Email to validate
        
    Returns:
        bool: True if email format is valid
    """
    return '@' in email and '.' in email.split('@')[1]


def validate_phone(phone):
    """
    Validate phone number (10-15 digits)
    
    Args:
        phone (str): Phone number to validate
        
    Returns:
        bool: True if phone is valid
    """
    phone_digits = ''.join(filter(str.isdigit, phone))
    return 10 <= len(phone_digits) <= 15


def validate_password(password):
    """
    Validate password strength
    
    Args:
        password (str): Password to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if len(password) < 6:
        return False, 'Password must be at least 6 characters long.'
    
    # Optional: Add more security requirements
    # if not any(c.isupper() for c in password):
    #     return False, 'Password must contain at least one uppercase letter.'
    # if not any(c.isdigit() for c in password):
    #     return False, 'Password must contain at least one digit.'
    
    return True, None


def format_date(date_obj):
    """
    Format a date object to readable string
    
    Args:
        date_obj: Date object to format
        
    Returns:
        str: Formatted date string
    """
    if not date_obj:
        return 'N/A'
    return date_obj.strftime('%d %B %Y')


def calculate_percentage(obtained, total):
    """
    Calculate percentage safely
    
    Args:
        obtained (float): Obtained marks
        total (float): Total marks
        
    Returns:
        float: Calculated percentage
    """
    if total == 0:
        return 0.0
    return round((obtained / total) * 100, 2)
