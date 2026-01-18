# pipe_stream 新機能実装計画 - サマリー

**プロジェクト**: pipe_stream AsyncProcess機能追加  
**作成日**: 2026年1月18日  
**ステータス**: 計画策定完了 → 承認待ち  
**予定期間**: 21日（3週間）

---

## エグゼクティブサマリー

### 目的

pipe_streamモジュールに以下4つの新機能を追加し、高度な非同期プロセス間通信を実現する：

1. **NDJSONパイプ通信インタフェース** - 構造化データのストリーミング
2. **大量データの自動フレーム分割** - 64KB超のデータ自動処理
3. **stdout/stderr統合ストリーム** - 2つのパイプ同時監視
4. **サブプロセス状態監視** - CPU/メモリ/スレッドのリアルタイム監視

### 新規追加コード量

| カテゴリ | 行数 |
|---------|------|
| Python実装 | 1,220行 |
| C++実装 | 1,900行 |
| テストコード | 1,570行 |
| ドキュメント | 1,700行 |
| サンプルコード | 800行 |
| **合計** | **7,190行** |

---

## 新機能概要

### 1. NDJSONパイプ通信インタフェース

**実装期間**: 3日

**主要機能**:
- `AsyncProcess.send_json(dict)` - JSONを1行で送信
- `AsyncProcess.read_ndjson()` - 1行ずつJSON受信

**技術仕様**:
- C++側: 高速行バッファリング（LineBuffer）
- Python側: json.dumps/loads統合
- 性能目標: 10MB/秒以上

**ファイル構成**:
```
pipe/source/async_process/ndjson_buffer.hpp/cpp
pipe_stream/ndjson.py
test/test_ndjson.py
```

---

### 2. 大量データの自動フレーム分割

**実装期間**: 4日

**主要機能**:
- `AsyncProcess.send_large_json(dict)` - 自動分割送信
- 64KB以上のデータを自動的に分割
- フレーム欠落検知・再構築

**技術仕様**:
- C++側: 高速分割・再構築（FrameSplitter/Assembler）
- Python側: プロトコル定義、エラーハンドリング
- 性能目標: 1GB処理5秒以内

**フレーム構造**:
```json
{
  "type": "frame",
  "message_id": "uuid",
  "index": 0,
  "total": 10,
  "payload": "..."
}
```

**ファイル構成**:
```
pipe/source/async_process/frame_splitter.hpp/cpp
pipe/source/async_process/frame_assembler.hpp/cpp
pipe_stream/framing.py
test/test_framing.py
```

---

### 3. stdout/stderr統合ストリーム処理

**実装期間**: 3日

**主要機能**:
- `AsyncProcess.stream()` - 統合イベントストリーム
- タイムスタンプによる順序保証
- デッドロック防止機構

**技術仕様**:
- C++側: 高精度タイムスタンプ、優先度キュー（StreamMerger）
- Python側: asyncioタスク管理、イベント統合
- デッドロック対策: 非同期読み取り、バッファリング

**イベント構造**:
```python
@dataclass
class StreamEvent:
    channel: Literal["stdout", "stderr"]
    timestamp: float
    data: str
```

**ファイル構成**:
```
pipe/source/async_process/stream_merger.hpp/cpp
pipe_stream/stream.py
test/test_stream.py
```

---

### 4. サブプロセス状態監視

**実装期間**: 4日

**主要機能**:
- `AsyncProcess.watch_status(interval=1.0)` - 状態監視
- CPU使用率、メモリ使用量、スレッド数
- 閾値超過イベント（on_high_memory等）

**技術仕様**:
- C++側: OS API直接呼び出し（Windows/Linux/macOS）
- Python側: asyncio統合、イベントハンドリング
- 監視項目: CPU/メモリ/スレッド/I/O

**Windows API**:
- GetProcessMemoryInfo
- GetProcessTimes
- GetProcessIoCounters

**Linux/macOS**:
- /proc/<pid>/stat
- /proc/<pid>/io
- getrusage

