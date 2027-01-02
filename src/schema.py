from dataclasses import dataclass, asdict
from typing import Optional
import json


@dataclass
class VerseRecord:
    id: str
    work: str
    section: str
    verse: int
    text: str
    commentary: Optional[str]
    source: str
    licence: str

    def to_jsonl(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)