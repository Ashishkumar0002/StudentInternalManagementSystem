"""
Semester Utilities Module
Provides constants, validators, and helper functions for semester-based operations
"""

# Semester Constants
SEMESTER_MIN = 1
SEMESTER_MAX = 8
TOTAL_SEMESTERS = 8

# Semester Display Names
SEMESTER_CHOICES = [
    (i, f'Semester {i}') for i in range(SEMESTER_MIN, SEMESTER_MAX + 1)
]

SEMESTER_CHOICES_DICT = {
    i: f'Semester {i}' for i in range(SEMESTER_MIN, SEMESTER_MAX + 1)
}


def is_valid_semester(semester):
    """
    Validate if semester is within valid range (1-8)
    
    Args:
        semester: Semester number (int or str)
    
    Returns:
        bool: True if valid, False otherwise
    """
    try:
        sem = int(semester)
        return SEMESTER_MIN <= sem <= SEMESTER_MAX
    except (ValueError, TypeError):
        return False


def get_semester_display(semester):
    """
    Get display name for semester
    
    Args:
        semester: Semester number (1-8)
    
    Returns:
        str: Display name (e.g., "Semester 1")
    """
    if is_valid_semester(semester):
        return SEMESTER_CHOICES_DICT.get(int(semester), "Invalid")
    return "Invalid Semester"


def get_next_semester(current_semester):
    """
    Get next semester or None if already at max
    
    Args:
        current_semester: Current semester number
    
    Returns:
        int or None: Next semester number, or None if at max
    """
    try:
        sem = int(current_semester)
        if sem < SEMESTER_MAX:
            return sem + 1
        return None
    except (ValueError, TypeError):
        return None


def can_promote(current_semester):
    """
    Check if student can be promoted to next semester
    
    Args:
        current_semester: Current semester number
    
    Returns:
        bool: True if can promote, False if at final semester
    """
    return get_next_semester(current_semester) is not None


def get_semester_range():
    """
    Get list of all valid semesters
    
    Returns:
        list: List of integers from 1 to 8
    """
    return list(range(SEMESTER_MIN, SEMESTER_MAX + 1))
