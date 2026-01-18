# pipe_stream 新機能実装計画

## 概要

本ドキュメントは、pipe_streamモジュールに追加する4つの新機能の実装計画を定義します。

### 新機能一覧

1. **NDJSONパイプ通信インタフェース** - 構造化データのストリーミング通信
2. **大量データの自動フレーム分割送信** - 64KB超のデータの自動分割・再構築
3. **stdout/stderr統合ストリーム処理** - 2つのパイプの同時監視とイベント統合
4. **サブプロセス状態監視機能** - CPU/メモリ/スレッド数のリアルタイム監視

---

## 既存アーキテクチャの分析

### 現在の構造

```
pipe_stream/
├── _worker (C++拡張)    - ストリーム解析ワーカー
├── _server (C++拡張)    - 親プロセス側（1:N通信）
├── _client (C++拡張)    - 子プロセス側（1:1通信）
└── Python wrapper       - 各モジュールのPython API

pipe/source/
├── core/
│   ├── message/        - パーサー実装（5種類）
│   └── worker/         - ワーカー実装
├── server/            - サーバー抽象化
└── client/            - クライアント抽象化
```

### 既存の強み

- ✅ C++による高速ストリーム処理
- ✅ 5種類のパーサー（Delimiter, FixedLength, LengthPrefixed等）
- ✅ GIL最適化済み
- ✅ asyncioサブプロセスとの統合

### 課題と拡張ポイント

- ❌ 構造化データ（JSON）の標準サポートなし
- ❌ 大量データの分割送信機能なし
- ❌ stdout/stderr同時処理のAPIなし
- ❌ プロセス監視機能なし

---

## 実装フェーズ

### フェーズ0: 準備とアーキテクチャ設計 (2日)

#### タスク0.1: 新モジュール構造の設計

**目的**: 既存コードに影響を与えずに新機能を追加

**成果物**:
```
pipe_stream/
├── process.py          [NEW] - AsyncProcessクラス（統合API）
├── ndjson.py           [NEW] - NDJSONエンコーダー/デコーダー
├── framing.py          [NEW] - フレーム分割/再構築
├── stream.py           [NEW] - stdout/stderr統合処理
├── monitor.py          [NEW] - プロセス状態監視
└── _async_process      [NEW] - C++拡張（高速処理）

pipe/source/async_process/  [NEW]
├── ndjson_buffer.hpp/cpp    - 行バッファリング
├── frame_splitter.hpp/cpp   - フレーム分割
├── stream_merger.hpp/cpp    - stdout/stderr統合
└── process_monitor.hpp/cpp  - OS API経由の監視
```

#### タスク0.2: C++/Python責務分離の明確化

**C++側の責務**:
- 高速な行バッファリング（readline）
- パイプの非同期I/O（OS API）
- フレーム分割・再構築のバイト処理
- stdout/stderr同時読み取り
- OS APIでのプロセス情報取得

**Python側の責務**:
- JSON encode/decode（json.dumps/loads）
- NDJSONプロトコル定義
- ユーザー向けAPI（async/await）
- フレーミング戦略の選択
- イベント処理・例外処理

---

### フェーズ1: NDJSONパイプ通信インタフェース (3日)

#### タスク1.1: C++ - 行バッファリング実装

**ファイル**: `pipe/source/async_process/ndjson_buffer.hpp/cpp`

**実装内容**:
```cpp
class LineBuffer {
public:
    // パイプから行を読み取る（非同期対応）
    std::optional<std::string> read_line();
    
    // バッファにデータを追加
    void feed(const char* data, size_t len);
    
    // 改行待ちの部分行を保持
    std::string partial_line_;
};
```

**性能要件**:
- 10MB/秒以上のスループット
- メモリコピー最小化
- UTF-8対応

#### タスク1.2: Python - NDJSON API実装

**ファイル**: `pipe_stream/ndjson.py`

