"""
CampusFlow AI — Bengaluru College Database Seed Script
======================================================
Seeds realistic formal college data (Seshadripuram First Grade College style):
- 4 Departments: BCA, B.Com, BBA, B.Sc Data Science
- 24 Department-specific subjects (6 per department, strictly matched)
- 12+ Department-matched faculty members + Lead Faculty demo account
- 40 Formal Bengaluru college students (10 per department) with clean roll numbers
  (BCA2026001.., BCOM2026001.., BBA2026001.., BSC2026001..)
- Correlated 30-working-day attendance (excluding Sundays) & marks across tiers:
    * Low Risk (~55%):      82%-96% attendance, 72-94 marks
    * Moderate Risk (~25%): 68%-79% attendance, 52-71 marks
    * High Risk (~20%):     48%-67% attendance, 32-51 marks
- Idempotent upserts & automatic backfill for any pre-existing students missing data
- Supports `python seed_database.py --reset` (clean FK-ordered wipe + re-seed)
- Demo credentials matching LoginPage.jsx:
    Admin:   admin@campusflow.com   / admin123
    Faculty: faculty@campusflow.com / faculty123
    Student: student@campusflow.com / student123
    Parent:  parent@campusflow.com  / parent123
"""

from dotenv import load_dotenv
load_dotenv()

import argparse
import random
import sys
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from database.base import Base
from database.connection import SessionLocal, engine
from database.migrations import apply_schema_migrations

from models.user import User
from models.department import Department, department_subject_association
from models.faculty import Faculty
from models.student import Student
from models.subject import Subject, student_subject_association
from models.attendance import Attendance
from models.marks import Mark
from models.parent_student import ParentStudentLink
from models.notification import ParentNotification

from auth.security import hash_password, verify_password


CORE_DEMO_ACCOUNTS = [
    ("admin@campusflow.com", "admin123", "admin"),
    ("faculty@campusflow.com", "faculty123", "faculty"),
    ("student@campusflow.com", "student123", "student"),
    ("parent@campusflow.com", "parent123", "parent"),
]

DEPARTMENTS_DATA = [
    (
        "BCA",
        "BCA - Computer Applications",
        "Bachelor of Computer Applications: software engineering, databases, networks, and systems",
    ),
    (
        "BCOM",
        "B.Com - Commerce",
        "Bachelor of Commerce: financial accounting, corporate law, taxation, and auditing",
    ),
    (
        "BBA",
        "BBA - Management",
        "Bachelor of Business Administration: marketing, HR, finance, and organizational management",
    ),
    (
        "BSCDS",
        "B.Sc - Data Science",
        "Bachelor of Science in Data Science: applied statistics, AI/ML, and big data analytics",
    ),
]

FACULTY_DATA = [
    # BCA
    ("FAC001", "Ramesh", "Kulkarni", "BCA", "Professor & HOD"),
    ("FAC002", "Priya", "Deshmukh", "BCA", "Associate Professor"),
    ("FAC003", "Siddharth", "Hegde", "BCA", "Assistant Professor"),
    # B.Com
    ("FAC004", "Lakshmi", "Narayanan", "BCOM", "Professor & HOD"),
    ("FAC005", "Kavitha", "Bhat", "BCOM", "Associate Professor"),
    ("FAC006", "Mahesh", "Shetty", "BCOM", "Assistant Professor"),
    # BBA
    ("FAC007", "Suresh", "Gowda", "BBA", "Professor & HOD"),
    ("FAC008", "Anitha", "Murthy", "BBA", "Associate Professor"),
    ("FAC009", "Vikramaditya", "Joshi", "BBA", "Assistant Professor"),
    # B.Sc Data Science
    ("FAC010", "Meenakshi", "Iyer", "BSCDS", "Professor & HOD"),
    ("FAC011", "Arvind", "Raj", "BSCDS", "Associate Professor"),
    ("FAC012", "Deepa", "Krishnan", "BSCDS", "Assistant Professor"),
]

