import logging
import os
from collections import defaultdict
from pathlib import Path
from typing import DefaultDict, Dict, List, Set, Tuple
from src.config import CATEGORIES, UNFINISHED_DOWNLOADS
from src.undo import put_back, save_moves, until_ctrl_c
from src.utils import get_category, get_unique_name

logger = logging.getLogger(__name__)

class FileOrganizer:
    def __init__(
        self, target_dir: Path, dry_run: bool = True, categories: Dict[str, List[str]] = CATEGORIES
    ):
        self.target_dir = target_dir
        self.dry_run = dry_run
        self.categories = categories
        self.actions: List[Tuple[Path, Path]] = []  # List of (source, destination)
        self._planned_names: DefaultDict[Path, Set[str]] = defaultdict(set)

    def scan_and_plan(self) -> None:
        """Scan the target directory and plan the organization."""
        if not self.target_dir.exists():
            logger.warning(f"Target directory {self.target_dir} does not exist.")
            return

        try:
            for file_path in self.target_dir.iterdir():
                if file_path.is_file() and not file_path.name.startswith('.'):
                    self._plan_file_move(file_path)
        except OSError as error:
            # For example no permission, or a file was given instead of a folder
            logger.error(f"Could not read directory {self.target_dir}: {error}")
            return

        # A file called Docs is in the way of the folder Docs, so such files have to move first
        folders = {destination.parent for _, destination in self.actions}
        self.actions.sort(key=lambda action: action[0] not in folders)

    def _plan_file_move(self, file_path: Path) -> None:
        """Plan the move for a single file."""
        extension = file_path.suffix
        category = get_category(extension, self.categories)
        plain = extension.lower().lstrip('.')
        if plain in UNFINISHED_DOWNLOADS and not any(plain in listed for listed in self.categories.values()):
            logger.info(f"Skipped {file_path}: the download is not finished")
            print(f"Skipped {file_path.name}: the download is not finished")
            return
        
        category_dir = self.target_dir / category
        unique_name = get_unique_name(
            category_dir, file_path.name, self._planned_names[category_dir]
        )
        self._planned_names[category_dir].add(unique_name)
        destination = category_dir / unique_name
        
        self.actions.append((file_path, destination))

    def execute(self) -> None:
        """Execute the planned actions."""
        moved = 0
        failed = 0
        new_folders = set()
        for source, destination in until_ctrl_c(self.actions):
            if self.dry_run:
                logger.info(f"DRY RUN: Would move {source} to {destination}")
                print(f"Would move {source.name} to {destination.parent.name}/{destination.name}")
                continue

            try:
                # Create category directory if it doesn't exist
                if not destination.parent.exists():
                    new_folders.add(destination.parent)
                destination.parent.mkdir(exist_ok=True)
                if os.path.lexists(destination):
                    # It appeared after planning. rename() would replace it on Linux and macOS.
                    raise FileExistsError(f"{destination.parent.name}/{destination.name} already exists")
                # shutil.move falls back to copying, which can leave two copies of a locked file
                source.rename(destination)
            except OSError as error:
                # One file that cannot be moved should not stop the rest
                failed += 1
                logger.error(f"Could not move {source}: {error}")
                print(f"Could not move {source.name}: {error}")
                continue

            try:
                # Recorded after each move, so a run that is cut short can still be undone
                move = (source, destination, destination.parent in new_folders)
                save_moves(self.target_dir, [move], append=moved > 0)
            except OSError as error:
                # Without a record this file could not be undone later, so put it back and stop
                logger.error(f"Stopped, because the undo record could not be written: {error}")
                print(f"Stopped, because the undo record could not be written: {error}")
                put_back(source, destination, dry_run=False)
                break

            moved += 1
            logger.info(f"Moved {source} to {destination}")
            print(f"Moved {source.name} to {destination.parent.name}/{destination.name}")

        if failed:
            logger.warning(f"{failed} of {len(self.actions)} files could not be moved.")

    def get_summary(self) -> str:
        """Get a summary of the actions."""
        if not self.actions:
            return "No files to organize."
        
        summary = f"Planned to organize {len(self.actions)} files:\n"
        category_counts = {}
        for _, dest in self.actions:
            category = dest.parent.name
            category_counts[category] = category_counts.get(category, 0) + 1
        
        for category, count in category_counts.items():
            summary += f"  {category}: {count} files\n"
        return summary