**実装内容**:
```python
class NDJSONProtocol:
    async def send_json(self, obj: dict | list) -> None:
        """JSONをNDJSON形式で送信"""
        line = json.dumps(obj, ensure_ascii=False) + '\n'
        await self._write(line.encode('utf-8'))
    
    async def read_ndjson(self) -> AsyncGenerator[dict, None]:
        """NDJSONを1行ずつ読み取る"""
        async for line in self._readline():
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                await self._handle_error(e, line)
```

#### タスク1.3: 統合テスト

**テストケース**:
- ✅ 単純なdict送受信
- ✅ リスト送受信
- ✅ Unicode文字列（日本語含む）
- ✅ 改行を含むJSON値
- ✅ 不正なJSON（エラーハンドリング）
- ✅ 高速連続送信（バックプレッシャー）

---

### フェーズ2: 大量データの自動フレーム分割送信 (4日)

#### タスク2.1: C++ - フレーム分割実装

**ファイル**: `pipe/source/async_process/frame_splitter.hpp/cpp`

**実装内容**:
```cpp
struct Frame {
    std::string message_id;  // UUID
    size_t index;            // 0-based
    size_t total;            // 総フレーム数
    std::string payload;     // データ本体
};

class FrameSplitter {
public:
    static constexpr size_t FRAME_SIZE_LIMIT = 64 * 1024;  // 64KB
    
    std::vector<Frame> split(const std::string& data);
};
```

#### タスク2.2: C++ - フレーム再構築実装

**ファイル**: `pipe/source/async_process/frame_assembler.hpp/cpp`

**実装内容**:
```cpp
class FrameAssembler {
public:
    // フレームを追加
    void add_frame(const Frame& frame);
    
    // 完成したメッセージを取得
    std::optional<std::string> try_assemble(const std::string& message_id);
    
private:
    struct FrameBuffer {
        std::map<size_t, std::string> frames;
        size_t total;
        bool is_complete() const;
    };
    
    std::unordered_map<std::string, FrameBuffer> pending_messages_;
};
```

**エラー処理**:
- フレーム欠落検知（タイムアウト）
- 順序不正検知
- message_id衝突検知

#### タスク2.3: Python - フレーミングAPI実装

**ファイル**: `pipe_stream/framing.py`

**実装内容**:
```python
class FramingProtocol(NDJSONProtocol):
    async def send_large_json(self, obj: dict | list) -> None:
        """大量データを自動分割して送信"""
        data = json.dumps(obj, ensure_ascii=False)
        
        if len(data) > self.FRAME_SIZE_LIMIT:
            frames = self._splitter.split(data)
            for frame in frames:
                await self.send_json({
                    "type": "frame",
                    "message_id": frame.message_id,
                    "index": frame.index,
                    "total": frame.total,
                    "payload": frame.payload
                })
        else:
            await self.send_json(obj)
```

#### タスク2.4: 統合テスト

**テストケース**:
- ✅ 小サイズデータ（分割なし）
- ✅ 64KB超データ（1分割）
- ✅ 1MB超データ（複数分割）
- ✅ フレーム順序入れ替え
- ✅ フレーム欠落
- ✅ 並行送信（複数message_id）

---

### フェーズ3: stdout/stderr統合ストリーム処理 (3日)

#### タスク3.1: C++ - ストリームマージャー実装

**ファイル**: `pipe/source/async_process/stream_merger.hpp/cpp`

**実装内容**:
```cpp
struct StreamEvent {
    enum Channel { STDOUT, STDERR };
    Channel channel;
    double timestamp;  // 高精度タイムスタンプ
    std::string data;
};

class StreamMerger {
public:
    void push(StreamEvent event);
    std::optional<StreamEvent> pop();  // タイムスタンプ順
    
private:
    std::priority_queue<StreamEvent> queue_;
};
```

#### タスク3.2: Python - 統合ストリームAPI実装

**ファイル**: `pipe_stream/stream.py`

