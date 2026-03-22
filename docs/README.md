# Student Management System

A modern, professional, beginner-friendly Student Management System built with Flask, SQLite, and Bootstrap 5.

## 🎯 Features

### Authentication & Security
- ✅ Secure login system for teachers and students
- ✅ Password hashing using Werkzeug
- ✅ Role-based authentication and access control
- ✅ Session management with Flask-Login
- ✅ Change password functionality
- ✅ Student account approval workflow

### Core Modules

#### 1. Login System
- Combined login form for teachers and students
- Role-based dashboard redirection
- Secure password verification
- Account approval requirement for students

#### 2. Student Registration
- Self-service registration for students
- Photo upload with validation
- Pending approval workflow
- Automatic account deactivation until approved

#### 3. Teacher Features
- **Student Management**: Add, view, search, edit, and delete students
- **Approval System**: Review and approve/reject pending student registrations
- **Course Management**: Create and manage courses
- **Marks Management**: Enter, update, and manage student marks
- **Statistics Dashboard**: View total students, courses, pending approvals

#### 4. Student Features
- **Dashboard**: Overview of performance and recent marks
- **Profile Management**: View and edit personal information
- **Marks Viewing**: Detailed view of marks with percentage and pass/fail status
- **Progress Tracking**: See performance across courses

#### 5. Dashboard System
- Modern analytics-style UI with cards
- Statistics with icons and color-coded badges
- Responsive sidebar navigation
- Clean, professional styling

#### 6. Marks & Results Module
- Teacher can enter marks for multiple subjects per course
- Automatic percentage calculation
- Pass/Fail determination (40% is pass)
- Student can view detailed results
- Search and filter functionality

### Database
SQLite database with the following tables:
- **users**: Authentication and roles (teachers/students)
- **students**: Extended student information
- **courses**: Course information
- **marks**: Student marks and grades

## 🛠️ Technology Stack

- **Backend**: Python 3.8+ with Flask
- **Database**: SQLite
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **UI Framework**: Bootstrap 5
- **Icons**: Font Awesome 6
- **Authentication**: Flask-Login
- **ORM**: SQLAlchemy

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Modern web browser

## 🚀 Installation & Setup

### Step 1: Clone/Download the Project

