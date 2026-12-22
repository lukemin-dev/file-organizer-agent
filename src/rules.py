import json
from pathlib import Path
from typing import Dict, List
from src.utils import is_plain_name

def load_rules(path: Path) -> Dict[str, List[str]]:
    """Read sorting rules from a JSON file such as {"Photos": ["jpg", "png"]}.

    Raises ValueError with a message for the user if the file cannot be used.
    """
    try:
        # utf-8-sig also reads files that Windows Notepad saved with a byte order mark
        rules = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise ValueError(f"cannot read {path}: {error.strerror}")
    except ValueError as error:
        raise ValueError(f"{path} is not valid JSON: {error}")

    if not isinstance(rules, dict) or not rules:
        raise ValueError(f'{path} must list folders and their extensions, like {{"Photos": ["jpg", "png"]}}')

    categories = {}
    folder_of = {}
    for folder, extensions in rules.items():
        if not is_plain_name(folder):
            raise ValueError(f'{path}: "{folder}" cannot be a folder name')
        if not isinstance(extensions, list):
            raise ValueError(f'{path}: "{folder}" needs a list of extensions, like ["jpg", "png"]')

        categories[folder] = []
        for value in extensions:
            extension = value.lower().lstrip(".") if isinstance(value, str) else ""
            # Only the part after the last dot is compared, so "tar.gz" would never match
            if not extension or "." in extension:
                shown = json.dumps(value, ensure_ascii=False)
                raise ValueError(f'{path}: {shown} under "{folder}" is not an extension like "jpg"')
            if folder_of.setdefault(extension, folder) != folder:
                raise ValueError(
                    f'{path}: "{extension}" is listed under both "{folder_of[extension]}" and "{folder}"'
                )
            categories[folder].append(extension)
    return categories
