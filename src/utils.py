import unicodedata
from pathlib import Path
from typing import Dict, Iterable, List
from src.config import CATEGORIES

def get_category(extension: str, categories: Dict[str, List[str]] = CATEGORIES) -> str:
    """Get the category name for a given file extension."""
    extension = extension.lower().lstrip('.')
    for category, extensions in categories.items():
        if extension in extensions:
            return category
    return "Others"

def is_plain_name(name: str) -> bool:
    """Check that a name stays in its folder, unlike "../x", "a/b" or "/x"."""
    return name not in ("", "..") and Path(name).name == name

def _comparable(name: str) -> str:
    """Make names equal that Windows or macOS treat as the same file."""
    return unicodedata.normalize("NFC", name).casefold()

def get_unique_name(target_dir: Path, filename: str, taken: Iterable[str] = ()) -> str:
    """Generate a unique filename by appending _1, _2, etc. if needed.

    taken holds names already given to other files in the same run.
    Names are compared without case because Windows and macOS usually treat
    Test.txt and test.txt as the same file. macOS also ignores whether Korean
    letters and accents are stored composed (NFC) or separate (NFD).
    """
    # For hidden files (starting with .), don't treat the first . as extension separator
    if filename.startswith('.') and filename.count('.') == 1:
        # Hidden file with no extension
        stem = filename
        suffix = ""
    elif '.' in filename:
        stem, suffix = filename.rsplit('.', 1)
        suffix = '.' + suffix
    else:
        stem = filename
        suffix = ""
    
    used_names = {_comparable(name) for name in taken}
    if target_dir.is_dir():
        used_names.update(_comparable(p.name) for p in target_dir.iterdir())

    counter = 1
    unique_name = filename
    while _comparable(unique_name) in used_names:
        unique_name = f"{stem}_{counter}{suffix}"
        counter += 1
    return unique_name