```bash
# Navigate to the project directory
cd StudentManagementSystem
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

The requirements.txt includes:
- Flask 2.3.3
- Flask-SQLAlchemy 3.0.5
- Flask-Login 0.6.2
- Flask-WTF 1.1.1
- WTForms 3.0.1
- Werkzeug 2.3.7
- email-validator 2.0.0
- python-dotenv 1.0.0

### Step 4: Initialize Database with Sample Data

```bash
python init_db.py
```

This will:
- Create the SQLite database
- Create all tables
- Populate with sample data
- Display demo credentials

### Step 5: Run the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

## 📝 Demo Credentials

After running `init_db.py`, use these credentials to test:

### Teacher Login
```
Email: teacher@example.com
Password: password123
Role: Teacher
```

### Student Login
```
Email: alice@example.com (or any student email)
Password: password123
Role: Student
Status: Approved
```

### Pending Approval
```
Email: test@example.com
Password: password123
Role: Student
Status: Pending (needs teacher approval)
```

## 📁 Project Structure

```
StudentManagementSystem/
│
├── app.py                          # Main Flask application
├── models.py                       # Database models
├── init_db.py                      # Database initialization script
├── requirements.txt                # Python dependencies
│
├── routes/
│   ├── __init__.py
│   ├── auth.py                    # Authentication routes
│   ├── teacher.py                 # Teacher routes
│   └── student.py                 # Student routes
│
├── templates/
│   ├── base.html                  # Base template with sidebar
│   ├── navbar.html                # Navbar component
│   ├── login.html                 # Login page
│   ├── register.html              # Registration page
│   ├── change_password.html       # Password change
│   ├── teacher_dashboard.html     # Teacher dashboard
│   ├── view_students.html         # Student list
│   ├── add_student.html           # Add student form
│   ├── edit_student.html          # Edit student form
│   ├── approvals.html             # Approval list
│   ├── view_courses.html          # Course list
│   ├── add_course.html            # Add course form
│   ├── view_marks.html            # Marks list
│   ├── add_marks.html             # Add marks form
│   ├── edit_marks.html            # Edit marks form
│   ├── student_dashboard.html     # Student dashboard
│   ├── student_profile.html       # Student profile
│   ├── edit_profile.html          # Edit profile
│   ├── student_marks.html         # Student marks view
│   ├── 404.html                   # 404 error page
│   └── 500.html                   # 500 error page
│
├── static/
│   ├── css/
│   │   └── style.css              # Main stylesheet
│   ├── js/
│   │   └── script.js              # JavaScript utilities
│   └── uploads/                   # User uploaded photos
│
└── database.db                     # SQLite database (created after init)
```

## 🔐 Security Features

1. **Password Hashing**: All passwords are hashed using Werkzeug
2. **Session Management**: Secure session handling with Flask-Login
3. **Role-Based Access Control**: Different permissions for teachers and students
4. **CSRF Protection**: Built into Flask-WTF
5. **File Upload Validation**: Only images are allowed
6. **Input Validation**: All user inputs are validated

## 📊 Database Schema

### Users Table
```sql
- id (Primary Key)
- name
- email (Unique)
- password_hash
- role (teacher/student)
- approved (Boolean)
- created_at
```

### Students Table
```sql
- id (Primary Key)
- user_id (Foreign Key)
- father_name
- phone
- address
- gender
- dob (Date of Birth)
- photo_path
- created_at
```

### Courses Table
```sql
- id (Primary Key)
- course_name (Unique)
- description
- created_at
```

### Marks Table
```sql
- id (Primary Key)
- student_id (Foreign Key)
- course_id (Foreign Key)
- subject
- marks
- total_marks
- created_at
- updated_at
```

## 🎨 UI Features

- **Responsive Design**: Works on desktop, tablet, and mobile
- **Modern Cards Layout**: Clean card-based interface
- **Sidebar Navigation**: Easy access to all features
- **Color-Coded Badges**: Status indicators with appropriate colors
- **Smooth Animations**: Transitions and hover effects
- **Professional Typography**: Clean, readable fonts
- **Dark/Light Contrast**: Good readability

## 📖 Usage Guide

### For Teachers

1. **Login**: Go to login page and select "Teacher"
2. **Dashboard**: See overview of all students and statistics
3. **Manage Students**:
   - Click "Students" to view all approved students
   - Use search to find students
   - Click edit to modify student info
   - Click delete with confirmation to remove students
4. **Approve Students**:
   - Go to "Approvals"
   - Review pending registrations
   - Click "Approve" or "Reject"
5. **Manage Courses**:
   - Click "Courses"
   - Add new courses
   - Delete courses if needed
6. **Enter Marks**:
   - Click "Marks"
   - Click "Enter Marks"
   - Select student, course, subject
   - Enter marks (auto-calculated percentage)

### For Students

1. **Register**: Go to registration page
   - Fill in all required fields
   - Upload optional photo
   - Wait for teacher approval
2. **Login**: After approval, use your credentials
3. **Dashboard**: See performance overview
4. **View Profile**: Click "Profile" to see personal info
5. **Edit Profile**: Update phone and address
6. **View Marks**: See detailed marks and results

## 🔧 Configuration

### Change Secret Key (Important for Production)

Edit `app.py`:
```python
SECRET_KEY = 'your-secret-key-change-this-in-production'
```

Generate a secure key:
```python
import secrets
print(secrets.token_hex(32))
```

### Database Configuration

Edit `app.py` to change database path:
```python
SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'
```

### Upload Folder

Photos are saved in `static/uploads/`. Change in `app.py`:
```python
UPLOAD_FOLDER = 'static/uploads'
```

## 🐛 Troubleshooting

### Issue: Database locked error
**Solution**: Delete `database.db` and run `init_db.py` again

### Issue: Photos not showing
**Solution**: Ensure `static/uploads/` folder exists and has proper permissions

### Issue: Port 5000 already in use
**Solution**: Change port in `app.py`:
```python
app.run(debug=True, port=5001)
```

### Issue: Module not found error
**Solution**: Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## 📚 Code Comments

All code is thoroughly commented for beginners to understand:
- Function descriptions
- Complex logic explained
- Database relationships documented
- Route purposes clarified

## 🚀 Future Enhancements

Possible improvements:
1. Email notifications for approvals
2. Advanced analytics and reports
3. Attendance tracking
4. Grade import from CSV
5. Parent portal
6. Mobile app
7. SMS notifications
8. Payment integration

## 📄 License

This project is provided as-is for educational purposes.

## 👥 Contributing

Feel free to modify and extend this project for your needs!

## 💬 Support

For issues or questions:
1. Check the troubleshooting section
2. Review the code comments
3. Check Flask documentation
4. Verify database.db exists

## ✨ Key Highlights

✅ **Beginner-Friendly**: Well-commented code and clear structure
✅ **Professional Design**: Modern UI with Bootstrap 5
✅ **Complete CRUD**: All create, read, update, delete operations
✅ **Secure**: Password hashing and role-based access
✅ **Scalable**: Modular design with blueprints
✅ **Production-Ready**: Error handling and validations
✅ **Responsive**: Works on all devices
✅ **Well-Documented**: Comprehensive README and comments

---

**Happy Learning! 🎓**