SUBJECTS_BY_DEPT = {
    "BCA": [
        ("BCA301", "Python Programming", 3, 4.0),
        ("BCA302", "Database Management Systems", 4, 4.0),
        ("BCA303", "Software Engineering", 5, 4.0),
        ("BCA304", "Web Technologies", 4, 4.0),
        ("BCA305", "Computer Networks", 5, 4.0),
        ("BCA306", "Operating Systems", 3, 4.0),
    ],
    "BCOM": [
        ("BCOM301", "Financial Accounting", 1, 4.0),
        ("BCOM302", "Corporate Law", 3, 4.0),
        ("BCOM303", "Business Taxation", 5, 4.0),
        ("BCOM304", "Cost & Management Accounting", 4, 4.0),
        ("BCOM305", "Banking & Insurance", 2, 3.0),
        ("BCOM306", "Auditing", 6, 4.0),
    ],
    "BBA": [
        ("BBA301", "Principles of Management", 1, 4.0),
        ("BBA302", "Marketing Management", 3, 4.0),
        ("BBA303", "Organizational Behavior", 2, 3.0),
        ("BBA304", "Human Resource Management", 4, 4.0),
        ("BBA305", "Financial Management", 5, 4.0),
        ("BBA306", "Business Economics", 2, 4.0),
    ],
    "BSCDS": [
        ("BSC301", "Statistical Methods", 2, 4.0),
        ("BSC302", "Data Analytics", 4, 4.0),
        ("BSC303", "Artificial Intelligence & ML", 5, 4.0),
        ("BSC304", "Data Visualization", 3, 3.0),
        ("BSC305", "Big Data Technologies", 6, 4.0),
        ("BSC306", "Linear Algebra", 1, 4.0),
    ],
}

# 40 students (10 per department): 22 Low Risk (55%), 10 Moderate Risk (25%), 8 High Risk (20%)
STUDENT_PROFILES = [
    # BCA (6 Low, 2 Moderate, 2 High)
    ("BCA2026001", "Aarav", "Sharma", "BCA", 6, "low"),
    ("BCA2026002", "Ananya", "Hegde", "BCA", 6, "low"),
    ("BCA2026003", "Divya", "Suresh", "BCA", 6, "low"),
    ("BCA2026004", "Keerthi", "Narayana", "BCA", 6, "low"),
    ("BCA2026005", "Megha", "Shenoy", "BCA", 6, "low"),
    ("BCA2026006", "Sneha", "Kulkarni", "BCA", 6, "low"),
    ("BCA2026007", "Pavan", "Reddy", "BCA", 6, "moderate"),
    ("BCA2026008", "Harsha", "Vardhan", "BCA", 6, "moderate"),
    ("BCA2026009", "Kiran", "Kumar", "BCA", 6, "high"),
    ("BCA2026010", "Nikhil", "Gowda", "BCA", 6, "high"),
    # B.Com (6 Low, 2 Moderate, 2 High)
    ("BCOM2026001", "Kavya", "Madhav", "BCOM", 4, "low"),
    ("BCOM2026002", "Lakshmi", "Prasad", "BCOM", 4, "low"),
    ("BCOM2026003", "Pallavi", "Joshi", "BCOM", 4, "low"),
    ("BCOM2026004", "Rohan", "Desai", "BCOM", 4, "low"),
    ("BCOM2026005", "Shruti", "Pai", "BCOM", 4, "low"),
    ("BCOM2026006", "Aditi", "Rao", "BCOM", 4, "low"),
    ("BCOM2026007", "Navya", "Ramesh", "BCOM", 4, "moderate"),
    ("BCOM2026008", "Manoj", "Patel", "BCOM", 4, "moderate"),
    ("BCOM2026009", "Nandini", "Gupta", "BCOM", 4, "high"),
    ("BCOM2026010", "Deepak", "Verma", "BCOM", 4, "high"),
    # BBA (5 Low, 3 Moderate, 2 High)
    ("BBA2026001", "Shreya", "Kapoor", "BBA", 4, "low"),
    ("BBA2026002", "Tejaswini", "Nataraj", "BBA", 4, "low"),
    ("BBA2026003", "Deepika", "Kamat", "BBA", 4, "low"),
    ("BBA2026004", "Pranav", "Bhat", "BBA", 4, "low"),
    ("BBA2026005", "Neha", "Menon", "BBA", 4, "low"),
    ("BBA2026006", "Ishita", "Roy", "BBA", 4, "moderate"),
    ("BBA2026007", "Surya", "Prakash", "BBA", 4, "moderate"),
    ("BBA2026008", "Vivek", "Anand", "BBA", 4, "moderate"),
    ("BBA2026009", "Sowmya", "Rao", "BBA", 4, "high"),
    ("BBA2026010", "Rohit", "Mishra", "BBA", 4, "high"),
    # B.Sc Data Science (5 Low, 3 Moderate, 2 High)
    ("BSC2026001", "Tanvi", "Shetty", "BSCDS", 4, "low"),
    ("BSC2026002", "Vaishnavi", "Pillai", "BSCDS", 4, "low"),
    ("BSC2026003", "Aishwarya", "Menon", "BSCDS", 4, "low"),
    ("BSC2026004", "Harini", "Iyer", "BSCDS", 4, "low"),
    ("BSC2026005", "Karthik", "Subramanian", "BSCDS", 4, "low"),
    ("BSC2026006", "Abhinav", "Acharya", "BSCDS", 4, "moderate"),
    ("BSC2026007", "Akash", "Bhat", "BSCDS", 4, "moderate"),
    ("BSC2026008", "Charan", "Teja", "BSCDS", 4, "moderate"),
    ("BSC2026009", "Bhavana", "Chopra", "BSCDS", 4, "high"),
    ("BSC2026010", "Varun", "Naidu", "BSCDS", 4, "high"),
]

