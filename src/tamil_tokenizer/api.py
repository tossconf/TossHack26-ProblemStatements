from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

from tokenizers import Tokenizer


class TamilTokenizer:
    """Load a local tokenizer and provide encode, decode, and count helpers."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        tokenizer_file = self.path / "tokenizer.json"
        if not tokenizer_file.is_file():
            raise FileNotFoundError(f"Tokenizer file does not exist: {tokenizer_file}")
        self._tokenizer = Tokenizer.from_file(str(tokenizer_file))
        spec = json.loads(tokenizer_file.read_text(encoding="utf-8"))
        pre_tokenizer = spec.get("pre_tokenizer") or {}
        model = spec.get("model") or {}
        self._escapes_metaspace = (
            pre_tokenizer.get("type") == "Metaspace"
            and model.get("byte_fallback") is True
        )

    def encode(self, text: str) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if self._escapes_metaspace:
            text = self._escape_metaspace(text)
        return list(self._tokenizer.encode(text).ids)

    def decode(self, token_ids: Sequence[int]) -> str:
        text = self._tokenizer.decode(list(token_ids), skip_special_tokens=True)
        return self._unescape_metaspace(text) if self._escapes_metaspace else text

    def count_tokens(self, text: str) -> int:
        return len(self.encode(text))

    @staticmethod
    def _escape_metaspace(text: str) -> str:
        """Escape literal Metaspace markers using byte-fallback-safe pieces."""
        sentinel = "\ue000"
        return text.replace(sentinel, sentinel + sentinel).replace("▁", sentinel + "M")

    @staticmethod
    def _unescape_metaspace(text: str) -> str:
        sentinel = "\ue000"
        decoded: list[str] = []
        index = 0
        while index < len(text):
            if text[index] == sentinel and index + 1 < len(text):
                next_char = text[index + 1]
                if next_char == sentinel:
                    decoded.append(sentinel)
                    index += 2
                    continue
                if next_char == "M":
                    decoded.append("▁")
                    index += 2
                    continue
            decoded.append(text[index])
            index += 1
        return "".join(decoded)


def load_tokenizer(path: str | Path) -> TamilTokenizer:
    """Load a tokenizer directory containing a saved Hugging Face tokenizer."""
    return TamilTokenizer(path)