**実装内容**:
```python
@dataclass
class StreamEvent:
    channel: Literal["stdout", "stderr"]
    timestamp: float
    data: str | bytes

class UnifiedStream:
    async def stream(self) -> AsyncGenerator[StreamEvent, None]:
        """stdout/stderrを統合したイベントストリーム"""
        stdout_task = asyncio.create_task(self._read_stdout())
        stderr_task = asyncio.create_task(self._read_stderr())
        
        async for event in self._merger.stream():
            yield event
```

**デッドロック防止**:
- 両方のパイプを非同期で読み取り
- バッファリング戦略（片方が詰まっても継続）
- タイムアウト処理

#### タスク3.3: 統合テスト

**テストケース**:
- ✅ stdoutのみ
- ✅ stderrのみ
- ✅ 両方同時（順序保証）
- ✅ 高速出力（デッドロック防止）
- ✅ 長時間実行

---

### フェーズ4: サブプロセス状態監視機能 (4日)

#### タスク4.1: C++ - OS API統合（Windows）

**ファイル**: `pipe/source/async_process/process_monitor_win.cpp`

**実装内容**:
```cpp
class ProcessMonitorWindows {
public:
    struct ProcessStatus {
        double cpu_percent;
        size_t memory_bytes;
        size_t threads;
        size_t io_read_bytes;
        size_t io_write_bytes;
        double timestamp;
    };
    
    ProcessStatus poll(DWORD pid);
    
private:
    HANDLE process_handle_;
    ULONGLONG last_cpu_time_;
    double last_timestamp_;
};
```

**使用API**:
- `GetProcessMemoryInfo` - メモリ使用量
- `GetProcessTimes` - CPU時間
- `GetProcessIoCounters` - I/O統計
- `NtQueryInformationProcess` - スレッド数

#### タスク4.2: C++ - OS API統合（Linux/macOS）

**ファイル**: `pipe/source/async_process/process_monitor_unix.cpp`

**実装内容**:
```cpp
class ProcessMonitorUnix {
public:
    ProcessStatus poll(pid_t pid);
    
private:
    // /proc/<pid>/stat を解析（Linux）
    // getrusage（macOS/Linux共通）
};
```

#### タスク4.3: Python - 監視API実装

**ファイル**: `pipe_stream/monitor.py`

**実装内容**:
```python
@dataclass
class ProcessStatus:
    cpu: float          # CPU使用率 (%)
    memory: int         # メモリ使用量 (bytes)
    threads: int        # スレッド数
    io_read: int        # 読み取りバイト数
    io_write: int       # 書き込みバイト数
    timestamp: float

class ProcessMonitor:
    async def watch_status(
        self, 
        interval: float = 1.0
    ) -> AsyncGenerator[ProcessStatus, None]:
        """プロセス状態を定期監視"""
        while self._process.returncode is None:
            status = await self._poll_status()
            yield status
            await asyncio.sleep(interval)
```

**イベント**:
- `on_high_memory` - メモリ閾値超過
- `on_hang_detected` - 応答なし検知
- `on_exit` - プロセス終了

#### タスク4.4: 統合テスト

**テストケース**:
- ✅ CPU使用率計測
- ✅ メモリ使用量計測
- ✅ 長時間監視
- ✅ 閾値超過イベント
- ✅ プロセス終了検知

---

### フェーズ5: AsyncProcess統合クラス (3日)

#### タスク5.1: 統合API実装

**ファイル**: `pipe_stream/process.py`

