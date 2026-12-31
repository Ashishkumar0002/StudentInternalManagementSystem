"""Utility functions for Student Management System."""
import io
import os
import re
import uuid
import warnings
from pathlib import Path

from flask import current_app
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
PHOTO_MAX_BYTES = 5 * 1024 * 1024
PHOTO_MAX_SIDE = 4096
PHOTO_MAX_PIXELS = 12_000_000
PHOTO_NAME = re.compile(r'[a-f0-9]{32}\.jpg\Z')


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def private_photo_folder():
    """Resolve private storage and refuse configurations that expose photos."""
    folder = Path(current_app.config.get('PRIVATE_PHOTO_FOLDER') or
                  Path(current_app.instance_path) / 'student_photos').resolve()
    static = Path(current_app.static_folder).resolve()
    if folder == static or static in folder.parents or folder in static.parents:
        raise RuntimeError('Private photo storage must be outside the static directory.')
    return folder


def private_photo_path(filename):
    """Never resolve arbitrary names from a request or legacy database row."""
    if not isinstance(filename, str) or not PHOTO_NAME.fullmatch(filename):
        return None
    path = private_photo_folder() / filename
    # No symlink traversal; uploads are exclusively created by this utility.
    if path.is_symlink():
        return None
    return path


def save_uploaded_file(file, entity_id=None, prefix=''):
    """Decode, bound, and re-encode a raster upload without original metadata."""
    if not file or not file.filename:
        return 'default.jpg'
    if not allowed_file(file.filename):
        raise ValueError('Please upload a JPEG, PNG or GIF photo.')
    payload = file.stream.read(PHOTO_MAX_BYTES + 1)
    if not payload or len(payload) > PHOTO_MAX_BYTES:
        raise ValueError('Photo must be non-empty and no larger than 5 MB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(payload)) as source:
                if (source.format not in {'JPEG', 'PNG', 'GIF'} or
                        source.width > PHOTO_MAX_SIDE or source.height > PHOTO_MAX_SIDE or
                        source.width * source.height > PHOTO_MAX_PIXELS):
                    raise ValueError('Unsupported photo format or dimensions.')
                source.verify()
            # Verify compressed input, reopen and fully decode before storage.
            with Image.open(io.BytesIO(payload)) as source:
                source.seek(0)
                decoded = source.convert('RGBA')
                clean = Image.new('RGB', decoded.size, 'white')
                clean.paste(decoded, mask=decoded.getchannel('A'))
                encoded = io.BytesIO()
                clean.save(encoded, format='JPEG', quality=85)
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ValueError('Invalid or unsafe photo.') from exc
    if encoded.tell() > PHOTO_MAX_BYTES:
        raise ValueError('Processed photo is too large.')
    folder = private_photo_folder()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    filename = uuid.uuid4().hex + '.jpg'
    destination = folder / filename
    created = False
    try:
        with destination.open('xb') as output:
            created = True
            output.write(encoded.getvalue())
    except OSError:
        # A failed write must not leave a partial file. Do not remove collisions.
        if created:
            delete_uploaded_file(filename)
        raise
    return filename


def delete_uploaded_file(filename):
    """Delete only a new private photo, never a legacy or arbitrary path."""
    try:
        path = private_photo_path(filename)
        if path is None:
            return False
        path.unlink()
        return True
    except FileNotFoundError:
        return False
    except (OSError, RuntimeError):
        current_app.logger.warning('Private photo cleanup failed.')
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