**ファイル構成**:
```
pipe/source/async_process/process_monitor.hpp/cpp
pipe/source/async_process/process_monitor_win.cpp
pipe/source/async_process/process_monitor_unix.cpp
pipe_stream/monitor.py
test/test_monitor.py
```

---

## 統合API

### AsyncProcessクラス

**実装期間**: 3日（フェーズ5）

```python
# プロセス起動
proc = await AsyncProcess.create(
    cmd=["python", "worker.py"],
    ndjson=True,
    auto_frame=True,
    monitor=True
)

# NDJSON送信
await proc.send_json({"command": "start", "params": {...}})

# 大量データ送信（自動フレーム分割）
await proc.send_large_json(large_dict)  # 10MB

# NDJSON受信
async for msg in proc.read_ndjson():
    print(msg)

# stdout/stderr統合ストリーム
async for event in proc.stream():
    print(f"[{event.channel}] {event.data}")

# プロセス状態監視
async for status in proc.watch_status(interval=1.0):
    print(f"CPU: {status.cpu}%, Memory: {status.memory}")
```

---

## 実装スケジュール

| フェーズ | 内容 | 期間 | 成果物 |
|---------|------|------|--------|
| **フェーズ0** | アーキテクチャ設計 | 2日 | 設計ドキュメント |
| **フェーズ1** | NDJSON実装 | 3日 | ndjson.py, ndjson_buffer.cpp |
| **フェーズ2** | フレーム分割実装 | 4日 | framing.py, frame_*.cpp |
| **フェーズ3** | ストリーム統合実装 | 3日 | stream.py, stream_merger.cpp |
| **フェーズ4** | プロセス監視実装 | 4日 | monitor.py, process_monitor_*.cpp |
| **フェーズ5** | AsyncProcess統合 | 3日 | process.py, async_process_module.cpp |
| **フェーズ6** | ドキュメント整備 | 2日 | APIリファレンス、サンプル |
| **合計** | - | **21日** | 完全な実装 |

### ガントチャート

```
Week 1:  [Phase0][====Phase1====][======Phase2======]
Week 2:  [Phase2][===Phase3===][======Phase4======]
Week 3:  [Phase4][===Phase5===][==Phase6==]
```

---

## ディレクトリ構造

### 新規追加ファイル

```
pipe_stream/
├── process.py          [NEW] AsyncProcess統合クラス（350行）
├── ndjson.py           [NEW] NDJSONプロトコル（180行）
├── framing.py          [NEW] フレーム分割（280行）
├── stream.py           [NEW] ストリーム統合（230行）
├── monitor.py          [NEW] プロセス監視（180行）
└── _async_process      [NEW] C++拡張モジュール

pipe/source/async_process/  [NEW]
├── ndjson_buffer.hpp/cpp        (270行)
├── frame_splitter.hpp/cpp       (220行)
├── frame_assembler.hpp/cpp      (290行)
├── stream_merger.hpp/cpp        (180行)
├── process_monitor.hpp/cpp      (130行)
├── process_monitor_win.cpp      (230行)
├── process_monitor_unix.cpp     (230行)
└── async_process_module.cpp     (450行)

docs/
├── IMPLEMENTATION_PLAN.md       [NEW] 実装計画詳細
├── FILE_STRUCTURE.md            [NEW] ファイル構造設計
├── RESPONSIBILITY_MATRIX.md     [NEW] 責務分離マトリクス
├── API_REFERENCE.md             [TODO] APIリファレンス
├── NDJSON_PROTOCOL.md           [TODO] NDJSONプロトコル仕様
└── FRAMING_PROTOCOL.md          [TODO] フレーム分割仕様

examples/
├── async_process_basic.py       [TODO] 基本的な使用例
├── ndjson_communication.py      [TODO] NDJSON通信
├── large_data_transfer.py       [TODO] 大量データ送信
├── stream_monitoring.py         [TODO] ストリーム監視
├── process_status_watch.py      [TODO] プロセス状態監視
└── full_integration.py          [TODO] 全機能統合

test/
├── test_ndjson.py              [TODO] NDJSONテスト（230行）
├── test_framing.py             [TODO] フレーム分割テスト（330行）
├── test_stream.py              [TODO] ストリーム統合テスト（280行）
├── test_monitor.py             [TODO] プロセス監視テスト（280行）
└── test_async_process.py       [TODO] 統合テスト（450行）
```

