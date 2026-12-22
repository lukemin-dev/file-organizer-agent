import pytest
from pathlib import Path
from unittest.mock import patch
from src.main import main

RECORD = ".file-organizer-undo.jsonl"

def run(target, *options):
    """Run the program as if it was started from the command line."""
    with patch("sys.argv", ["main.py", "--target", str(target), *options]):
        with patch("src.main.setup_logging"):  # Prevent log file creation
            main()

def contents(folder):
    """Map every file under the folder, except the undo record, to its text."""
    return {
        path.relative_to(folder).as_posix(): path.read_text()
        for path in folder.rglob("*")
        if path.is_file() and path.name != RECORD
    }

def folders(folder):
    """List the names of the folders directly inside."""
    return sorted(path.name for path in folder.iterdir() if path.is_dir())

class TestUndo:
    def test_undo_puts_every_file_back(self, sample_files):
        """Sorting and then undoing gives the same files as before."""
        before = contents(sample_files)

        run(sample_files, "--apply")
        assert contents(sample_files) != before

        run(sample_files, "--undo", "--apply")
        assert contents(sample_files) == before

    def test_undo_only_shows_the_plan_without_apply(self, temp_dir, capsys):
        """--undo alone moves nothing and can be repeated."""
        (temp_dir / "report.pdf").write_text("content")
        run(temp_dir, "--apply")

        for _ in range(2):
            capsys.readouterr()
            run(temp_dir, "--undo")
            assert "Would move PDF/report.pdf back to report.pdf" in capsys.readouterr().out
            assert contents(temp_dir) == {"PDF/report.pdf": "content"}

    def test_undo_gives_the_original_name_back(self, temp_dir):
        """A file that was numbered while sorting loses the number again."""
        (temp_dir / "PDF").mkdir()
        (temp_dir / "PDF" / "report.pdf").write_text("sorted long ago")
        (temp_dir / "report.pdf").write_text("new")
        run(temp_dir, "--apply")
        assert (temp_dir / "PDF" / "report_1.pdf").read_text() == "new"

        run(temp_dir, "--undo", "--apply")

        assert contents(temp_dir) == {"PDF/report.pdf": "sorted long ago", "report.pdf": "new"}

    def test_undo_never_overwrites(self, temp_dir, capsys):
        """A new file with the old name stays, and undo works once it is out of the way."""
        (temp_dir / "report.pdf").write_text("sorted")
        (temp_dir / "table.csv").write_text("table")
        run(temp_dir, "--apply")
        (temp_dir / "report.pdf").write_text("downloaded later")

        run(temp_dir, "--undo", "--apply")

        assert "Skipped PDF/report.pdf: report.pdf already exists" in capsys.readouterr().out
        assert contents(temp_dir) == {
            "PDF/report.pdf": "sorted",
            "report.pdf": "downloaded later",
            "table.csv": "table",
        }

        (temp_dir / "report.pdf").unlink()
        run(temp_dir, "--undo", "--apply")
        assert contents(temp_dir) == {"report.pdf": "sorted", "table.csv": "table"}

    def test_undo_skips_a_file_that_is_gone(self, temp_dir, capsys):
        """A deleted file is reported and the others are still put back."""
        (temp_dir / "report.pdf").write_text("report")
        (temp_dir / "table.csv").write_text("table")
        run(temp_dir, "--apply")
        (temp_dir / "PDF" / "report.pdf").unlink()

        run(temp_dir, "--undo", "--apply")

        assert "Skipped PDF/report.pdf: the file is gone" in capsys.readouterr().out
        assert contents(temp_dir) == {"table.csv": "table"}

    def test_undo_continues_when_a_file_cannot_be_moved(self, temp_dir, capsys):
        """One locked file should not stop the others, and it can be tried again."""
        (temp_dir / "locked.jpg").write_text("photo")
        (temp_dir / "table.csv").write_text("table")
        run(temp_dir, "--apply")

        real_rename = Path.rename

        def rename(self, target):
            if self.name == "locked.jpg":
                raise PermissionError("file is in use")
            return real_rename(self, target)

        with patch.object(Path, "rename", rename):
            run(temp_dir, "--undo", "--apply")
        assert "Skipped Images/locked.jpg: file is in use" in capsys.readouterr().out
        assert contents(temp_dir) == {"Images/locked.jpg": "photo", "table.csv": "table"}

        run(temp_dir, "--undo", "--apply")
        assert contents(temp_dir) == {"locked.jpg": "photo", "table.csv": "table"}

    def test_second_undo_has_nothing_to_do(self, temp_dir, capsys):
        """Undo does not touch a file that was put back and then sorted by hand."""
        (temp_dir / "report.pdf").write_text("content")
        run(temp_dir, "--apply")
        run(temp_dir, "--undo", "--apply")
        (temp_dir / "PDF").mkdir()
        (temp_dir / "report.pdf").rename(temp_dir / "PDF" / "report.pdf")
        capsys.readouterr()

        run(temp_dir, "--undo", "--apply")

        assert "Nothing to undo." in capsys.readouterr().out
        assert contents(temp_dir) == {"PDF/report.pdf": "content"}

    def test_undo_without_an_earlier_run(self, temp_dir, capsys):
        """A folder that was never sorted has nothing to undo."""
        (temp_dir / "report.pdf").write_text("content")

        run(temp_dir, "--undo", "--apply")

        assert "Nothing to undo." in capsys.readouterr().out
        assert contents(temp_dir) == {"report.pdf": "content"}

    def test_undo_covers_only_the_last_run(self, temp_dir):
        """Files from an older run stay sorted."""
        (temp_dir / "old.pdf").write_text("old")
        run(temp_dir, "--apply")
        (temp_dir / "new.pdf").write_text("new")
        run(temp_dir, "--apply")

        run(temp_dir, "--undo", "--apply")

        assert contents(temp_dir) == {"PDF/old.pdf": "old", "new.pdf": "new"}

    def test_runs_that_move_nothing_keep_the_record(self, temp_dir):
        """A dry run or a second --apply in a row must not lose the undo."""
        (temp_dir / "report.pdf").write_text("content")
        run(temp_dir, "--apply")
        run(temp_dir, "--apply")
        run(temp_dir)

        run(temp_dir, "--undo", "--apply")

        assert contents(temp_dir) == {"report.pdf": "content"}

    def test_an_interrupted_run_can_be_undone(self, temp_dir):
        """After Ctrl+C the files moved so far can be put back."""
        for name in ["a.pdf", "b.pdf", "c.pdf"]:
            (temp_dir / name).write_text(name)
        before = contents(temp_dir)

        real_rename = Path.rename
        moved = []

        def rename(self, target):
            if len(moved) == 2:
                raise KeyboardInterrupt
            moved.append(self.name)
            return real_rename(self, target)

        with patch.object(Path, "rename", rename):
            with pytest.raises(KeyboardInterrupt):
                run(temp_dir, "--apply")
        assert contents(temp_dir) != before

        run(temp_dir, "--undo", "--apply")
        assert contents(temp_dir) == before

    def test_a_run_stops_when_it_cannot_be_recorded(self, temp_dir, capsys):
        """Nothing is moved if it could not be undone, for example on a full disk."""
        (temp_dir / "report.pdf").write_text("report")
        (temp_dir / "table.csv").write_text("table")
        (temp_dir / RECORD).mkdir()  # A folder in its place makes writing the record fail

        run(temp_dir, "--apply")

        assert "Stopped, because the undo record could not be written" in capsys.readouterr().out
        assert contents(temp_dir) == {"report.pdf": "report", "table.csv": "table"}

    def test_an_interrupted_undo_can_be_continued(self, temp_dir, capsys):
        """Undo after Ctrl+C carries on with the files that are left."""
        for name in ["a.pdf", "b.pdf", "c.pdf"]:
            (temp_dir / name).write_text(name)
        before = contents(temp_dir)
        run(temp_dir, "--apply")

        real_rename = Path.rename
        moved = []

        def rename(self, target):
            if moved:
                raise KeyboardInterrupt
            moved.append(self.name)
            return real_rename(self, target)

        with patch.object(Path, "rename", rename):
            with pytest.raises(KeyboardInterrupt):
                run(temp_dir, "--undo", "--apply")

        capsys.readouterr()
        run(temp_dir, "--undo", "--apply")
        assert "Skipped" not in capsys.readouterr().out
        assert contents(temp_dir) == before

    def test_undo_puts_a_link_back(self, temp_dir):
        """A relative link points nowhere from the new folder, but it is still there."""
        (temp_dir / "papers").mkdir()
        (temp_dir / "papers" / "paper.pdf").write_text("content")
        link = temp_dir / "link.pdf"
        try:
            link.symlink_to(Path("papers") / "paper.pdf")
        except OSError as exc:
            pytest.skip(f"Symlink creation is not available in this environment: {exc}")

        run(temp_dir, "--apply")
        assert not link.exists()

        run(temp_dir, "--undo", "--apply")
        assert link.read_text() == "content"

    def test_undo_removes_the_folders_that_the_run_made(self, temp_dir, capsys):
        """The folder looks like before, and one that was already there stays."""
        (temp_dir / "Data").mkdir()
        (temp_dir / "report.pdf").write_text("report")
        (temp_dir / "table.csv").write_text("table")
        run(temp_dir, "--apply")

        run(temp_dir, "--undo")
        assert "Would remove the empty folder PDF" in capsys.readouterr().out
        assert folders(temp_dir) == ["Data", "PDF"]

        run(temp_dir, "--undo", "--apply")
        output = capsys.readouterr().out
        assert "Removed the empty folder PDF" in output
        assert "folder Data" not in output
        assert folders(temp_dir) == ["Data"]

    def test_undo_keeps_a_new_folder_that_is_in_use(self, temp_dir, capsys):
        """Something else was put into the folder after sorting."""
        (temp_dir / "report.pdf").write_text("report")
        run(temp_dir, "--apply")
        (temp_dir / "PDF" / "added later.pdf").write_text("later")

        run(temp_dir, "--undo")
        run(temp_dir, "--undo", "--apply")

        assert "folder PDF" not in capsys.readouterr().out
        assert contents(temp_dir) == {"PDF/added later.pdf": "later", "report.pdf": "report"}

    def test_a_new_folder_goes_with_its_last_file(self, temp_dir, capsys):
        """The folder waits for a skipped file and is removed by the next undo."""
        for name in ["a.pdf", "b.pdf"]:
            (temp_dir / name).write_text(name)
        run(temp_dir, "--apply")
        (temp_dir / "b.pdf").write_text("in the way")

        run(temp_dir, "--undo")
        run(temp_dir, "--undo", "--apply")
        assert "folder PDF" not in capsys.readouterr().out
        assert folders(temp_dir) == ["PDF"]

        (temp_dir / "b.pdf").unlink()
        run(temp_dir, "--undo", "--apply")
        assert folders(temp_dir) == []
        assert contents(temp_dir) == {"a.pdf": "a.pdf", "b.pdf": "b.pdf"}

    def test_undo_keeps_a_folder_from_an_older_run(self, temp_dir):
        """The folder existed before the last run, so undoing that run leaves it."""
        (temp_dir / "old.pdf").write_text("old")
        run(temp_dir, "--apply")
        (temp_dir / "PDF" / "old.pdf").unlink()
        (temp_dir / "new.pdf").write_text("new")
        run(temp_dir, "--apply")

        run(temp_dir, "--undo", "--apply")

        assert folders(temp_dir) == ["PDF"]

    def test_a_record_without_folder_details_still_works(self, temp_dir):
        """Older records do not say who made the folder, so it stays."""
        (temp_dir / "PDF").mkdir()
        (temp_dir / "PDF" / "report_1.pdf").write_text("report")
        (temp_dir / RECORD).write_text('["report.pdf", "PDF", "report_1.pdf"]\n')

        run(temp_dir, "--undo", "--apply")

        assert contents(temp_dir) == {"report.pdf": "report"}
        assert folders(temp_dir) == ["PDF"]

    @pytest.mark.parametrize("line", [
        '["../report.pdf", "PDF", "report.pdf"]',
        '["report.pdf", "..", "report.pdf"]',
        '["report.pdf", "PDF/../..", "report.pdf"]',
        '["report.pdf", "PDF"]',
        '[1, 2, 3]',
        '7',
        'not json',
    ])
    def test_a_bad_record_moves_nothing(self, temp_dir, capsys, line):
        """The record may be damaged or point outside the folder."""
        target = temp_dir / "downloads"
        target.mkdir()
        (target / "good.pdf").write_text("good")
        (target / "report.pdf").write_text("report")
        run(target, "--apply")
        with open(target / RECORD, "a", encoding="utf-8") as record:
            record.write(line + "\n")
        before = contents(temp_dir)

        run(target, "--undo", "--apply")

        assert "the undo record could not be read" in capsys.readouterr().out
        assert contents(temp_dir) == before
