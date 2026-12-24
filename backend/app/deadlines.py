"""Deadlines stored in a small JSON file."""
import json
from datetime import date, datetime

from app import config


def load() -> list[dict]:
    if not config.DEADLINES_FILE.exists():
        return []
    return json.loads(config.DEADLINES_FILE.read_text(encoding="utf-8-sig"))


def _save(items: list[dict]) -> None:
    items.sort(key=lambda d: d["due_date"])
    config.DEADLINES_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.DEADLINES_FILE.write_text(
        json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def add(course_code: str, title: str, due_date: str) -> None:
    datetime.strptime(due_date, "%Y-%m-%d")  # raises ValueError if malformed
    _save(load() + [{"course_code": course_code, "title": title, "due_date": due_date}])


def remove(course_code: str, title: str, due_date: str) -> None:
    target = {"course_code": course_code, "title": title, "due_date": due_date}
    _save([d for d in load() if d != target])


def describe(course_code: str | None = None, days: int = 14) -> str:
    today = date.today()
    lines = []
    for d in load():
        if course_code and d["course_code"].lower() != course_code.lower():
            continue
        left = (datetime.strptime(d["due_date"], "%Y-%m-%d").date() - today).days
        # A named course shows everything, including past items.
        if course_code or 0 <= left <= days:
            when = f"{left} days left" if left >= 0 else f"{-left} days ago"
            lines.append(f"{d['course_code']}: {d['title']}, due {d['due_date']} ({when})")
    header = f"Today is {today.isoformat()}."
    if not lines:
        return f"{header} No matching deadlines in the next {days} days."
    return "\n".join([header, *lines])
