import json
import logging
import os
import signal
from pathlib import Path
from typing import Iterable, Iterator, List, Tuple
from src.utils import is_plain_name

logger = logging.getLogger(__name__)

# The dot in front keeps the organizer from sorting its own record
RECORD_NAME = ".file-organizer-undo.jsonl"

# Original path, current path, and whether the run made the folder of the current path
Move = Tuple[Path, Path, bool]

def until_ctrl_c(items: Iterable) -> Iterator:
    """Go through items, and let Ctrl+C stop between two of them, not in the middle of one.

    In the middle, a file may already have moved while the record does not say so yet.
    """
    pressed = []
    old_handler = signal.signal(signal.SIGINT, lambda *_: pressed.append(True))
    try:
        for item in items:
            if pressed:
                raise KeyboardInterrupt
            yield item
    finally:
        signal.signal(signal.SIGINT, old_handler)

def _to_lines(moves: List[Move]) -> str:
    """One line for each move: [old name, folder, new name, folder is new]."""
    return "".join(
        json.dumps([original.name, current.parent.name, current.name, is_new]) + "\n"
        for original, current, is_new in moves
    )

def save_moves(target_dir: Path, moves: List[Move], append: bool = False) -> None:
    """Write moves to the record."""
    record_path = target_dir / RECORD_NAME
    # A new record is written next to the old one first, so a full disk cannot destroy the old one
    path = record_path if append else target_dir / (RECORD_NAME + ".new")
    size = path.stat().st_size if append else 0
    try:
        with open(path, "a" if append else "w", encoding="utf-8") as record:
            record.write(_to_lines(moves))
        if not append:
            os.replace(path, record_path)
    except OSError:
        # Half a line would make the whole record unreadable
        if append:
            os.truncate(path, size)
        elif path.exists():
            path.unlink()
        raise

def load_moves(target_dir: Path) -> List[Move]:
    """Read the moves from the record."""
    record = target_dir / RECORD_NAME
    if not record.exists():
        return []

    moves = []
    for line in record.read_text(encoding="utf-8").splitlines():
        # Older records end after the new name. Then nobody knows who made the folder, so it stays.
        old_name, folder, new_name, *is_new = json.loads(line)
        # Anyone can put a file in Downloads, so do not let the record lead out of the folder
        if not all(is_plain_name(name) for name in (old_name, folder, new_name)):
            raise ValueError(f"unexpected path in {line}")
        moves.append((target_dir / old_name, target_dir / folder / new_name, is_new == [True]))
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
        for move in until_ctrl_c(moves):
            original, current, _ = move
            if _put_back(original, current, dry_run):
                left.remove(move)
    finally:
        # What is left stays in the record, also after Ctrl+C, so undo can be run again
        if not dry_run:
            if left:
                try:
                    save_moves(target_dir, left)
                except OSError:
                    # A full disk has no room for a second file, but fewer lines fit into the old one
                    with open(target_dir / RECORD_NAME, "r+", encoding="utf-8") as record:
                        record.write(_to_lines(left))
                        record.truncate()
            else:
                (target_dir / RECORD_NAME).unlink()
        _remove_new_folders(moves, left, dry_run)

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

def _remove_new_folders(moves: List[Move], left: List[Move], dry_run: bool) -> None:
    """Remove the folders that the run made, once all their files are back and nothing else is inside."""
    sorted_files = {current for _, current, _ in moves}
    in_use = {current.parent for _, current, _ in left}
    for folder in sorted({current.parent for _, current, is_new in moves if is_new} - in_use):
        try:
            # In a dry run the files are still inside, so leave them out of the count
            if set(folder.iterdir()) - sorted_files:
                continue
            if not dry_run:
                folder.rmdir()
        except OSError as error:
            logger.warning(f"Could not remove {folder}: {error}")
            print(f"Could not remove the empty folder {folder.name}: {error}")
            continue

        if dry_run:
            logger.info(f"DRY RUN: Would remove {folder}")
            print(f"Would remove the empty folder {folder.name}")
        else:
            logger.info(f"Removed {folder}")
            print(f"Removed the empty folder {folder.name}")
