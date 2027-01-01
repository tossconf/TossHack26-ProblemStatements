import re
from pathlib import Path
from typing import List
from src.normalize import normalize_tamil_text
from src.schema import VerseRecord

SECTION_RE = re.compile(r"^#{1,3}\s*(.+)$")
VERSE_RE = re.compile(r"^(\d+)[.)]\s*(.+)$")


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def chunk_verses(
    raw_text: str,
    work: str,
    source: str,
    licence: str,
    default_section: str = "general",
) -> List[VerseRecord]:
    text = normalize_tamil_text(raw_text)
    records: List[VerseRecord] = []

    current_section = default_section
    current_verse_num = None
    current_lines: List[str] = []

    def flush():
        nonlocal current_verse_num, current_lines
        if current_verse_num is not None and current_lines:
            verse_text = "\n".join(current_lines).strip()
            rec_id = f"{slugify(work)}_{current_verse_num:04d}"
            records.append(
                VerseRecord(
                    id=rec_id,
                    work=work,
                    section=current_section,
                    verse=current_verse_num,
                    text=verse_text,
                    commentary=None,
                    source=source,
                    licence=licence,
                )
            )
        current_verse_num = None
        current_lines = []

    for line in text.split("\n"):
        if not line:
            continue

        section_match = SECTION_RE.match(line)
        if section_match:
            flush()
            current_section = section_match.group(1).strip()
            continue

        verse_match = VERSE_RE.match(line)
        if verse_match:
            flush()
            current_verse_num = int(verse_match.group(1))
            current_lines = [verse_match.group(2).strip()]
        elif current_verse_num is not None:
            current_lines.append(line)

    flush()
    return records


def save_jsonl(records: List[VerseRecord], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(rec.to_jsonl() + "\n")  