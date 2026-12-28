"""Small local inference wrapper for saved Hugging Face tokenizers."""

from .api import TamilTokenizer, load_tokenizer

__all__ = ["TamilTokenizer", "load_tokenizer"]
