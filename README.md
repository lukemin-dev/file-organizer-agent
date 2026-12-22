# File Organizer Agent

[![CI](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml)

English | [한국어](README.ko.md) | [日本語](README.ja.md)

A command-line tool that sorts a messy folder, such as Downloads, by file type.

A tool that moves files is hard to undo once it goes wrong. So by default it only shows where each file would go, and nothing moves until you add `--apply`.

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
- If the name is already taken, the file gets a number, like `report_1.pdf`. Nothing is overwritten.
- If a file can't be moved, for example because another program has it open, it's skipped and reported. The rest still move.
- Every move is written to `logs/organizer.log`.

You can change the folders, extensions, and default target in `src/config.py`.

## Tests

```bash
pip install -r requirements.txt
python -m pytest
```

GitHub Actions runs the same tests. Steps for checking by hand are in [MANUAL_TESTING.md](MANUAL_TESTING.md).

## Not there yet

- Undo. If a file ends up in the wrong place, you have to move it back using the log.
- A config file for the sorting rules. For now you have to edit the code.

## How it was built

I built this with AI coding agents, one step at a time: plan, code, review, tests, docs.
