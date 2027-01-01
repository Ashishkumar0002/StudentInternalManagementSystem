"""Shared validation for Marks and Results (the same database table)."""

import math

from sqlalchemy import inspect
from models import db, Marks, StudentCourse, StudentSubject, Subject


MARK_KEY = {'student_id', 'course_id', 'subject_id', 'semester'}


def require_semester(form):
    """Require one explicit semester choice from the teacher's form."""
    values = form.getlist('semester')
    if len(values) != 1 or values[0] not in tuple(str(i) for i in range(1, 9)):
        raise ValueError('Select a semester between 1 and 8.')
    return int(values[0])


def validate_scores(form):
    """Blank/malformed/non-finite values are errors; only an omitted max defaults to 100."""
    try:
        marks = float(form.get('marks', ''))
        total = float(form.get('total_marks', '100'))
    except (TypeError, ValueError, OverflowError):
        raise ValueError('Enter numeric marks and total marks.') from None
    if not math.isfinite(marks) or not math.isfinite(total) or total <= 0:
        raise ValueError('Marks must be finite and total marks must be greater than zero.')
    if not 0 <= marks <= total:
        raise ValueError('Marks must be between zero and total marks.')
    return marks, total


def resolve_mark_subject(student, course_id, semester, name):
    """Resolve a unique subject within an approved student's enrolled course and semester.

    The existing course assignment UI enrolls students in the course's subjects.
    If explicit StudentSubject assignments exist for this student/course/semester,
    they narrow the allowed subject set. Historical semesters remain editable.
    """
    if not student or not student.user.approved or student.user.role != 'student':
        raise ValueError('Select an approved student.')
    try:
        semester = int(semester)
    except (TypeError, ValueError, OverflowError):
        raise ValueError('Select a valid semester.') from None
    if not 1 <= semester <= 8 or semester > student.semester:
        raise ValueError('Semester must be between 1 and the student’s current semester.')
    if not course_id or not StudentCourse.query.filter_by(student_id=student.id, course_id=course_id).first():
        raise ValueError('Student is not enrolled in the selected course.')
    name = (name or '').strip().casefold()
    if not name:
        raise ValueError('Subject is required.')
    candidates = Subject.query.filter_by(course_id=course_id, semester=semester).all()
    matches = [item for item in candidates if item.subject_name.strip().casefold() == name]
    if len(matches) != 1:
        raise ValueError('Select a unique subject from the enrolled course and semester.')
    subject = matches[0]
    assigned = StudentSubject.query.join(Subject).filter(
        StudentSubject.student_id == student.id,
        Subject.course_id == course_id,
        Subject.semester == semester,
    ).all()
    if assigned and subject.id not in {item.subject_id for item in assigned}:
        raise ValueError('Student is not enrolled in the selected subject.')
    return subject


def ensure_marks_schema():
    """create_all does not upgrade existing tables; refuse unprotected writes."""
    inspector = inspect(db.session.connection())
    constraints = inspector.get_unique_constraints('marks')
    indexes = inspector.get_indexes('marks')
    has_constraint = any(set(item.get('column_names') or []) == MARK_KEY for item in constraints)
    has_index = any(item.get('unique') and set(item.get('column_names') or []) == MARK_KEY
                    and not any(key.endswith('_where') for key in (item.get('dialect_options') or {}))
                    for item in indexes)
    if not (has_constraint or has_index) or Marks.query.filter(Marks.subject_id.is_(None)).first():
        raise ValueError('Marks database needs its one-time schema migration. See MARKS_MIGRATION.md.')


def duplicate_mark(student_id, course_id, subject, semester, exclude_id=None):
    query = Marks.query.filter_by(student_id=student_id, course_id=course_id,
                                  subject_id=subject.id, semester=semester)
    if exclude_id is not None:
        query = query.filter(Marks.id != exclude_id)
    return query.first() is not None
