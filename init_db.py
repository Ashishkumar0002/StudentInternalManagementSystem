"""
Database Initialization Script
Creates sample data for testing the application
Run this script after setting up the database to populate it with demo data
"""

import sys
from app import create_app
from models import db, User, Student, Course, Marks
from datetime import datetime, timedelta

def init_database():
    """Initialize database with sample data"""
    app = create_app()
    
    with app.app_context():
        # Clear existing data
        print("Clearing existing data...")
        db.drop_all()
        
        # Create tables
        print("Creating database tables...")
        db.create_all()
        
        # Create teacher account
        print("Creating teacher account...")
        teacher = User(
            name="Mr. John Smith",
            email="teacher@example.com",
            role="teacher",
            approved=True
        )
        teacher.set_password("password123")
        db.session.add(teacher)
        db.session.flush()
        
        # Create sample students
        print("Creating sample students...")
        students_data = [
            {
                "name": "Alice Johnson",
                "email": "alice@example.com",
                "father_name": "Robert Johnson",
                "phone": "9876543210",
                "address": "123 Main Street, New York, NY",
                "gender": "Female",
                "dob": datetime(2005, 3, 15).date()
            },
            {
                "name": "Bob Wilson",
                "email": "bob@example.com",
                "father_name": "Michael Wilson",
                "phone": "9876543211",
                "address": "456 Oak Avenue, Boston, MA",
                "gender": "Male",
                "dob": datetime(2005, 7, 22).date()
            },
            {
                "name": "Carol Davis",
                "email": "carol@example.com",
                "father_name": "David Davis",
                "phone": "9876543212",
                "address": "789 Pine Road, Chicago, IL",
                "gender": "Female",
                "dob": datetime(2005, 11, 8).date()
            },
            {
                "name": "David Miller",
                "email": "david@example.com",
                "father_name": "James Miller",
                "phone": "9876543213",
                "address": "321 Elm Street, Houston, TX",
                "gender": "Male",
                "dob": datetime(2005, 5, 30).date()
            },
            {
                "name": "Emma Brown",
                "email": "emma@example.com",
                "father_name": "Thomas Brown",
                "phone": "9876543214",
                "address": "654 Maple Drive, Phoenix, AZ",
                "gender": "Female",
                "dob": datetime(2005, 9, 12).date()
            },
        ]
        
        students = []
        for student_data in students_data:
            user = User(
                name=student_data["name"],
                email=student_data["email"],
                role="student",
                approved=True
            )
            user.set_password("password123")
            db.session.add(user)
            db.session.flush()
            
            student = Student(
                user_id=user.id,
                father_name=student_data["father_name"],
                phone=student_data["phone"],
                address=student_data["address"],
                gender=student_data["gender"],
                dob=student_data["dob"],
                photo_path="default.jpg"
            )
            db.session.add(student)
            db.session.flush()
            students.append(student)
        
        # Create courses
        print("Creating courses...")
        courses_data = [
            {"name": "Mathematics", "description": "Algebra, Geometry, and Calculus"},
            {"name": "English", "description": "Literature and Composition"},
            {"name": "Science", "description": "Physics, Chemistry, and Biology"},
            {"name": "History", "description": "World History and Civics"},
            {"name": "Computer Science", "description": "Programming and IT"},
        ]
        
        courses = []
        for course_data in courses_data:
            course = Course(
                course_name=course_data["name"],
                description=course_data["description"]
            )
            db.session.add(course)
            db.session.flush()
            courses.append(course)
        
        # Create marks
        print("Creating marks...")
        subjects = ["Unit Test 1", "Unit Test 2", "Final Exam"]
        
        for student in students:
            for course in courses:
                for subject in subjects:
                    # Random marks between 40-100
                    import random
                    marks_value = random.uniform(40, 100)
                    
                    mark = Marks(
                        student_id=student.id,
                        course_id=course.id,
                        subject=f"{course.course_name} - {subject}",
                        marks=round(marks_value, 2),
                        total_marks=100.0
                    )
                    db.session.add(mark)
        
        # Create a pending approval student
        print("Creating pending student...")
        pending_user = User(
            name="Test Student",
            email="test@example.com",
            role="student",
            approved=False
        )
        pending_user.set_password("password123")
        db.session.add(pending_user)
        db.session.flush()
        
        pending_student = Student(
            user_id=pending_user.id,
            father_name="Test Father",
            phone="9876543215",
            address="Test Address",
            gender="Male",
            dob=datetime(2005, 1, 1).date(),
            photo_path="default.jpg"
        )
        db.session.add(pending_student)
        
        # Commit all changes
        print("Saving data to database...")
        db.session.commit()
        
        print("\n✅ Database initialization successful!")
        print("\n📝 Demo Credentials:")
        print("=" * 50)
        print("TEACHER LOGIN:")
        print("  Email: teacher@example.com")
        print("  Password: password123")
        print("\nSTUDENT LOGIN:")
        print("  Email: alice@example.com (or any student email)")
        print("  Password: password123")
        print("\nPENDING APPROVAL:")
        print("  Email: test@example.com")
        print("  Password: password123")
        print("=" * 50)


if __name__ == "__main__":
    try:
        init_database()
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)