TIER_CONFIG = {
    "low": {"att_range": (0.82, 0.96), "marks_range": (72, 94)},
    "moderate": {"att_range": (0.68, 0.74), "marks_range": (52, 64)},
    "high": {"att_range": (0.48, 0.65), "marks_range": (32, 49)},
}


def _compute_grade(obtained: float, max_score: float) -> str:
    pct = (obtained / max_score) * 100.0 if max_score > 0 else 0.0
    if pct >= 90:
        return "A+"
    if pct >= 80:
        return "A"
    if pct >= 70:
        return "B"
    if pct >= 60:
        return "C"
    if pct >= 50:
        return "D"
    return "F"


def _past_working_days(count: int = 30) -> list[datetime]:
    """Return the past `count` working days (Monday–Saturday, excluding Sundays), oldest first."""
    days: list[datetime] = []
    cursor = date.today()
    while len(days) < count:
        if cursor.weekday() != 6:  # 6 == Sunday
            days.append(datetime.combine(cursor, datetime.min.time()))
        cursor -= timedelta(days=1)
    days.reverse()
    return days


def _get_or_create_user(
    db: Session, email: str, password: str, role: str, ensure_credentials: bool = False
) -> User:
    clean_email = email.strip().lower()
    existing = db.query(User).filter(User.email == clean_email).first()
    if existing:
        existing.role = role
        existing.is_active = True
        if ensure_credentials:
            try:
                matches = verify_password(password, existing.hashed_password)
            except Exception:
                matches = False
            if not matches:
                existing.hashed_password = hash_password(password)
        db.flush()
        return existing

    user = User(
        email=clean_email,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def _get_or_create_department(db: Session, code: str, name: str, desc: str) -> Department:
    existing = db.query(Department).filter(Department.department_code == code).first()
    if existing:
        existing.department_name = name
        existing.description = desc
        existing.is_active = True
        db.flush()
        return existing

    dept = Department(
        department_code=code,
        department_name=name,
        description=desc,
        is_active=True,
    )
    db.add(dept)
    db.flush()
    return dept


def _get_or_create_faculty(
    db: Session,
    user_id: int,
    faculty_id: str,
    first: str,
    last: str,
    email: str,
    dept: Department,
    designation: str,
) -> Faculty:
    clean_email = email.strip().lower()
    existing = (
        db.query(Faculty)
        .filter(
            (Faculty.faculty_id == faculty_id)
            | (Faculty.email == clean_email)
            | (Faculty.user_id == user_id)
        )
        .first()
    )
    if existing:
        existing.first_name = first
        existing.last_name = last
        existing.department = dept.department_name
        existing.department_id = dept.id
        existing.designation = designation
        if existing.user_id is None:
            existing.user_id = user_id
        db.flush()
        return existing

    faculty = Faculty(
        user_id=user_id,
        faculty_id=faculty_id,
        first_name=first,
        last_name=last,
        email=clean_email,
        phone="9845098450",
        department=dept.department_name,
        department_id=dept.id,
        designation=designation,
    )
    db.add(faculty)
    db.flush()
    return faculty


def _get_or_create_subject(
    db: Session,
    code: str,
    name: str,
    semester: int,
    credits: float,
    faculty_id: int,
    dept: Department,
) -> Subject:
    existing = db.query(Subject).filter(Subject.subject_code == code).first()
    if existing:
        existing.name = name
        existing.department = dept.department_name
        existing.department_id = dept.id
        existing.semester = semester
        existing.credit_hours = credits
        existing.faculty_id = faculty_id
        if dept not in existing.departments:
            existing.departments.append(dept)
        db.flush()
        return existing

    subject = Subject(
        subject_code=code,
        name=name,
        department=dept.department_name,
        department_id=dept.id,
        semester=semester,
        credit_hours=credits,
        faculty_id=faculty_id,
    )
    subject.departments.append(dept)
    db.add(subject)
    db.flush()
    return subject


def _get_or_create_student(
    db: Session,
    roll_no: str,
    first_name: str,
    last_name: str,
    email: str,
    dept: Department,
    sem: int,
    linked_user: User | None = None,
) -> Student:
    clean_email = email.strip().lower()
    existing = (
        db.query(Student)
        .filter((Student.roll_number == roll_no) | (Student.email == clean_email))
        .first()
    )
    if existing:
        existing.first_name = first_name
        existing.last_name = last_name
        existing.department = dept.department_name
        existing.department_id = dept.id
        existing.semester = sem
        if linked_user is not None:
            # Ensure no other student holds linked_user.id before assigning
            other = (
                db.query(Student)
                .filter(Student.user_id == linked_user.id, Student.id != existing.id)
                .first()
            )
            if other:
                other.user_id = None
                db.flush()
            existing.user_id = linked_user.id
        db.flush()
        return existing

    user = linked_user or _get_or_create_user(db, clean_email, "student123", "student")
    student = Student(
        user_id=user.id,
        first_name=first_name,
        last_name=last_name,
        roll_number=roll_no,
        email=clean_email,
        department=dept.department_name,
        department_id=dept.id,
        semester=sem,
        phone="9845012345",
    )
    db.add(student)
    db.flush()
    return student


def _resolve_dept_code(
    student: Student, dept_by_id: dict[int, str], default_code: str = "BCA"
) -> str:
    if student.department_id and student.department_id in dept_by_id:
        return dept_by_id[student.department_id]

    dept_str = (student.department or "").strip().lower()
    roll_str = (student.roll_number or "").strip().upper()

    if "bcom" in dept_str or "b.com" in dept_str or "commerce" in dept_str or roll_str.startswith(("BCOM", "COM")):
        return "BCOM"
    if "bba" in dept_str or "management" in dept_str or "aviation" in dept_str or roll_str.startswith("BBA"):
        return "BBA"
    if "bsc" in dept_str or "b.sc" in dept_str or "data science" in dept_str or roll_str.startswith(("BSC", "DS")):
        return "BSCDS"
    if "bca" in dept_str or "computer" in dept_str or roll_str.startswith("BCA"):
        return "BCA"
    return default_code


def _infer_tier_for_student(student_id: int) -> str:
    bucket = student_id % 20
    if bucket < 11:  # 55%
        return "low"
    if bucket < 16:  # 25%
        return "moderate"
    return "high"    # 20%


def _reset_database_rows(db: Session) -> None:
    """Clear non-schema rows in proper foreign-key order."""
    print("Clearing existing rows in foreign-key order (--reset)...")
    db.query(ParentNotification).delete(synchronize_session=False)
    db.query(ParentStudentLink).delete(synchronize_session=False)
    db.query(Attendance).delete(synchronize_session=False)
    db.query(Mark).delete(synchronize_session=False)
    db.execute(student_subject_association.delete())
    db.execute(department_subject_association.delete())
    db.query(Department).update({Department.head_of_department_id: None}, synchronize_session=False)
    db.flush()
    db.query(Subject).delete(synchronize_session=False)
    db.query(Student).delete(synchronize_session=False)
    db.query(Faculty).delete(synchronize_session=False)
    db.query(Department).delete(synchronize_session=False)
    db.query(User).delete(synchronize_session=False)
    db.commit()
    print("All academic and user rows cleared.")


def seed_database(reset: bool = False) -> None:
    Base.metadata.create_all(bind=engine)
    apply_schema_migrations()

    db: Session = SessionLocal()
    try:
        print("Starting CampusFlow AI database seeding...")

        if reset:
            _reset_database_rows(db)

        # ── 1. Core Demo Accounts (matching LoginPage.jsx) ───────
        demo_users = {}
        for email, pwd, role in CORE_DEMO_ACCOUNTS:
            demo_users[role] = _get_or_create_user(db, email, pwd, role, ensure_credentials=True)
        db.commit()
        print("Demo role accounts verified (admin, faculty, student, parent).")

        # ── 2. Departments ───────────────────────────────────────
        departments: dict[str, Department] = {}
        for code, name, desc in DEPARTMENTS_DATA:
            departments[code] = _get_or_create_department(db, code, name, desc)
        db.commit()
        for dept in departments.values():
            db.refresh(dept)

        dept_by_id = {dept.id: code for code, dept in departments.items()}

        # ── 3. Department-Matched Faculty ────────────────────────
        faculty_by_dept: dict[str, list[Faculty]] = {code: [] for code in departments}
        for fac_id, first, last, dept_code, designation in FACULTY_DATA:
            email = f"{first.lower()}.{last.lower()}@campusflow.com"
            u = _get_or_create_user(db, email, "faculty123", "faculty")
            fac = _get_or_create_faculty(
                db, u.id, fac_id, first, last, email, departments[dept_code], designation
            )
            faculty_by_dept[dept_code].append(fac)

        # Ensure default demo faculty@campusflow.com has a Faculty profile
        _get_or_create_faculty(
            db,
            demo_users["faculty"].id,
            "FAC000",
            "Raghuveer",
            "Rao",
            "faculty@campusflow.com",
            departments["BCA"],
            "Lead Faculty Advisor",
        )
        db.commit()

        for code, dept in departments.items():
            if faculty_by_dept[code] and dept.head_of_department_id is None:
                dept.head_of_department_id = faculty_by_dept[code][0].id
        db.commit()

        # ── 4. Department-Specific Subjects (6 per Department) ───
        subjects_by_dept: dict[str, list[Subject]] = {code: [] for code in departments}
        for dept_code, subj_list in SUBJECTS_BY_DEPT.items():
            dept = departments[dept_code]
            dept_faculty = faculty_by_dept[dept_code]
            for idx, (code, name, sem, credits) in enumerate(subj_list):
                assigned_faculty = dept_faculty[idx % len(dept_faculty)]
                subj = _get_or_create_subject(
                    db, code, name, sem, credits, assigned_faculty.id, dept
                )
                subjects_by_dept[dept_code].append(subj)
        db.commit()
        for subj_list in subjects_by_dept.values():
            for subj in subj_list:
                db.refresh(subj)

        # ── 5. Formal Student Cohort (40 Students) ───────────────
        explicit_tiers: dict[str, str] = {}
        seeded_students_by_roll: dict[str, Student] = {}
        for roll, first, last, dept_code, sem, tier in STUDENT_PROFILES:
            explicit_tiers[roll] = tier
            # Link demo student@campusflow.com to BCA2026001
            if roll == "BCA2026001":
                email = "student@campusflow.com"
                linked_user = demo_users["student"]
            else:
                email = f"{roll.lower()}@campusflow.com"
                linked_user = None

            student = _get_or_create_student(
                db,
                roll,
                first,
                last,
                email,
                departments[dept_code],
                sem,
                linked_user=linked_user,
            )
            seeded_students_by_roll[roll] = student
        db.commit()

        # ── 6. Parent-Student Guardian Link & Notification ───────
        ward = seeded_students_by_roll.get("BCA2026009") or seeded_students_by_roll["BCA2026001"]
        parent_user = demo_users["parent"]
        existing_link = (
            db.query(ParentStudentLink)
            .filter(
                ParentStudentLink.parent_user_id == parent_user.id,
                ParentStudentLink.student_id == ward.id,
            )
            .first()
        )
        if not existing_link:
            db.add(
                ParentStudentLink(
                    parent_user_id=parent_user.id,
                    student_id=ward.id,
                    relationship_type="Father",
                    status="approved",
                    created_at=datetime.now(timezone.utc),
                    approved_at=datetime.now(timezone.utc),
                    approved_by=demo_users["admin"].id,
                )
            )
            db.commit()

        # ── 7. Backfill Attendance & Marks for ALL Students ──────
        all_students = db.query(Student).order_by(Student.id.asc()).all()
        working_days = _past_working_days(30)

        existing_att_keys = set(
            db.query(Attendance.student_id, Attendance.subject_id, Attendance.date).all()
        )
        existing_mark_keys = set(
            db.query(Mark.student_id, Mark.subject_id, Mark.exam_type).all()
        )

        # Precompute existing present counts and marks sums to catch any 0% / 0-mark legacy rows
        att_totals: dict[int, list[int]] = {}
        for sid, status in db.query(Attendance.student_id, Attendance.status).all():
            counts = att_totals.setdefault(sid, [0, 0])  # [total, present]
            counts[0] += 1
            if str(status).lower() == "present":
                counts[1] += 1

        mark_totals: dict[int, list[float]] = {}
        for sid, obtained in db.query(Mark.student_id, Mark.marks_obtained).all():
            totals = mark_totals.setdefault(sid, [0.0, 0.0])  # [count, sum]
            totals[0] += 1
            totals[1] += float(obtained or 0.0)

        new_attendance: list[Attendance] = []
        new_marks: list[Mark] = []

        for student in all_students:
            dept_code = _resolve_dept_code(student, dept_by_id)
            dept = departments[dept_code]
            if student.department_id != dept.id or not student.department:
                student.department_id = dept.id
                student.department = dept.department_name

            dept_subjects = subjects_by_dept[dept_code]
            existing_subj_ids = {s.id for s in student.subjects}
            for subj in dept_subjects:
                if subj.id not in existing_subj_ids:
                    student.subjects.append(subj)

            tier = explicit_tiers.get(student.roll_number) or _infer_tier_for_student(student.id)
            cfg = TIER_CONFIG[tier]
            rng = random.Random(f"campusflow-{student.roll_number}-{student.id}")
            target_att_pct = rng.uniform(*cfg["att_range"])
            low_m, high_m = cfg["marks_range"]

            # Populate missing attendance across the 30 working days for this student's department subjects
            for subj in dept_subjects:
                missing_days = [
                    day_dt
                    for day_dt in working_days
                    if (student.id, subj.id, day_dt) not in existing_att_keys
                ]
                if missing_days:
                    present_count = max(1, min(len(missing_days), round(len(missing_days) * target_att_pct)))
                    statuses = ["present"] * present_count + ["absent"] * (len(missing_days) - present_count)
                    rng.shuffle(statuses)

                    for day_dt, status in zip(missing_days, statuses):
                        new_attendance.append(
                            Attendance(
                                student_id=student.id,
                                subject_id=subj.id,
                                date=day_dt,
                                status=status,
                            )
                        )
                        existing_att_keys.add((student.id, subj.id, day_dt))

            # Fix any pre-existing student who had all-absent (0% attendance) records
            existing_tot, existing_pres = att_totals.get(student.id, [0, 0])
            if existing_tot > 0 and existing_pres == 0 and not any(
                a.student_id == student.id and a.status == "present" for a in new_attendance
            ):
                stud_att_rows = (
                    db.query(Attendance)
                    .filter(Attendance.student_id == student.id)
                    .order_by(Attendance.id.asc())
                    .all()
                )
                fix_present = max(1, round(len(stud_att_rows) * target_att_pct))
                for idx, row in enumerate(stud_att_rows):
                    row.status = "present" if idx < fix_present else "absent"

            # Populate marks strictly for this student's department subjects
            for subj in dept_subjects:
                for exam_type in ("Internal Assessment", "End Semester"):
                    if (student.id, subj.id, exam_type) in existing_mark_keys:
                        continue
                    obtained = float(rng.randint(low_m, high_m))
                    max_score = 100.0
                    new_marks.append(
                        Mark(
                            student_id=student.id,
                            subject_id=subj.id,
                            exam_type=exam_type,
                            marks_obtained=obtained,
                            max_marks=max_score,
                            grade=_compute_grade(obtained, max_score),
                        )
                    )
                    existing_mark_keys.add((student.id, subj.id, exam_type))

            # Fix any pre-existing student whose marks are all 0
            existing_m_cnt, existing_m_sum = mark_totals.get(student.id, [0.0, 0.0])
            if existing_m_cnt > 0 and existing_m_sum == 0.0 and not any(
                m.student_id == student.id and m.marks_obtained > 0 for m in new_marks
            ):
                stud_mark_rows = db.query(Mark).filter(Mark.student_id == student.id).all()
                for row in stud_mark_rows:
                    max_s = float(row.max_marks or 100.0)
                    pct = rng.randint(low_m, high_m)
                    row.marks_obtained = round((pct / 100.0) * max_s, 1)
                    row.grade = _compute_grade(row.marks_obtained, max_s)

        if new_attendance:
            db.add_all(new_attendance)
        if new_marks:
            db.add_all(new_marks)
        db.commit()

        # ── 8. Sample Parent Notification ────────────────────────
        existing_notif = (
            db.query(ParentNotification)
            .filter(ParentNotification.parent_user_id == parent_user.id)
            .first()
        )
        if not existing_notif:
            db.add(
                ParentNotification(
                    parent_user_id=parent_user.id,
                    student_id=ward.id,
                    title="Academic Advisory Notice",
                    message=(
                        f"Attendance telemetry for {ward.first_name} {ward.last_name} "
                        f"({ward.roll_number}) is below the 75% requirement. Remedial mentoring scheduled."
                    ),
                    type="attendance_warning",
                    is_read=False,
                    created_at=datetime.now(timezone.utc),
                )
            )
            db.commit()

        # ── 9. Verification & Summary Report ─────────────────────
        counts = {
            "users": db.query(func.count(User.id)).scalar() or 0,
            "departments": db.query(func.count(Department.id)).scalar() or 0,
            "faculty": db.query(func.count(Faculty.id)).scalar() or 0,
            "students": db.query(func.count(Student.id)).scalar() or 0,
            "subjects": db.query(func.count(Subject.id)).scalar() or 0,
            "attendance": db.query(func.count(Attendance.id)).scalar() or 0,
            "marks": db.query(func.count(Mark.id)).scalar() or 0,
        }

        att_by_student: dict[int, list[int]] = {}
        for sid, status in db.query(Attendance.student_id, Attendance.status).all():
            entry = att_by_student.setdefault(sid, [0, 0])
            entry[0] += 1
            if str(status).lower() == "present":
                entry[1] += 1

        marks_by_student: dict[int, list[float]] = {}
        for sid, obtained in db.query(Mark.student_id, Mark.marks_obtained).all():
            entry = marks_by_student.setdefault(sid, [0.0, 0.0])
            entry[0] += 1
            entry[1] += float(obtained or 0.0)

        zero_att_students = 0
        zero_mark_students = 0
        for s in db.query(Student).all():
            tot_a, pres_a = att_by_student.get(s.id, [0, 0])
            if tot_a == 0 or pres_a == 0:
                zero_att_students += 1
            cnt_m, sum_m = marks_by_student.get(s.id, [0.0, 0.0])
            if cnt_m == 0 or sum_m <= 0.0:
                zero_mark_students += 1

        print("\n" + "=" * 60)
        print("CAMPUSFLOW AI DATABASE SEEDING COMPLETE")
        print("=" * 60)
        print("Table Counts:")
        for table, cnt in counts.items():
            print(f"  {table:<14} {cnt}")
        print("-" * 60)
        print(f"Students missing or at 0% attendance : {zero_att_students}")
        print(f"Students missing or at 0 marks       : {zero_mark_students}")
        print("-" * 60)
        print("Demo Credentials (LoginPage.jsx):")
        print("  Admin   : admin@campusflow.com   / admin123")
        print("  Faculty : faculty@campusflow.com / faculty123")
        print("  Student : student@campusflow.com / student123")
        print("  Parent  : parent@campusflow.com  / parent123")
        print("=" * 60 + "\n")

        if zero_att_students > 0 or zero_mark_students > 0:
            raise RuntimeError(
                f"Verification failed: {zero_att_students} zero-attendance, {zero_mark_students} zero-mark students."
            )

    except Exception as exc:
        db.rollback()
        print(f"Seeding encountered an error: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the CampusFlow AI database.")
    parser.add_argument(
        "--reset",
        "--reset-demo",
        action="store_true",
        dest="reset",
        help="Clear existing rows in FK order before re-seeding.",
    )
    args = parser.parse_args()
    seed_database(reset=args.reset)
