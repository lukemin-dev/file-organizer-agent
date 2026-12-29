# File Organizer Agent

[![CI](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml)

English | [한국어](README.ko.md) | [日本語](README.ja.md)

A command-line tool that sorts a messy folder, such as Downloads, by file type.

A tool that moves files is hard to undo once it goes wrong. So by default it only shows where each file would go, and nothing moves until you add `--apply`. If you don't like the result, `--undo` puts the files back.

## Usage

You need Python 3.7 or later. There are no packages to install.

```bash
git clone https://github.com/lukemin-dev/file-organizer-agent.git
cd file-organizer-agent

# See how it would sort your Downloads folder
python -m src.main

# Try another folder
python -m src.main --target ~/Desktop/files

# Move the files
python -m src.main --target ~/Desktop/files --apply

# See what undoing the last run would do
python -m src.main --target ~/Desktop/files --undo

# Put the files back
python -m src.main --target ~/Desktop/files --undo --apply
```

The output looks like this. I left out the timestamped log lines.

```text
Planned to organize 6 files:
  PDF: 1 files
  Images: 1 files
  Data: 1 files
  Docs: 1 files
  Archives: 1 files
  Code: 1 files

Would move report.pdf to PDF/report_1.pdf
Would move photo.jpg to Images/photo.jpg
Would move data.csv to Data/data.csv
...
```

## How it sorts

| Folder | Extensions |
|---|---|
| PDF | pdf |
| Slides | pptx, ppt, odp |
| Docs | docx, doc, odt, txt |
| Images | jpg, jpeg, png, gif, bmp, tiff |
| Installers | exe, msi, dmg, pkg |
| Archives | zip, rar, 7z, tar, gz |
| Code | py, js, html, css, java, cpp, c, h |
| Data | csv, xlsx, xls, json, xml |
| Others | everything else |

- Files inside subfolders are left alone.
- So are hidden files, such as `.DS_Store`.
- So are files that are still being downloaded, such as `.crdownload` and `.part`.
- If the name is already taken, the file gets a number, like `report_1.pdf`. Nothing is overwritten.
- If a file can't be moved, for example because another program has it open, it's skipped and reported. The rest still move.
- Every move is written to `logs/organizer.log`.

### Your own rules

Write the folders and extensions you want in a JSON file and pass it with `--config`.

```json
{
  "Invoices": ["pdf"],
  "Photos": ["jpg", "png", "heic"],
  "Videos": ["mp4", "mov"]
}
```

```bash
python -m src.main --target ~/Desktop/files --config rules.json
```

```text
Would move bill.pdf to Invoices/bill.pdf
Would move beach.heic to Photos/beach.heic
Would move clip.mp4 to Videos/clip.mp4
Would move notes.txt to Others/notes.txt
```

- These rules are used instead of the table above. Extensions they don't list go to `Others`. Unfinished downloads still stay, but they are moved if you list their extension, such as `part`.
- `jpg` and `.JPG` mean the same.
- If the file has a mistake, such as one extension under two folders, the program says what is wrong and moves nothing.

The default target folder is set in `src/config.py`.

## Undo

`--undo` puts back the files that the last `--apply` run moved. Like a normal run, it only shows the plan until you add `--apply`.

```text
Moved PDF/report_1.pdf back to report.pdf
Skipped Images/photo.jpg: photo.jpg already exists
Moved Data/data.csv back to data.csv
...
Removed the empty folder Data
```

- If a new file has taken the old name, or the sorted file is gone, it's skipped and reported. Nothing is overwritten.
- Skipped files stay on record. Free the old name and run it again, and only those files are put back. Once everything is back, it says `Nothing to undo.`
- The record is `.file-organizer-undo.jsonl` in the sorted folder, so each folder can be undone separately. The next `--apply` that moves files replaces it.
- Each move is recorded as it happens. If you stop a run halfway, you can still undo what it has moved.
- A folder that the run made is removed once all its files are back and nothing else is in it. Folders that were already there stay, even if they are empty.

## Tests

```bash
pip install -r requirements.txt
python -m pytest
```

GitHub Actions runs the same tests. Steps for checking by hand are in [MANUAL_TESTING.md](MANUAL_TESTING.md).

## How it was built

I built this with AI coding agents, one step at a time: plan, code, review, tests, docs.