**実装内容**:
```python
class AsyncProcess:
    """4つの新機能を統合したプロセス管理クラス"""
    
    @classmethod
    async def create(
        cls,
        cmd: List[str],
        *,
        ndjson: bool = True,
        auto_frame: bool = True,
        monitor: bool = False,
        **kwargs
    ) -> 'AsyncProcess':
        """サブプロセスを起動"""
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        return cls(proc, ndjson=ndjson, auto_frame=auto_frame, monitor=monitor)
    
    # NDJSON機能
    async def send_json(self, obj: dict | list) -> None: ...
    async def read_ndjson(self) -> AsyncGenerator[dict, None]: ...
    
    # フレーム分割機能
    async def send_large_json(self, obj: dict | list) -> None: ...
    
    # 統合ストリーム
    async def stream(self) -> AsyncGenerator[StreamEvent, None]: ...
    
    # 状態監視
    async def watch_status(
        self, interval: float = 1.0
    ) -> AsyncGenerator[ProcessStatus, None]: ...
```

#### タスク5.2: エンドツーエンドテスト

**シナリオ**:
1. プロセス起動
2. NDJSON送信
3. 大量データ送信（フレーム分割）
4. stdout/stderr同時監視
5. プロセス状態監視
6. 正常終了

---

### フェーズ6: ドキュメントとサンプル (2日)

#### タスク6.1: API ドキュメント作成

**成果物**:
- `docs/API_REFERENCE.md` - 全APIリファレンス
- `docs/NDJSON_PROTOCOL.md` - NDJSONプロトコル仕様
- `docs/FRAMING_PROTOCOL.md` - フレーム分割仕様

#### タスク6.2: サンプルコード作成

**成果物**:
```
examples/
├── async_process_basic.py       - 基本的な使用例
├── ndjson_communication.py      - NDJSON通信
├── large_data_transfer.py       - 大量データ送信
├── stream_monitoring.py         - stdout/stderr監視
├── process_status_watch.py      - プロセス状態監視
└── full_integration.py          - 全機能統合例
```

#### タスク6.3: README更新

**追加セクション**:
- AsyncProcessの紹介
- 新機能一覧
- クイックスタート
- パフォーマンス特性

---

## スケジュール

| フェーズ | 期間 | 担当 | 依存 |
|---------|------|------|------|
| フェーズ0 | 2日 | 設計 | なし |
| フェーズ1 | 3日 | 実装 | フェーズ0 |
| フェーズ2 | 4日 | 実装 | フェーズ1 |
| フェーズ3 | 3日 | 実装 | フェーズ0 |
| フェーズ4 | 4日 | 実装 | フェーズ0 |
| フェーズ5 | 3日 | 統合 | フェーズ1-4 |
| フェーズ6 | 2日 | ドキュメント | フェーズ5 |

**合計**: 21日（約3週間）

---

## リスク管理

### 技術的リスク

| リスク | 影響 | 対策 |
|--------|------|------|
| C++ GIL管理の複雑化 | 高 | 既存パターンを踏襲、十分なテスト |
| フレーム欠落時の処理 | 中 | タイムアウト＋再送機構 |
| stdout/stderrデッドロック | 高 | 非同期読み取り、バッファ管理 |
| OS依存のプロセス監視 | 中 | psutilフォールバック |

### スケジュールリスク

| リスク | 影響 | 対策 |
|--------|------|------|
| C++ビルド問題 | 中 | 早期統合テスト |
| API設計変更 | 高 | フェーズ0で固める |

---

## 成功基準

### 機能要件

- ✅ 全4機能が正常動作
- ✅ 既存機能への影響なし
- ✅ 全テストケースをパス

### 非機能要件

- ✅ NDJSON: 10MB/秒以上
- ✅ フレーム分割: 1GB処理で5秒以内
- ✅ ストリーム統合: デッドロックなし
- ✅ プロセス監視: 1秒間隔で安定動作

### ドキュメント

- ✅ APIドキュメント完備
- ✅ 各機能にサンプルコード
- ✅ README更新

---

## 次のアクション

1. ✅ 本実装計画のレビュー
2. ⬜ フェーズ0の開始（アーキテクチャ設計）
3. ⬜ プロトタイプの作成（概念実証）

---

**作成日**: 2026年1月18日  
**バージョン**: 1.0  
**ステータス**: Draft → 承認待ち
