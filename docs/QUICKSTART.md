# Quick Start Guide - Student Management System

## ⚡ Get Running in 5 Minutes

### Prerequisites
- Python 3.8+
- pip

### Step 1: Install Dependencies (1 minute)
```bash
cd d:\StudentManagementSystem
pip install -r requirements.txt
```

### Step 2: Initialize Database (1 minute)
```bash
python init_db.py
```
You'll see:
```
✅ Database initialization successful!

📝 Demo Credentials:
==================================================
TEACHER LOGIN:
  Email: teacher@example.com
  Password: password123

STUDENT LOGIN:
  Email: alice@example.com (or any student email)
  Password: password123

PENDING APPROVAL:
  Email: test@example.com
  Password: password123
==================================================
```

### Step 3: Run the App (< 1 minute)
```bash
python app.py
```

You'll see:
```
 * Running on http://127.0.0.1:5000
 * Press CTRL+C to quit
```

### Step 4: Open in Browser (< 1 minute)
- Open: http://localhost:5000
- You'll be redirected to login page
- Use any of the demo credentials above

---

## 🎯 What to Try First

### As a Teacher:
1. Login with: teacher@example.com / password123
2. Click "Approvals" - see pending student
3. Approve the pending student
4. Go to "Students" - see all students
5. Click "Marks" - view student marks
6. Click "Add Marks" - add new marks

### As a Student:
1. Login with: alice@example.com / password123
2. View Dashboard - see your statistics
3. Click "My Marks" - see your detailed marks
4. Click "Profile" - view your information
5. Click "Edit Profile" - update phone/address

---

## 📁 Project Files Overview

| File | Purpose |
|------|---------|
| `app.py` | Main Flask application |
| `models.py` | Database models (User, Student, Course, Marks) |
| `init_db.py` | Initialize database with demo data |
| `routes/auth.py` | Login, register, logout, change password |
| `routes/teacher.py` | All teacher operations |
| `routes/student.py` | Student dashboard and profile |
| `templates/` | All HTML files |
| `static/css/style.css` | All styling |
| `static/js/script.js` | Client-side JavaScript |

---

## 🔓 Login Test Accounts

### Teacher Account (Full Access)
- **Email**: teacher@example.com
- **Password**: password123
- **Role**: Teacher/Admin
- **Access**: All features

### Student Accounts (Approved)
- **Email**: alice@example.com
- **Email**: bob@example.com
- **Email**: carol@example.com
- **Email**: david@example.com
- **Email**: emma@example.com
- **Password**: password123 (all)
- **Role**: Student
- **Access**: Dashboard, profile, marks

### Pending Student (Requires Approval)
- **Email**: test@example.com
- **Password**: password123
- **Status**: Pending approval
- **Note**: Cannot login until teacher approves

---

## 🎓 Feature Walkthrough

### Teacher Dashboard
```
- Total Students: Shows count of approved students
- Total Courses: Shows all courses created
- Pending Approvals: Shows registration requests
- Recent Registrations: Latest student signups
- Quick Actions: Fast access to add features
```

### Student Management
- **View Students**: See all students with search
- **Add Student**: Teacher adds student manually
- **Edit Student**: Modify student information
- **Delete Student**: Remove student (with confirmation)
- **Approvals**: Review and approve pending registrations

### Course Management
- **View Courses**: See all courses
- **Add Course**: Create new course
- **Delete Course**: Remove course

### Marks Management
- **View Marks**: See all student marks with pagination
- **Add Marks**: Enter new marks for student
- **Edit Marks**: Update marks (auto-calculates percentage)
- **Delete Marks**: Remove marks

### Student Dashboard
- **Statistics**: Subjects, passed, failed, overall %
- **Profile**: View personal information
- **My Marks**: Detailed marks with course grouping

---

## 🔒 Security Features

✅ Password hashing (Werkzeug)
✅ Session management
✅ Role-based access control
✅ Photo upload validation
✅ Input validation
✅ CSRF protection

---

## 🐛 Common Issues

### "ModuleNotFoundError"
```bash
# Install missing packages
pip install -r requirements.txt
```

### "Address already in use"
```python
# Change port in app.py
app.run(debug=True, port=5001)
```

### "Database locked"
```bash
# Delete database and reinitialize
rm database.db
python init_db.py
```

### "Photos not showing"
- Check `static/uploads/` folder exists
- Ensure proper file permissions

---

## 📊 Sample Data Included

After `init_db.py` runs, you get:

**Students**: 5 approved + 1 pending
**Courses**: 5 courses
**Marks**: 75 mark entries (5 students × 5 courses × 3 subjects)

This gives you plenty to explore!

---

## 🚀 Next Steps

1. **Customize**:
   - Change app name in navbar
   - Customize colors in CSS
   - Add your school logo

2. **Explore Code**:
   - Check models.py - understand database
   - Check routes/ - see how routes work
   - Check templates/ - understand HTML structure

3. **Deploy** (Optional):
   - Use Heroku, PythonAnywhere, or AWS
   - Change SECRET_KEY
   - Update SQLALCHEMY_DATABASE_URI

4. **Extend**:
   - Add email notifications
   - Add analytics
   - Add attendance tracking
   - Add payment system

---

## 📞 Quick Reference

| Task | Who | Where |
|------|-----|-------|
| Approve Student | Teacher | Approvals menu |
| Enter Marks | Teacher | Marks → Enter Marks |
| View Profile | Student | Profile menu |
| See Marks | Student | My Marks menu |
| Add Course | Teacher | Courses → Add |
| Manage Students | Teacher | Students menu |

---

## ✨ You're All Set!

The system is fully functional and ready to use. All features mentioned in the requirements are implemented:

✅ Authentication & Security
✅ Student Registration with Approval
✅ Teacher Dashboard & Features
✅ Student Dashboard & Features
✅ Course Management
✅ Marks & Results System
✅ Modern UI with Bootstrap
✅ Pagination & Search
✅ Form Validation
✅ File Upload
✅ Role-Based Access

---

**Enjoy your Student Management System! 🎓**

For detailed information, see README.md
