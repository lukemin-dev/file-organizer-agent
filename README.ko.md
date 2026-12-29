# File Organizer Agent

[![CI](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml)

[English](README.md) | 한국어 | [日本語](README.ja.md)

다운로드 폴더처럼 파일이 뒤섞인 폴더를 종류별로 나눠 주는 명령줄 도구입니다.

파일을 옮기는 프로그램은 한번 잘못 돌리면 되돌리기 어렵습니다. 그래서 그냥 실행하면 어디로 옮길지만 보여 주고, `--apply`를 붙여야 실제로 옮깁니다. 옮긴 결과가 마음에 들지 않으면 `--undo`로 되돌립니다.

## 사용법

Python 3.7 이상이면 됩니다. 따로 설치할 패키지는 없습니다.

```bash
git clone https://github.com/lukemin-dev/file-organizer-agent.git
cd file-organizer-agent

# 다운로드 폴더를 어떻게 나눌지 보기
python -m src.main

# 다른 폴더로 해 보기
python -m src.main --target ~/Desktop/자료

# 실제로 옮기기
python -m src.main --target ~/Desktop/자료 --apply

# 마지막에 옮긴 파일을 되돌리면 어떻게 되는지 보기
python -m src.main --target ~/Desktop/자료 --undo

# 실제로 되돌리기
python -m src.main --target ~/Desktop/자료 --undo --apply
```

결과는 이렇게 나옵니다. (시간이 찍힌 로그 줄은 뺐습니다.)

```text
Planned to organize 6 files:
  PDF: 1 files
  Images: 1 files
  Data: 1 files
  Docs: 1 files
  Archives: 1 files
  Code: 1 files

Would move 보고서.pdf to PDF/보고서_1.pdf
Would move photo.jpg to Images/photo.jpg
Would move data.csv to Data/data.csv
...
```

## 나누는 기준

| 폴더 | 확장자 |
|---|---|
| PDF | pdf |
| Slides | pptx, ppt, odp |
| Docs | docx, doc, odt, txt |
| Images | jpg, jpeg, png, gif, bmp, tiff |
| Installers | exe, msi, dmg, pkg |
| Archives | zip, rar, 7z, tar, gz |
| Code | py, js, html, css, java, cpp, c, h |
| Data | csv, xlsx, xls, json, xml |
| Others | 나머지 |

- 하위 폴더 안에 있는 파일은 건드리지 않습니다.
- `.DS_Store`처럼 점으로 시작하는 숨김 파일도 그대로 둡니다.
- `.crdownload`나 `.part`처럼 아직 받는 중인 파일도 그대로 둡니다.
- 옮길 곳에 같은 이름이 있으면 `보고서_1.pdf`처럼 번호를 붙입니다. 덮어쓰지 않습니다.
- 다른 프로그램이 쓰고 있어서 옮기지 못한 파일은 건너뛰고 알려 줍니다. 나머지는 계속 옮깁니다.
- 무엇을 어디로 옮겼는지는 `logs/organizer.log`에 남습니다.

### 기준 바꾸기

원하는 폴더 이름과 확장자를 JSON 파일에 적고 `--config`로 넘깁니다.

```json
{
  "영수증": ["pdf"],
  "사진": ["jpg", "png", "heic"],
  "동영상": ["mp4", "mov"]
}
```

```bash
python -m src.main --target ~/Desktop/자료 --config rules.json
```

```text
Would move beach.heic to 사진/beach.heic
Would move 영수증.pdf to 영수증/영수증.pdf
Would move clip.mp4 to 동영상/clip.mp4
Would move notes.txt to Others/notes.txt
```

- 위의 표 대신 이 파일에 적은 기준만 씁니다. 적지 않은 확장자는 `Others`로 갑니다. 받는 중인 파일은 이때도 그대로 두지만, `part`처럼 확장자를 직접 적으면 옮깁니다.
- `jpg`와 `.JPG`는 같은 뜻입니다.
- 한 확장자를 두 폴더에 적는 것처럼 파일이 잘못됐으면, 무엇이 틀렸는지 알려 주고 아무것도 옮기지 않습니다.

`--target`을 쓰지 않았을 때 정리할 폴더는 `src/config.py`에 있습니다.

## 되돌리기

`--undo`는 마지막 `--apply`로 옮긴 파일을 원래 자리에 돌려놓습니다. 이때도 그냥 실행하면 보여 주기만 하고, `--apply`를 붙여야 실제로 옮깁니다.

```text
Moved PDF/보고서_1.pdf back to 보고서.pdf
Skipped Images/photo.jpg: photo.jpg already exists
Moved Data/data.csv back to data.csv
...
Removed the empty folder Data
```

- 원래 자리에 같은 이름의 파일이 새로 생겼거나 옮긴 파일이 없어졌으면 건너뛰고 알려 줍니다. 덮어쓰지 않습니다.
- 건너뛴 파일은 기록에 남습니다. 자리를 비우고 다시 실행하면 그 파일만 되돌립니다. 모두 되돌린 뒤에는 `Nothing to undo.`라고 나옵니다.
- 기록은 정리한 폴더 안의 `.file-organizer-undo.jsonl`에 있어서 폴더마다 따로 되돌릴 수 있습니다. 다음에 `--apply`로 파일을 옮기면 새 기록으로 바뀝니다.
- 파일을 하나 옮길 때마다 바로 적습니다. 도중에 멈춰도 그때까지 옮긴 파일은 되돌릴 수 있습니다.
- 정리하면서 새로 만든 폴더는 옮긴 파일을 모두 되돌려서 비면 지웁니다. 다른 파일이 들어 있거나 전부터 있던 폴더는 그대로 둡니다.

## 테스트

```bash
pip install -r requirements.txt
python -m pytest
```

GitHub Actions에서도 같은 테스트를 돌립니다. 손으로 확인하는 방법은 [MANUAL_TESTING.md](MANUAL_TESTING.md)에 있습니다.

## 만든 방법

AI 코딩 에이전트와 함께 만들었습니다. 계획, 구현, 검토, 테스트, 문서를 단계로 나눠 진행했습니다.

## 라이선스

MIT