---

## 技術的ハイライト

### C++/Python責務分離

| 機能 | C++側 | Python側 |
|------|-------|----------|
| NDJSON | 行バッファリング、I/O | JSON encode/decode |
| フレーム分割 | 高速分割・再構築 | プロトコル定義 |
| ストリーム統合 | タイムスタンプ付きマージ | asyncio統合 |
| プロセス監視 | OS API呼び出し | イベントループ |

### GIL管理

- **GIL解放**: I/O待機、大量データ処理、OS API呼び出し
- **GIL保持**: Pythonオブジェクト操作、コールバック呼び出し

### パフォーマンス目標

| 機能 | 目標 |
|------|------|
| NDJSON | 10MB/秒以上 |
| フレーム分割 | 1GB/5秒以内 |
| ストリーム統合 | デッドロックなし |
| プロセス監視 | 1秒間隔で安定動作 |

---

## リスク管理

### 高リスク項目

| リスク | 影響 | 対策 |
|--------|------|------|
| C++ GIL管理の複雑化 | 高 | 既存パターン踏襲、十分なテスト |
| stdout/stderrデッドロック | 高 | 非同期読み取り、バッファ管理 |

### 中リスク項目

| リスク | 影響 | 対策 |
|--------|------|------|
| フレーム欠落処理 | 中 | タイムアウト＋再送機構 |
| OS依存のプロセス監視 | 中 | psutilフォールバック |
| C++ビルド問題 | 中 | 早期統合テスト |

---

## 成功基準

### 機能要件

- ✅ 全4機能が正常動作
- ✅ 既存機能への影響なし（後方互換性）
- ✅ 全テストケースがパス

### 非機能要件

- ✅ パフォーマンス目標達成
- ✅ メモリリークなし
- ✅ Windows/Linux/macOSで動作

### ドキュメント

- ✅ APIドキュメント完備
- ✅ 各機能にサンプルコード
- ✅ README更新

---

## 次のステップ

### 即座に実行可能

1. ✅ 本実装計画のレビュー
2. ⬜ 関係者への共有と承認取得
3. ⬜ 開発環境のセットアップ

### フェーズ0開始時

1. ⬜ `pipe/source/async_process/` ディレクトリ作成
2. ⬜ `pipe/include/pipe_stream/async_process/` ディレクトリ作成
3. ⬜ プロトタイプの作成（概念実証）

### マイルストーン

| 日付 | マイルストーン |
|------|--------------|
| Day 2 | アーキテクチャ設計完了 |
| Day 5 | NDJSON実装完了 |
| Day 9 | フレーム分割実装完了 |
| Day 12 | ストリーム統合実装完了 |
| Day 16 | プロセス監視実装完了 |
| Day 19 | AsyncProcess統合完了 |
| Day 21 | ドキュメント完成、リリース準備 |

---

## 参照ドキュメント

### 設計ドキュメント

- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) - 詳細実装計画
- [FILE_STRUCTURE.md](FILE_STRUCTURE.md) - ファイル構造設計
- [RESPONSIBILITY_MATRIX.md](RESPONSIBILITY_MATRIX.md) - C++/Python責務分離

### 既存ドキュメント

- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - プロジェクト構造
- [BUILD.md](BUILD.md) - ビルド手順
- [USAGE.md](../USAGE.md) - 使用方法

### 外部仕様書

- 新機能仕様書.pdf - 元の要件定義

---

## 連絡先

**プロジェクト**: pipe_stream  
**リポジトリ**: （リポジトリURLを記載）  
**作成者**: （作成者名）  
**最終更新**: 2026年1月18日

---

## 承認

| 役割 | 氏名 | 承認日 | 署名 |
|------|------|--------|------|
| 開発リーダー | - | - | - |
| アーキテクト | - | - | - |
| プロジェクトマネージャー | - | - | - |

---

**ステータス**: ✅ 計画策定完了 → ⬜ 承認待ち → ⬜ 実装開始
