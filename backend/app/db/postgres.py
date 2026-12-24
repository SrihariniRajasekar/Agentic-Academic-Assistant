"""Courses and grades (Postgres, or SQLite if DATABASE_URL is unset)."""
import os
import re

from sqlalchemy import (Column, Float, ForeignKey, Integer, String,
                        create_engine, text)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from app import config

DATABASE_URL = os.getenv("DATABASE_URL") or (
    "sqlite:///" + (config.BACKEND_DIR / "academic_assistant.db").as_posix()
)

# pool_pre_ping: hosted Postgres (e.g. Neon) drops idle connections.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True, nullable=False)
    title = Column(String, nullable=False)
    credits = Column(Float, nullable=False)
    semester = Column(String, nullable=False)

    grade = relationship("Grade", back_populates="course", uselist=False)


class Grade(Base):
    __tablename__ = "grades"

    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    letter_grade = Column(String, nullable=True)
    grade_point = Column(Float, nullable=True)

    course = relationship("Course", back_populates="grade")


SCHEMA = (
    "courses(id, code, title, credits, semester); "
    "grades(id, course_id -> courses.id, letter_grade, grade_point)"
)

_BLOCKED = re.compile(
    r"\b(pg_\w+|information_schema|sqlite_\w+|dblink\w*|set_config|into)\b", re.I
)


def init_db():
    Base.metadata.create_all(bind=engine)


def run_select(sql: str, limit: int = 50) -> list[dict]:
    """Run one SELECT written by the LLM, with guard rails."""
    query = sql.strip().rstrip(";").strip()
    if not query.lower().startswith("select") or ";" in query:
        raise ValueError("Only a single SELECT statement is allowed.")
    if _BLOCKED.search(query):
        raise ValueError("Only the courses and grades tables may be queried.")

    with engine.connect() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("SET TRANSACTION READ ONLY"))
            conn.execute(text("SET LOCAL statement_timeout = 5000"))
        rows = conn.execute(text(query)).fetchmany(limit)
        result = [dict(r._mapping) for r in rows]
        conn.rollback()
    return result


def compute_cgpa(db) -> float:
    """Credit-weighted CGPA over all graded courses."""
    rows = (
        db.query(Course.credits, Grade.grade_point)
        .join(Grade, Grade.course_id == Course.id)
        .filter(Grade.grade_point.isnot(None))
        .all()
    )
    total_credits = sum(c for c, _ in rows)
    if not total_credits:
        return 0.0
    return round(sum(c * g for c, g in rows) / total_credits, 2)


if __name__ == "__main__":
    init_db()
    print("Tables created.")
