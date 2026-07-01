# MimiKopi 🎵 — 楽曲を楽器ごとに分解して MIDI 化する Web アプリ

音楽ファイルをアップロードすると、AI が **楽器パートごとに音源を分離**し、それぞれを **MIDI（楽譜データ）に変換**して個別にダウンロードできる Web アプリケーションです。「耳コピ（MimiKopi）」を AI で支援することを目的としています。

クリプトン・フューチャー・メディア株式会社 人工知能エンジニアコース インターンシップ 応募用の成果物として作成しました。

---

## デモの流れ

```
音楽ファイル (mp3/wav)
      │  ① アップロード
      ▼
┌─────────────┐
│  Demucs     │  ② 音源分離（6パート）
│ htdemucs_6s │     vocals / drums / bass / other / guitar / piano
└─────────────┘
      │
      ▼
┌─────────────┐
│ Basic Pitch │  ③ 各パートを MIDI に変換
└─────────────┘
      │
      ▼
  ④ ブラウザで各パートの MIDI をダウンロード
```

---

## 使用技術

| レイヤー | 技術 | 役割 |
|---|---|---|
| 音源分離 | [Demucs](https://github.com/facebookresearch/demucs) (`htdemucs_6s`) | 曲を6つの楽器パートに分離 |
| MIDI 変換 | [Basic Pitch](https://github.com/spotify/basic-pitch) (Spotify) | 音声のピッチを検出して MIDI 化 |
| バックエンド | FastAPI + Uvicorn | API サーバー・非同期処理 |
| MIDI 操作 | pretty_midi | MIDI ファイルの生成 |
| フロントエンド | HTML + JavaScript (Vanilla) | UI・進捗ポーリング・結果表示 |

---

## ファイル構成

```
mimikopi/
├── main.py              # FastAPI サーバー本体（API の窓口・静的配信）
├── separation.py        # Demucs による音源分離処理
├── midi_conversion.py   # Basic Pitch による MIDI 変換処理
├── static/
│   ├── index.html       # フロントエンド UI
│   └── app.js           # アップロード・進捗ポーリング・結果表示
├── requirements.txt     # 依存ライブラリ（バージョン固定）
├── .gitignore
└── README.md
```

### 各ファイルの役割

- **main.py** … `/process`（アップロード受付）と `/status/{job_id}`（進捗確認）の2つの API を提供。重い分離処理は `BackgroundTasks` で非同期に実行し、フロントは `/status` をポーリングして進捗を取得する。
- **separation.py** … `demucs` をサブプロセスとして呼び出し、`htdemucs_6s` モデルで6パートに分離する。`sys.executable` を使うことで、サーバーと同じ仮想環境の Python で確実に実行する。
- **midi_conversion.py** … `basic_pitch` の `predict()` で wav を MIDI に変換する。
- **static/** … 画面。ファイルを選んで「解析開始」を押すと、完了までステータスを表示し、各パートの MIDI ダウンロードボタンを並べる。

---

## セットアップ

### 前提
- Python 3.10 系（3.11 以上では Demucs が不安定な場合があります）

### 手順

```bash
# 1. 仮想環境を作成して有効化
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (PowerShell)
# source .venv/bin/activate       # macOS / Linux

# 2. 依存ライブラリをインストール
pip install -r requirements.txt

# 3. サーバーを起動
uvicorn main:app --reload --port 8000
```

ブラウザで <http://localhost:8000> を開き、音楽ファイルをアップロードすれば解析が始まります。

> 初回のみ Demucs のモデル（約 1GB）が自動ダウンロードされます。
> 音源分離は CPU で 3〜10 分程度かかります（GPU があれば 1 分以内）。

---

## HTTPS で動かす場合（任意）

ローカル開発環境では [mkcert](https://github.com/FiloSottile/mkcert) で信頼された証明書を作成し、通信を暗号化できます。

```bash
mkcert -install                                   # ローカル認証局を登録
mkcert -cert-file certs/cert.pem -key-file certs/key.pem localhost 127.0.0.1 ::1
uvicorn main:app --port 8000 --ssl-keyfile certs/key.pem --ssl-certfile certs/cert.pem
```

> 本番環境では自己署名ではなく Let's Encrypt などの正式な証明書を、nginx 等のリバースプロキシで TLS 終端する構成を想定しています。

---

## 技術的に工夫した点・苦労した点

### 1. AI ライブラリのバージョン整合性
Demucs は `torch` / `torchaudio` / `numpy` のバージョンが噛み合わないと動作しません。最新版では Windows 未対応の `torchcodec` を要求したり、`numpy 2.x` と衝突したりする問題に直面しました。エラーログを1つずつ読み解き、**`torch==2.1.0` / `torchaudio==2.1.0` / `numpy<2`** の安定した組み合わせを特定して固定しました（`requirements.txt` に反映済み）。

### 2. 重い処理の非同期化
音源分離は数分かかるため、リクエストを同期処理にするとブラウザがタイムアウトします。`BackgroundTasks` でバックグラウンド実行し、フロントは `/status/{job_id}` を定期的にポーリングして進捗（分離中 / 変換中 / 完了）を表示する設計にしました。

### 3. サブプロセスの Python 実行環境
`demucs` をコマンドとして呼ぶ際、`"python"` だと仮想環境外の Python が使われて `No module named demucs` になる問題がありました。`sys.executable` を使い、サーバーと同一の Python で実行するように修正しました。

---

## 今後の改善案

- **楽譜表示**: 現状は MIDI ダウンロードまで。VexFlow / OpenSheetMusicDisplay を使い、ブラウザ上に五線譜を描画する。
- **ドラム精度**: Basic Pitch はピッチ検出ベースのため打楽器に弱い。ドラムは専用のドラム採譜モデルに置き換える。
- **ジョブ管理**: 現在はメモリ上の辞書で管理。実運用では Redis 等に置き換え、複数ユーザー・再起動に対応する。
- **GPU 対応**: CUDA 版 torch を使い、分離処理を高速化する。

---

## ライセンス / 参考

- Demucs — Meta AI Research
- Basic Pitch — Spotify

本アプリは上記 OSS を利用した学習・応募目的の成果物です。
