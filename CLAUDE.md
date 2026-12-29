# File Organizer Agent

폴더(기본값 `~/Downloads`) 바로 아래 파일을 확장자별 폴더로 옮기는 명령줄 도구. Python 3.7 이상, 표준 라이브러리만 사용한다(pytest는 테스트용).

## 명령

```bash
python -m src.main --target <폴더>                  # 계획만 보여 준다
python -m src.main --target <폴더> --apply          # 실제로 옮긴다
python -m src.main --target <폴더> --undo --apply   # 마지막 실행을 되돌린다
pip install -r requirements.txt
python -m pytest
```

저장소 루트에서 실행한다. `--target` 없이 `--apply`를 쓰면 진짜 다운로드 폴더가 바뀌므로 확인할 때는 임시 폴더를 쓴다.

## 구조

- `src/organizer.py`: 계획(`scan_and_plan`)과 이동(`execute`)
- `src/undo.py`: 되돌리기 기록과 복원
- `src/rules.py`: `--config` JSON 검사
- `src/utils.py`: 분류, 겹치지 않는 이름 / `src/config.py`: 기본 분류표

## 지킬 규칙

- `--apply` 없이는 대상 폴더를 바꾸지 않는다.
- 어떤 파일도 덮어쓰지 않는다. `rename()`은 Linux와 macOS에서 말없이 덮어쓰므로 직전에 `os.path.lexists()`로 확인한다.
- `shutil.move`를 쓰지 않는다. 복사로 넘어가면 잠긴 파일이 두 벌 남을 수 있다.
- 하나 옮길 때마다 바로 기록한다. 기록하지 못하면 그 파일을 되돌려 놓고 멈춘다.
- Ctrl+C는 파일 하나를 옮기고 기록까지 마친 뒤에 멈춘다(`until_ctrl_c`).
- 파일 하나가 실패해도 나머지는 계속 옮긴다.
- 기록 파일은 믿지 않는다. 폴더 밖을 가리키거나 깨진 줄이 있으면 아무것도 옮기지 않는다.
- README는 영어, 한국어, 일본어 세 개다. 동작이 바뀌면 함께 맞춘다.

## 함정

- 이름은 `_comparable()`로 비교한다. macOS는 대소문자와 한글 NFC/NFD 차이를 같은 파일로 본다.
- 링크는 `exists()`가 아니라 `lexists()`로 찾는다. 상대 경로 링크는 옮기면 끊어진다.
- root는 모든 폴더를 읽을 수 있어서 `test_target_directory_with_no_read_permission`을 건너뛴다.
- 실행할 때마다 저장소의 `logs/organizer.log`에 쓴다. 테스트에서는 `setup_logging`을 patch한다.
- `.agent/`는 외부에서 가져온 에이전트 자료이며 제품 코드가 아니다.
