"""(Re)index everything in data/notes/:  python -m app.ingest_notes"""
from app import config
from app.rag import ingest_file


def main():
    config.NOTES_DIR.mkdir(parents=True, exist_ok=True)
    files = [p for p in sorted(config.NOTES_DIR.iterdir())
             if p.suffix.lower() in config.NOTE_SUFFIXES]
    if not files:
        print(f"No .pdf/.txt/.md files in {config.NOTES_DIR}")
        return
    for path in files:
        print(f"{path.name}: {ingest_file(path)} chunks")


if __name__ == "__main__":
    main()
