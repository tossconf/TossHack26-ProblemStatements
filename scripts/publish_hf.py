"""Explicit, opt-in Hugging Face publication helper; never run automatically."""

from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import HfApi


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True, help="Destination model repository, e.g. owner/name")
    parser.add_argument("--folder", type=Path, required=True, help="Local model folder to publish")
    parser.add_argument("--private", action="store_true")
    parser.add_argument(
        "--confirm-upload",
        action="store_true",
        help="Required explicit confirmation; uploads the selected folder.",
    )
    args = parser.parse_args()
    if not args.confirm_upload:
        parser.error("Publishing is disabled unless --confirm-upload is provided.")
    if not args.folder.is_dir():
        raise FileNotFoundError(args.folder)
    HfApi().create_repo(repo_id=args.repo_id, repo_type="model", private=args.private, exist_ok=True)
    HfApi().upload_folder(
        repo_id=args.repo_id,
        repo_type="model",
        folder_path=str(args.folder),
        commit_message="Upload Tamil tokenizer files",
    )
    print(f"Uploaded {args.folder} to {args.repo_id}")


if __name__ == "__main__":
    main()
