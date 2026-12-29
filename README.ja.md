# File Organizer Agent

[![CI](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/lukemin-dev/file-organizer-agent/actions/workflows/ci.yml)

[English](README.md) | [한국어](README.ko.md) | 日本語

ダウンロードフォルダのように、いろいろなファイルが混ざったフォルダを種類ごとに分けるコマンドラインツールです。

ファイルを動かすプログラムは、一度まちがえると元に戻すのが大変です。そのため、普通に実行しただけではどこへ移すかを表示するだけで、`--apply` を付けたときだけ実際に移動します。結果が気に入らなければ、`--undo` で元に戻せます。

## 使い方

Python 3.7以上で動きます。追加で入れるパッケージはありません。

```bash
git clone https://github.com/lukemin-dev/file-organizer-agent.git
cd file-organizer-agent

# ダウンロードフォルダをどう分けるか見る
python -m src.main

# 別のフォルダで試す
python -m src.main --target ~/Desktop/資料

# 実際に移動する
python -m src.main --target ~/Desktop/資料 --apply

# 最後に移したファイルを戻すとどうなるか見る
python -m src.main --target ~/Desktop/資料 --undo

# 実際に元に戻す
python -m src.main --target ~/Desktop/資料 --undo --apply
```

実行すると次のように表示されます。（時刻付きのログの行は省きました。）

```text
Planned to organize 6 files:
  PDF: 1 files
  Images: 1 files
  Data: 1 files
  Docs: 1 files
  Archives: 1 files
  Code: 1 files

Would move 報告書.pdf to PDF/報告書_1.pdf
Would move photo.jpg to Images/photo.jpg
Would move data.csv to Data/data.csv
...
```

## 分け方

| フォルダ | 拡張子 |
|---|---|
| PDF | pdf |
| Slides | pptx, ppt, odp |
| Docs | docx, doc, odt, txt |
| Images | jpg, jpeg, png, gif, bmp, tiff |
| Installers | exe, msi, dmg, pkg |
| Archives | zip, rar, 7z, tar, gz |
| Code | py, js, html, css, java, cpp, c, h |
| Data | csv, xlsx, xls, json, xml |
| Others | それ以外 |

- サブフォルダの中のファイルには触りません。
- `.DS_Store` のように点で始まる隠しファイルもそのまま残します。
- `.crdownload` や `.part` のような、まだダウンロード中のファイルもそのまま残します。
- 移動先に同じ名前があれば、`報告書_1.pdf` のように番号を付けます。上書きはしません。
- ほかのプログラムが使っていて移せないファイルは、飛ばして知らせます。残りはそのまま移します。
- 何をどこへ移したかは `logs/organizer.log` に残ります。

### 分け方を変える

好きなフォルダ名と拡張子をJSONファイルに書いて、`--config` で渡します。

```json
{
  "領収書": ["pdf"],
  "写真": ["jpg", "png", "heic"],
  "動画": ["mp4", "mov"]
}
```

```bash
python -m src.main --target ~/Desktop/資料 --config rules.json
```

```text
Would move 領収書.pdf to 領収書/領収書.pdf
Would move beach.heic to 写真/beach.heic
Would move clip.mp4 to 動画/clip.mp4
Would move notes.txt to Others/notes.txt
```

- 上の表の代わりに、このファイルに書いた分け方だけを使います。書いていない拡張子は `Others` に入ります。ダウンロード中のファイルはこのときもそのまま残しますが、`part` のように拡張子を書けば移します。
- `jpg` と `.JPG` は同じ意味です。
- 1つの拡張子を2つのフォルダに書くなど、ファイルにまちがいがあるときは、どこがまちがっているかを知らせて何も移しません。

`--target` を付けないときに分けるフォルダは `src/config.py` にあります。

## 元に戻す

`--undo` は、最後の `--apply` で移したファイルを元の場所に戻します。このときも普通に実行しただけでは表示するだけで、`--apply` を付けたときだけ実際に移動します。

```text
Moved PDF/報告書_1.pdf back to 報告書.pdf
Skipped Images/photo.jpg: photo.jpg already exists
Moved Data/data.csv back to data.csv
...
Removed the empty folder Data
```

- 元の場所に同じ名前の新しいファイルがあるときや、移したファイルがなくなっているときは、飛ばして知らせます。上書きはしません。
- 飛ばしたファイルは記録に残ります。元の場所を空けてもう一度実行すると、そのファイルだけを戻します。すべて戻したあとは `Nothing to undo.` と表示されます。
- 記録は分けたフォルダの中の `.file-organizer-undo.jsonl` にあるので、フォルダごとに戻せます。次に `--apply` でファイルを移すと、新しい記録に置き換わります。
- ファイルを1つ移すたびにすぐ書き込みます。途中で止めても、そこまでに移したファイルは戻せます。
- 分けるときに新しく作ったフォルダは、移したファイルをすべて戻して空になれば消します。ほかのファイルが入っているフォルダや、前からあったフォルダはそのまま残します。

## テスト

```bash
pip install -r requirements.txt
python -m pytest
```

GitHub Actionsでも同じテストを動かしています。手で確認する手順は [MANUAL_TESTING.md](MANUAL_TESTING.md) にあります。

## 作り方

AIコーディングエージェントと一緒に作りました。計画、実装、レビュー、テスト、文書の順に、段階を分けて進めました。

## ライセンス

MIT
