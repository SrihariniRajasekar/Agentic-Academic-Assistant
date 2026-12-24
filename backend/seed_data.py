"""Loads SAMPLE courses and grades. Replace them with your real ones, then rerun:
    python seed_data.py
Existing course codes are updated.
"""
from app.db.postgres import Course, Grade, SessionLocal, compute_cgpa, init_db

SEMESTER = "Fall 2026"
# code, title, credits, letter grade, grade point
COURSES = [
    ("BCSE301L", "Software Engineering", 3.0, "A", 9.0),
    ("BCSE309L", "Network Security", 3.0, "B", 8.0),
    ("BBIT418L", "Bioinformatics", 3.0, "S", 10.0),
    ("BCSE497J", "Capstone Project", 2.0, "A", 9.0),
    ("MAT2002", "Applied Statistics", 4.0, "B", 8.0),
    ("CSE2005", "Operating Systems", 4.0, "A", 9.0),
    ("CSE3001", "DBMS", 4.0, "S", 10.0),
    ("HUM1021", "Soft Skills", 1.0, "A", 9.0),
]

init_db()
with SessionLocal() as db:
    for code, title, credits, letter, point in COURSES:
        course = db.query(Course).filter_by(code=code).first()
        if course is None:
            course = Course(code=code)
            db.add(course)
        course.title, course.credits, course.semester = title, credits, SEMESTER
        if course.grade is None:
            course.grade = Grade()
        course.grade.letter_grade, course.grade.grade_point = letter, point
    db.commit()
    print(f"Saved {len(COURSES)} courses. CGPA: {compute_cgpa(db)}")
