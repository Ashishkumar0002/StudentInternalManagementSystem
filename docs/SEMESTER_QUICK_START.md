# Quick Start Guide - Semester-Based System

## Login Credentials

### Teacher Account
- **Email**: teacher@example.com
- **Password**: password123
- **Name**: Muskan Chandel

### Sample Student Accounts
All have password: `password123`
- alice@example.com (Semester 1)
- bob@example.com (Semester 1)
- grace@example.com (Semester 1)
- carol@example.com (Semester 2)
- david@example.com (Semester 2)
- eve@example.com (Semester 3)
- frank@example.com (Semester 3)

---

## Teacher Features

### 1. View Dashboard
**Route**: `/teacher/dashboard`
- See 8 semester cards with current enrollment
- View overall statistics
- Quick access to management features

### 2. Manage Students by Semester
**Route**: `/teacher/students`
- Filter students by semester (1-8 or All)
- Search by name, email, or phone
- Click ⬆️ button to promote to next semester
- Graduated students show "Graduated" badge

### 3. Promote Students
**How**: Student list → Click ⬆️ button
- Semester 1-7 → Moves to next semester
- Semester 8 → Marks as graduated
- Auto-updates student records

### 4. Enter Marks
**Route**: `/teacher/marks/add`
- Select student
- Select course
- Enter subject name
- **Select semester** (1-8) for the marks
- Enter marks and total
- Prevents duplicates per semester

### 5. View Marks
**Route**: `/teacher/marks`
- See all student marks in table
- Semester column shows which semester marks belong to
- Search by student name or subject
- Edit/delete marks as needed

---

## Student Features

### 1. View Dashboard
**Route**: `/student/dashboard`
- **Current semester prominently displayed**
- Graduated status if applicable
- Separated "Current Semester Performance" stats
- **Academic History section** with color-coded semester cards
- Each semester card shows:
  - Semester number
  - Pass/Fail status (green/red)
  - Marks and percentage
  - Progress bar

### 2. View My Marks
**Route**: `/student/marks`
- **Semester filter dropdown** (1 to current semester)
- Can view "All Semesters" or specific semester
- Shows marks by course
- Pass/Fail status for each subject

### 3. View Profile
**Route**: `/student/profile`
- Shows current semester
- Personal information
- Contact details

---

## System Details

### Semester Range
- **Valid**: 1-8 (inclusive)
- **Default** for new registrations: Can be selected (default 1)
- **Promotion**: Automatically increments each semester

### Pass/Fail Threshold
- **Passing**: ≥ 40%
- **Failing**: < 40%
- Applied to each semester individually and overall

### Academic Progression
1. Student registers in Semester 1 (or selected semester)
2. Marks entered for that semester
3. Teacher promotes to next semester (⬆️ button)
4. Student automatically shows next semester
5. New marks entered for new semester
6. Continue until Semester 8
7. At Semester 8 completion, promote once more → "Graduated" status

### Student-Subject-Semester Relationship
- Each subject is tied to a specific semester
- Example: "Algebra (Sem 1)", "Geometry (Sem 2)"
- Marks must match student's current semester
- Prevents invalid semester assignments

---

## Key Features Summary

| Feature | Location | Usage |
|---------|----------|-------|
| Semester Filter | Student List | Filter students by semester |
| Student Promotion | Student List (⬆️) | Advance student to next semester |
| Semester Statistics | Dashboard (8 cards) | View enrollment per semester |
| Current Semester Info | Student Dashboard (header) | Shows active semester |
| Academic History | Student Dashboard | Color-coded semester cards |
| Marks by Semester | Student Marks view | Filter marks per semester |
| Semester in Marks Entry | Add Marks form | Select semester for marks |
| Semester in Registration | Registration form | Student's starting semester |

---

## Common Tasks

### Task 1: Register New Student
1. Go to Login page → Register
2. Fill all fields including **Semester** (1-8)
3. Submit registration
4. Teacher approves in Approvals section
5. Student logs in and appears with selected semester

### Task 2: Promote Student to Next Semester
1. Teacher login → Students menu
2. Find student in list
3. Click ⬆️ (promotion) button
4. Student automatically advanced
5. Graduation status auto-set at Semester 8

### Task 3: Enter Semester-Specific Marks
1. Teacher login → Enter Marks
2. Select student (check their current semester)
3. Select course
4. Enter subject name
5. **Select semester** (typically student's current semester)
6. Enter marks
7. Submit

### Task 4: View Student Academic History
1. Student login → Dashboard
2. Scroll to "Academic History" section
3. See all semesters completed with:
   - Pass/Fail status (green/red cards)
   - Percentage and score
   - Progress bars

### Task 5: Filter Student Marks by Semester
1. Student login → My Marks
2. Use "Filter by Semester" dropdown
3. Select specific semester or "All Semesters"
4. Click Filter
5. View marks for selected semester

---

## Validation Rules

### Semester Validation
- Must be 1-8
- Checked in forms and routes
- Invalid values rejected with error message

### Marks Entry
- Semester field required
- Cannot have duplicate marks for same subject in same semester
- Marks must be between 0 and total_marks

### Student Promotion
- Can't promote already graduated students
- Semester 8 → Automatic graduation on next promotion
- Semester increment automatic

---

## System Status

✅ **All Features Active**
- 7 test students distributed across 3 semesters
- 3 courses with semester-specific subjects
- 21 mark records with semester context
- 19 student-course assignments
- All validation rules enforced

---

## Troubleshooting

**Q: Student shows wrong semester?**
- Check student record in teacher panel
- Use promotion button to update semester

**Q: Marks not showing for student?**
- Verify marks were entered with correct semester
- Check if filtering by wrong semester
- Use "All Semesters" filter to see all marks

**Q: Cannot promote student?**
- Check if student is already graduated
- Graduated students have "Graduated" badge
- Can only promote active (non-graduated) students

**Q: Academic history not showing?**
- Student must have completed marks for previous semesters
- History shows completed semesters only
- Check if marks exist for those semesters

---

## Support Routes

**Teacher Routes**:
- `/teacher/dashboard` - Overview
- `/teacher/students` - Manage students
- `/teacher/marks` - View marks
- `/teacher/marks/add` - Enter marks

**Student Routes**:
- `/student/dashboard` - Home
- `/student/marks` - My marks
- `/student/profile` - Profile info
- `/student/profile/edit` - Edit profile

**General Routes**:
- `/auth/login` - Login
- `/auth/register` - Registration
- `/auth/logout` - Logout
- `/auth/change-password` - Change password

---

**System Ready for Use!** 🎓✨

