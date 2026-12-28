import argparse
import sys

from .api import load_tokenizer


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Encode and decode text with a local tokenizer.")
    parser.add_argument("tokenizer", help="Path to a local tokenizer folder")
    parser.add_argument("text", help="Text to tokenize")
    args = parser.parse_args()
    tokenizer = load_tokenizer(args.tokenizer)
    ids = tokenizer.encode(args.text)
    print(f"{len(ids)} tokens")
    print(ids)
    print(tokenizer.decode(ids))


if __name__ == "__main__":
    main()
