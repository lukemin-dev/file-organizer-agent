import pytest
from unittest.mock import patch
from src.main import main

def run(target, *options):
    """Run the program as if it was started from the command line."""
    with patch("sys.argv", ["main.py", "--target", str(target), *options]):
        with patch("src.main.setup_logging"):  # Prevent log file creation
            main()

@pytest.fixture
def downloads(temp_dir):
    """A folder with one file of each kind, next to where the rules file goes."""
    folder = temp_dir / "downloads"
    folder.mkdir()
    for name in ["beach.HEIC", "cat.jpg", "bill.pdf"]:
        (folder / name).write_text("content")
    return folder

class TestRules:
    def test_rules_replace_the_built_in_table(self, temp_dir, downloads):
        """Files go to the listed folders, and everything else goes to Others."""
        rules = temp_dir / "rules.json"
        rules.write_text('{"사진": ["jpg", "heic"]}', encoding="utf-8")

        run(downloads, "--config", str(rules), "--apply")

        assert (downloads / "사진" / "beach.HEIC").exists()
        assert (downloads / "사진" / "cat.jpg").exists()
        assert (downloads / "Others" / "bill.pdf").exists()

    def test_extensions_may_have_a_dot_and_capitals(self, temp_dir, downloads):
        """.JPG in the rules means the same as jpg."""
        rules = temp_dir / "rules.json"
        rules.write_text('{"Photos": [".JPG", "Heic"]}')

        run(downloads, "--config", str(rules), "--apply")

        assert (downloads / "Photos" / "beach.HEIC").exists()
        assert (downloads / "Photos" / "cat.jpg").exists()

    def test_rules_saved_by_windows_notepad(self, temp_dir, downloads):
        """Notepad can put a byte order mark in front of the text."""
        rules = temp_dir / "rules.json"
        rules.write_text('{"Photos": ["jpg"]}', encoding="utf-8-sig")

        run(downloads, "--config", str(rules), "--apply")

        assert (downloads / "Photos" / "cat.jpg").exists()

    def test_undo_does_not_need_the_rules(self, temp_dir, downloads):
        """Files sorted with own rules can be put back without the file."""
        rules = temp_dir / "rules.json"
        rules.write_text('{"Photos": ["jpg"]}')
        run(downloads, "--config", str(rules), "--apply")
        rules.unlink()

        run(downloads, "--undo", "--apply")

        assert (downloads / "cat.jpg").exists()

    @pytest.mark.parametrize("text, problem", [
        (None, "cannot read"),
        ('{"Photos": ["jpg"', "is not valid JSON"),
        ('["jpg"]', "must list folders and their extensions"),
        ('{}', "must list folders and their extensions"),
        ('{"Photos": "jpg"}', '"Photos" needs a list of extensions'),
        ('{"Photos": [7]}', '7 under "Photos" is not an extension'),
        ('{"Photos": ["."]}', '"." under "Photos" is not an extension'),
        ('{"Backups": ["tar.gz"]}', '"tar.gz" under "Backups" is not an extension'),
        ('{"../Photos": ["jpg"]}', '"../Photos" cannot be a folder name'),
        ('{"": ["jpg"]}', '"" cannot be a folder name'),
        ('{"Photos": ["jpg"], "Web": [".JPG"]}', '"jpg" is listed under both "Photos" and "Web"'),
    ])
    def test_a_bad_file_is_explained_and_moves_nothing(self, temp_dir, downloads, capsys, text, problem):
        """The message says what is wrong instead of sorting with half of the rules."""
        rules = temp_dir / "rules.json"
        if text is not None:
            rules.write_text(text)

        with pytest.raises(SystemExit) as exit_info:
            run(downloads, "--config", str(rules), "--apply")

        assert exit_info.value.code == 2
        message = capsys.readouterr().err
        assert problem in message
        assert str(rules) in message
        assert sorted(p.name for p in downloads.iterdir()) == ["beach.HEIC", "bill.pdf", "cat.jpg"]
