import json
import logging
import os
from pathlib import Path
from typing import List, Tuple
from src.utils import is_plain_name

logger = logging.getLogger(__name__)

# The dot in front keeps the organizer from sorting its own record
RECORD_NAME = ".file-organizer-undo.jsonl"

def save_moves(target_dir: Path, moves: List[Tuple[Path, Path]], append: bool = False) -> None:
    """Write moves to the record, one line each: [old name, folder, new name]."""
    with open(target_dir / RECORD_NAME, "a" if append else "w", encoding="utf-8") as record:
        for original, current in moves:
            record.write(json.dumps([original.name, current.parent.name, current.name]) + "\n")

def load_moves(target_dir: Path) -> List[Tuple[Path, Path]]:
    """Read the record as (original, current) paths."""
    record = target_dir / RECORD_NAME
    if not record.exists():
        return []

    moves = []
    for line in record.read_text(encoding="utf-8").splitlines():
        old_name, folder, new_name = json.loads(line)
        # Anyone can put a file in Downloads, so do not let the record lead out of the folder
        if not all(is_plain_name(name) for name in (old_name, folder, new_name)):
            raise ValueError(f"unexpected path in {line}")
        moves.append((target_dir / old_name, target_dir / folder / new_name))
    return moves

def undo_last_run(target_dir: Path, dry_run: bool = True) -> None:
    """Put the files that the last run moved back where they were."""
    try:
        moves = load_moves(target_dir)
    except (OSError, TypeError, ValueError) as error:
        logger.error(f"Could not read the undo record in {target_dir}: {error}")
        print(f"Nothing was moved, because the undo record could not be read: {error}")
        return

    if not moves:
        print("Nothing to undo.")
        return

    left = list(moves)
    try:
        for original, current in moves:
            if _put_back(original, current, dry_run):
                left.remove((original, current))
    finally:
        # What is left stays in the record, also after Ctrl+C, so undo can be run again
        if not dry_run:
            if left:
                save_moves(target_dir, left)
            else:
                (target_dir / RECORD_NAME).unlink()

def _put_back(original: Path, current: Path, dry_run: bool) -> bool:
    """Move one file back. Returns False if it had to be skipped."""
    name = f"{current.parent.name}/{current.name}"
    try:
        # Unlike exists(), lexists() also finds a link whose target is missing
        if not os.path.lexists(current):
            raise FileNotFoundError("the file is gone")
        if os.path.lexists(original):
            # rename() would replace it without asking on Linux and macOS
            raise FileExistsError(f"{original.name} already exists")
        if not dry_run:
            current.rename(original)
    except OSError as error:
        logger.warning(f"Skipped {current}: {error}")
        print(f"Skipped {name}: {error}")
        return False

    if dry_run:
        logger.info(f"DRY RUN: Would move {current} back to {original}")
        print(f"Would move {name} back to {original.name}")
    else:
        logger.info(f"Moved {current} back to {original}")
        print(f"Moved {name} back to {original.name}")
    return True
