import logging
import pytest
from pathlib import Path
from unittest.mock import patch
from src.main import setup_logging
from src.organizer import FileOrganizer

class TestFileOrganizer:
    def test_init(self, temp_dir):
        """Test FileOrganizer initialization."""
        organizer = FileOrganizer(temp_dir, dry_run=True)
        assert organizer.target_dir == temp_dir
        assert organizer.dry_run is True
        assert organizer.actions == []

    def test_setup_logging_creates_missing_log_directory(self, temp_dir):
        """Test setup_logging creates the log directory before opening the file."""
        log_file = temp_dir / "nested" / "logs" / "organizer.log"

        setup_logging(log_file)

        assert log_file.parent.exists()
        assert log_file.parent.is_dir()

        root_logger = logging.getLogger()
        for handler in list(root_logger.handlers):
            if isinstance(handler, logging.FileHandler) and handler.baseFilename == str(log_file):
                handler.close()
                root_logger.removeHandler(handler)

    def test_scan_and_plan_nonexistent_directory(self, temp_dir):
        """Test scan_and_plan with nonexistent directory."""
        nonexistent = temp_dir / "nonexistent"
        organizer = FileOrganizer(nonexistent, dry_run=True)

        with patch('src.organizer.logger') as mock_logger:
            organizer.scan_and_plan()
            mock_logger.warning.assert_called_once()
            assert organizer.actions == []

    def test_scan_and_plan_ignores_hidden_files(self, temp_dir):
        """Test that scan_and_plan ignores hidden files."""
        (temp_dir / "normal.pdf").write_text("content")
        (temp_dir / ".hidden.pdf").write_text("content")
        (temp_dir / ".DS_Store").write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=True)
        organizer.scan_and_plan()

        assert len(organizer.actions) == 1
        source, dest = organizer.actions[0]
        assert source.name == "normal.pdf"

    def test_scan_and_plan_with_files(self, sample_files):
        """Test scan_and_plan with sample files."""
        organizer = FileOrganizer(sample_files, dry_run=True)
        organizer.scan_and_plan()

        assert len(organizer.actions) == 10

        for source, dest in organizer.actions:
            assert isinstance(source, Path)
            assert isinstance(dest, Path)
            assert source.parent == sample_files
            assert dest.parent.parent == sample_files

    def test_plan_file_move_pdf(self, temp_dir):
        """Test _plan_file_move for PDF file."""
        pdf_file = temp_dir / "test.pdf"
        pdf_file.write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=True)
        organizer._plan_file_move(pdf_file)

        assert len(organizer.actions) == 1
        source, dest = organizer.actions[0]
        assert source == pdf_file
        assert dest.parent.name == "PDF"
        assert dest.name == "test.pdf"

    def test_plan_file_move_unknown_extension(self, temp_dir):
        """Test _plan_file_move for unknown extension."""
        unknown_file = temp_dir / "test.xyz"
        unknown_file.write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=True)
        organizer._plan_file_move(unknown_file)

        assert len(organizer.actions) == 1
        source, dest = organizer.actions[0]
        assert source == unknown_file
        assert dest.parent.name == "Others"
        assert dest.name == "test.xyz"

    def test_execute_dry_run(self, sample_files):
        """Test execute in dry run mode."""
        organizer = FileOrganizer(sample_files, dry_run=True)
        organizer.scan_and_plan()

        with patch('src.organizer.logger') as mock_logger:
            with patch('builtins.print') as mock_print:
                organizer.execute()

                assert mock_logger.info.call_count == len(organizer.actions)
                assert mock_print.call_count == len(organizer.actions)

                for source, _ in organizer.actions:
                    assert source.exists()

    def test_execute_real_move(self, sample_files):
        """Test execute with real moves."""
        organizer = FileOrganizer(sample_files, dry_run=False)
        organizer.scan_and_plan()

        with patch('src.organizer.logger') as mock_logger:
            with patch('builtins.print') as mock_print:
                organizer.execute()

                assert mock_logger.info.call_count == len(organizer.actions)
                assert mock_print.call_count == len(organizer.actions)

                for source, dest in organizer.actions:
                    assert not source.exists()
                    assert dest.exists()
                    assert dest.parent.exists()

    def test_get_summary_no_actions(self):
        """Test get_summary with no actions."""
        organizer = FileOrganizer(Path("/tmp"), dry_run=True)
        summary = organizer.get_summary()
        assert summary == "No files to organize."

    def test_scan_and_plan_permission_error(self, temp_dir):
        """Test scan_and_plan with permission error."""
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "file.txt").write_text("content")

        with patch.object(Path, 'iterdir', side_effect=PermissionError("Permission denied")):
            organizer = FileOrganizer(temp_dir, dry_run=True)
            with patch('src.organizer.logger') as mock_logger:
                organizer.scan_and_plan()
                mock_logger.error.assert_called_once()
                assert organizer.actions == []

    def test_execute_continues_when_a_file_cannot_be_moved(self, temp_dir, capsys):
        """One locked file should not stop the others."""
        for name in ["locked.jpg", "report.pdf", "table.csv"]:
            (temp_dir / name).write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=False)
        organizer.scan_and_plan()

        real_rename = Path.rename

        def rename(self, target):
            if self.name == "locked.jpg":
                raise PermissionError("file is in use")
            return real_rename(self, target)

        with patch.object(Path, "rename", rename):
            organizer.execute()

        assert (temp_dir / "locked.jpg").exists()
        assert (temp_dir / "PDF" / "report.pdf").exists()
        assert (temp_dir / "Data" / "table.csv").exists()
        assert "Could not move locked.jpg: file is in use" in capsys.readouterr().out

    def test_execute_never_overwrites_a_file_that_appeared_after_planning(self, temp_dir, capsys):
        """Something else may put a file into the folder between planning and moving."""
        for name in ["report.pdf", "table.csv"]:
            (temp_dir / name).write_text("new")
        organizer = FileOrganizer(temp_dir, dry_run=False)
        organizer.scan_and_plan()
        (temp_dir / "PDF").mkdir()
        (temp_dir / "PDF" / "report.pdf").write_text("already there")

        organizer.execute()

        assert (temp_dir / "PDF" / "report.pdf").read_text() == "already there"
        assert (temp_dir / "report.pdf").read_text() == "new"
        assert (temp_dir / "Data" / "table.csv").exists()
        assert "Could not move report.pdf: PDF/report.pdf already exists" in capsys.readouterr().out

    def test_unfinished_downloads_stay(self, temp_dir, capsys):
        """The browser still writes to them and could not finish if they were moved."""
        for name in ["movie.mp4.crdownload", "setup.exe.PART", "report.pdf"]:
            (temp_dir / name).write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=False)
        organizer.scan_and_plan()
        organizer.execute()

        assert (temp_dir / "movie.mp4.crdownload").exists()
        assert (temp_dir / "setup.exe.PART").exists()
        assert (temp_dir / "PDF" / "report.pdf").exists()
        assert "Skipped movie.mp4.crdownload: the download is not finished" in capsys.readouterr().out

    @pytest.mark.parametrize("folder", ["Models", "Others"])
    def test_own_rules_can_still_sort_part_files(self, temp_dir, folder):
        """An extension that the user lists is sorted, whatever it is."""
        (temp_dir / "wheel.part").write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=True, categories={folder: ["part"]})
        organizer.scan_and_plan()

        assert organizer.actions == [(temp_dir / "wheel.part", temp_dir / folder / "wheel.part")]

    def test_a_file_named_like_a_folder_is_moved_out_of_the_way(self, temp_dir):
        """A file called Docs must not keep the text files from getting a Docs folder."""
        for name in ["Docs", "notes.txt", "report.pdf"]:
            (temp_dir / name).write_text(name)

        # The order of iterdir() differs per system, so make sure that Docs does not come first by luck
        found = [temp_dir / name for name in ["notes.txt", "report.pdf", "Docs"]]
        organizer = FileOrganizer(temp_dir, dry_run=False)
        with patch.object(Path, "iterdir", lambda self: iter(found)):
            organizer.scan_and_plan()
        organizer.execute()

        assert (temp_dir / "Others" / "Docs").read_text() == "Docs"
        assert (temp_dir / "Docs" / "notes.txt").read_text() == "notes.txt"
        assert (temp_dir / "PDF" / "report.pdf").read_text() == "report.pdf"

    def test_a_file_named_others_does_not_stop_the_rest(self, temp_dir, capsys):
        """It would have to go into a folder with its own name, so it stays."""
        for name in ["Others", "report.pdf"]:
            (temp_dir / name).write_text(name)

        organizer = FileOrganizer(temp_dir, dry_run=False)
        organizer.scan_and_plan()
        organizer.execute()

        assert (temp_dir / "Others").read_text() == "Others"
        assert (temp_dir / "PDF" / "report.pdf").exists()
        assert "Could not move Others" in capsys.readouterr().out

    def test_execute_creates_category_directories(self, temp_dir):
        """Test that execute creates category directories."""
        pdf_file = temp_dir / "test.pdf"
        pdf_file.write_text("content")

        organizer = FileOrganizer(temp_dir, dry_run=False)
        organizer.scan_and_plan()
        organizer.execute()

        pdf_dir = temp_dir / "PDF"
        assert pdf_dir.exists()
        assert pdf_dir.is_dir()
        assert (pdf_dir / "test.pdf").exists()

    def test_execute_handles_existing_category_directory(self, temp_dir):
        """Test execute when category directory already exists."""
        pdf_dir = temp_dir / "PDF"
        pdf_dir.mkdir()
        existing_file = pdf_dir / "existing.pdf"
        existing_file.write_text("existing")

        new_pdf = temp_dir / "new.pdf"
        new_pdf.write_text("new")

        organizer = FileOrganizer(temp_dir, dry_run=False)
        organizer.scan_and_plan()
        organizer.execute()

        assert existing_file.exists()
        assert (pdf_dir / "new.pdf").exists()

    def test_get_summary_category_counts(self, temp_dir):
        """Test get_summary provides accurate category counts."""
        (temp_dir / "doc1.pdf").write_text("content")
        (temp_dir / "doc2.pdf").write_text("content")
        (temp_dir / "script.py").write_text("code")

        organizer = FileOrganizer(temp_dir, dry_run=True)
        organizer.scan_and_plan()
        summary = organizer.get_summary()

        assert "PDF: 2 files" in summary
        assert "Code: 1 files" in summary