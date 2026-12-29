import argparse
import logging
import sys
from pathlib import Path
from src.config import CATEGORIES, DEFAULT_TARGET
from src.organizer import FileOrganizer
from src.rules import load_rules
from src.undo import undo_last_run

def setup_logging(log_file: Path) -> None:
    """Setup logging to file and console."""
    log_file.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    file_handler = logging.FileHandler(log_file)
    # Otherwise a move is missing from the log if the file cannot hold the name, such as an emoji in cp949
    file_handler.stream.reconfigure(errors="backslashreplace")
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    root_logger.addHandler(stream_handler)

def main():
    parser = argparse.ArgumentParser(description="Organize files in a directory by categories.")
    parser.add_argument(
        "--target",
        type=Path,
        default=DEFAULT_TARGET,
        help=f"Target directory to organize (default: {DEFAULT_TARGET})"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="JSON file with your own sorting rules, used instead of the built-in ones"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Really move the files (default is dry-run mode)"
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Put back the files that the last --apply run moved (add --apply to really move them)"
    )

    args = parser.parse_args()

    # A file name that the console cannot show, such as an emoji in cp949, must not stop a run halfway
    if sys.stdout:  # None without a console, for example under pythonw
        sys.stdout.reconfigure(errors="backslashreplace")

    log_file = Path(__file__).parent.parent / "logs" / "organizer.log"
    setup_logging(log_file)

    logger = logging.getLogger(__name__)
    logger.info(f"Starting file organizer on {args.target}, apply={args.apply}, undo={args.undo}")

    dry_run = not args.apply
    if args.undo:
        undo_last_run(args.target, dry_run=dry_run)
        return

    categories = CATEGORIES
    if args.config:
        try:
            categories = load_rules(args.config)
        except ValueError as error:
            parser.error(str(error))

    organizer = FileOrganizer(args.target, dry_run=dry_run, categories=categories)

    organizer.scan_and_plan()

    print(organizer.get_summary())

    organizer.execute()

    logger.info("File organization completed.")

if __name__ == "__main__":
    main()