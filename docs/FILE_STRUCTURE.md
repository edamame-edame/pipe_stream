# pipe_stream 新機能 - ファイル構造設計

## 概要

このドキュメントでは、4つの新機能を実装するための詳細なファイル構造とディレクトリ配置を定義します。

---

## ディレクトリ構造

```
pipe_stream/                          # Pythonパッケージルート
├── __init__.py                       # [既存] パッケージ初期化
├── worker.py                         # [既存] ワーカーモジュール
├── server.py                         # [既存] サーバーモジュール
├── client.py                         # [既存] クライアントモジュール
├── base.py                           # [既存] 基底クラス
│
├── process.py                        # [NEW] AsyncProcess統合クラス
├── ndjson.py                         # [NEW] NDJSONプロトコル
├── framing.py                        # [NEW] フレーム分割/再構築
├── stream.py                         # [NEW] stdout/stderr統合
├── monitor.py                        # [NEW] プロセス状態監視
│
├── _worker.pyd/.so                   # [既存] C++拡張（ワーカー）
├── _server.pyd/.so                   # [既存] C++拡張（サーバー）
├── _client.pyd/.so                   # [既存] C++拡張（クライアント）
└── _async_process.pyd/.so            # [NEW] C++拡張（AsyncProcess）

pipe/                                 # C++ソースコード
├── include/                          # [既存] ヘッダーファイル
│   └── pipe_stream/
│       ├── version.hpp               # [既存] バージョン情報
│       ├── message.hpp               # [既存] メッセージ構造
│       ├── parser.hpp                # [既存] パーサー基底
│       └── async_process/            # [NEW] 新機能ヘッダー
│           ├── ndjson_buffer.hpp     # 行バッファリング
│           ├── frame_splitter.hpp    # フレーム分割
│           ├── frame_assembler.hpp   # フレーム再構築
│           ├── stream_merger.hpp     # ストリームマージ
│           └── process_monitor.hpp   # プロセス監視
│
└── source/                           # [既存] 実装ファイル
    ├── core/                         # [既存] コア機能
    │   ├── message/                  # [既存] メッセージ処理
    │   └── worker/                   # [既存] ワーカー実装
    │
    ├── server/                       # [既存] サーバー実装
    ├── client/                       # [既存] クライアント実装
    │
    └── async_process/                # [NEW] 新機能実装
        ├── ndjson_buffer.cpp         # 行バッファリング
        ├── frame_splitter.cpp        # フレーム分割
        ├── frame_assembler.cpp       # フレーム再構築
        ├── stream_merger.cpp         # ストリームマージ
        ├── process_monitor.cpp       # プロセス監視（共通）
        ├── process_monitor_win.cpp   # Windows実装
        ├── process_monitor_unix.cpp  # Linux/macOS実装
        └── async_process_module.cpp  # Python拡張モジュール

docs/                                 # ドキュメント
├── BUILD.md                          # [既存] ビルド手順
├── MANAGER_GUIDE.md                  # [既存] マネージャーガイド
├── PROJECT_STRUCTURE.md              # [既存] プロジェクト構造
├── QUICKSTART.md                     # [既存] クイックスタート
├── IMPLEMENTATION_PLAN.md            # [NEW] 実装計画
├── FILE_STRUCTURE.md                 # [NEW] このファイル
├── API_REFERENCE.md                  # [NEW] APIリファレンス
├── NDJSON_PROTOCOL.md                # [NEW] NDJSONプロトコル仕様
└── FRAMING_PROTOCOL.md               # [NEW] フレーム分割仕様

examples/                             # サンプルコード
├── [既存サンプル群]
├── async_process_basic.py            # [NEW] 基本的な使用例
├── ndjson_communication.py           # [NEW] NDJSON通信
├── large_data_transfer.py            # [NEW] 大量データ送信
├── stream_monitoring.py              # [NEW] stdout/stderr監視
├── process_status_watch.py           # [NEW] プロセス状態監視
└── full_integration.py               # [NEW] 全機能統合例

test/                                 # テストコード
├── [既存テスト群]
├── test_ndjson.py                    # [NEW] NDJSONテスト
├── test_framing.py                   # [NEW] フレーム分割テスト
├── test_stream.py                    # [NEW] ストリーム統合テスト
├── test_monitor.py                   # [NEW] プロセス監視テスト
└── test_async_process.py             # [NEW] 統合テスト
```

---

## 新規ファイル詳細

### Python側

#### 1. `pipe_stream/process.py` (AsyncProcess統合クラス)

**目的**: 4つの新機能を統合した高レベルAPI

**主要クラス**:
```python
class AsyncProcess:
    """非同期プロセス管理の統合クラス"""
    
    @classmethod
    async def create(cls, cmd, *, ndjson=True, auto_frame=True, 
                     monitor=False, **kwargs) -> 'AsyncProcess'
    
    # NDJSON機能
    async def send_json(self, obj: dict | list) -> None
    async def read_ndjson(self) -> AsyncGenerator[dict, None]
    
    # フレーム分割機能
    async def send_large_json(self, obj: dict | list) -> None
    
    # 統合ストリーム
    async def stream(self) -> AsyncGenerator[StreamEvent, None]
    
    # 状態監視
    async def watch_status(self, interval: float = 1.0) -> AsyncGenerator[ProcessStatus, None]
```

**依存関係**:
- `ndjson.py` - NDJSONProtocol
- `framing.py` - FramingProtocol
- `stream.py` - UnifiedStream
- `monitor.py` - ProcessMonitor

**サイズ**: 約300-400行

---

#### 2. `pipe_stream/ndjson.py` (NDJSONプロトコル)

**目的**: NDJSON（1行1JSON）のエンコード/デコード

**主要クラス**:
```python
class NDJSONEncoder:
    """JSONをNDJSON形式にエンコード"""
    def encode(self, obj: dict | list) -> bytes
    
class NDJSONDecoder:
    """NDJSON形式をJSONにデコード"""
    def decode(self, line: bytes) -> dict | list
    
class NDJSONProtocol:
    """NDJSON通信のプロトコル実装"""
    async def send_json(self, obj: dict | list) -> None
    async def read_ndjson(self) -> AsyncGenerator[dict, None]
```

**エラー処理**:
- `JSONDecodeError` - 不正なJSON
- `UnicodeDecodeError` - 不正なUTF-8

**サイズ**: 約150-200行

---

#### 3. `pipe_stream/framing.py` (フレーム分割/再構築)

**目的**: 大量データの自動フレーム分割と再構築

**主要クラス**:
```python
@dataclass
class Frame:
    """フレームデータ構造"""
    message_id: str  # UUID
    index: int       # 0-based
    total: int       # 総フレーム数
    payload: str     # データ本体

class FrameSplitter:
    """データをフレームに分割"""
    FRAME_SIZE_LIMIT = 64 * 1024  # 64KB
    
    def split(self, data: str) -> List[Frame]

class FrameAssembler:
    """フレームを再構築"""
    def add_frame(self, frame: Frame) -> None
    def try_assemble(self, message_id: str) -> Optional[str]
    def is_complete(self, message_id: str) -> bool

class FramingProtocol(NDJSONProtocol):
    """フレーム分割を含むプロトコル"""
    async def send_large_json(self, obj: dict | list) -> None
    async def read_framed(self) -> AsyncGenerator[dict, None]
```

**サイズ**: 約250-300行

---

#### 4. `pipe_stream/stream.py` (stdout/stderr統合)

**目的**: stdout/stderrを統合したイベントストリーム

**主要クラス**:
```python
@dataclass
class StreamEvent:
    """ストリームイベント"""
    channel: Literal["stdout", "stderr"]
    timestamp: float
    data: str | bytes

class UnifiedStream:
    """stdout/stderrを統合したストリーム"""
    async def stream(self) -> AsyncGenerator[StreamEvent, None]
    
    # 内部メソッド
    async def _read_stdout(self) -> None
    async def _read_stderr(self) -> None
```

**デッドロック防止**:
- 両パイプを非同期で同時読み取り
- 内部キューによるバッファリング
- タイムスタンプによる順序保証

**サイズ**: 約200-250行

---

#### 5. `pipe_stream/monitor.py` (プロセス状態監視)

**目的**: サブプロセスのCPU/メモリ/I/O監視

**主要クラス**:
```python
@dataclass
class ProcessStatus:
    """プロセス状態"""
    cpu: float          # CPU使用率 (%)
    memory: int         # メモリ使用量 (bytes)
    threads: int        # スレッド数
    io_read: int        # 読み取りバイト数
    io_write: int       # 書き込みバイト数
    timestamp: float

class ProcessMonitor:
    """プロセス状態を監視"""
    async def watch_status(self, interval: float = 1.0) -> AsyncGenerator[ProcessStatus, None]
    
    # イベントハンドラー
    def on_high_memory(self, threshold: int) -> None
    def on_hang_detected(self, timeout: float) -> None
    def on_exit(self, returncode: int) -> None
```

**サイズ**: 約150-200行

---

### C++側

#### 6. `pipe/include/pipe_stream/async_process/ndjson_buffer.hpp`

**目的**: 高速な行バッファリング

```cpp
namespace pipe_stream {
namespace async_process {

class LineBuffer {
public:
    LineBuffer();
    ~LineBuffer();
    
    // パイプから行を読み取る
    std::optional<std::string> read_line();
    
    // バッファにデータを追加
    void feed(const char* data, size_t len);
    
    // バッファをクリア
    void clear();
    
    // 改行待ちのデータサイズ
    size_t pending_size() const;
    
private:
    std::string partial_line_;
    static constexpr size_t MAX_LINE_SIZE = 1024 * 1024;  // 1MB
};

} // namespace async_process
} // namespace pipe_stream
```

**実装**: `pipe/source/async_process/ndjson_buffer.cpp` (約100-150行)

---

#### 7. `pipe/include/pipe_stream/async_process/frame_splitter.hpp`

**目的**: データを固定サイズのフレームに分割

```cpp
namespace pipe_stream {
namespace async_process {

struct Frame {
    std::string message_id;
    size_t index;
    size_t total;
    std::string payload;
};

class FrameSplitter {
public:
    static constexpr size_t FRAME_SIZE_LIMIT = 64 * 1024;
    
    FrameSplitter();
    
    // データを分割
    std::vector<Frame> split(const std::string& data);
    
private:
    std::string generate_uuid();
};

} // namespace async_process
} // namespace pipe_stream
```

**実装**: `pipe/source/async_process/frame_splitter.cpp` (約150-200行)

---

#### 8. `pipe/include/pipe_stream/async_process/frame_assembler.hpp`

**目的**: フレームを再構築

```cpp
namespace pipe_stream {
namespace async_process {

class FrameAssembler {
public:
    FrameAssembler();
    ~FrameAssembler();
    
    // フレームを追加
    void add_frame(const Frame& frame);
    
    // 完成したメッセージを取得
    std::optional<std::string> try_assemble(const std::string& message_id);
    
    // 完成しているか確認
    bool is_complete(const std::string& message_id) const;
    
    // タイムアウトしたメッセージをクリーンアップ
    void cleanup_timeout(double timeout_seconds);
    
private:
    struct FrameBuffer {
        std::map<size_t, std::string> frames;
        size_t total;
        double first_received;
        
        bool is_complete() const;
        std::string assemble() const;
    };
    
    std::unordered_map<std::string, FrameBuffer> pending_messages_;
};

} // namespace async_process
} // namespace pipe_stream
```

**実装**: `pipe/source/async_process/frame_assembler.cpp` (約200-250行)

---

#### 9. `pipe/include/pipe_stream/async_process/stream_merger.hpp`

**目的**: stdout/stderrを統合

```cpp
namespace pipe_stream {
namespace async_process {

struct StreamEvent {
    enum Channel { STDOUT, STDERR };
    
    Channel channel;
    double timestamp;
    std::string data;
    
    bool operator<(const StreamEvent& other) const {
        return timestamp < other.timestamp;
    }
};

class StreamMerger {
public:
    StreamMerger();
    
    // イベントを追加
    void push(StreamEvent event);
    
    // 最も古いイベントを取得
    std::optional<StreamEvent> pop();
    
    // イベント数を取得
    size_t size() const;
    
private:
    std::priority_queue<StreamEvent> queue_;
    std::mutex mutex_;
};

} // namespace async_process
} // namespace pipe_stream
```

**実装**: `pipe/source/async_process/stream_merger.cpp` (約100-150行)

---

#### 10. `pipe/include/pipe_stream/async_process/process_monitor.hpp`

**目的**: OS APIでプロセス情報を取得

```cpp
namespace pipe_stream {
namespace async_process {

struct ProcessStatus {
    double cpu_percent;
    size_t memory_bytes;
    size_t threads;
    size_t io_read_bytes;
    size_t io_write_bytes;
    double timestamp;
};

class ProcessMonitor {
public:
    virtual ~ProcessMonitor() = default;
    
    // プロセス情報を取得
    virtual ProcessStatus poll() = 0;
    
    // プラットフォーム別インスタンス生成
#ifdef _WIN32
    static std::unique_ptr<ProcessMonitor> create(DWORD pid);
#else
    static std::unique_ptr<ProcessMonitor> create(pid_t pid);
#endif
};

} // namespace async_process
} // namespace pipe_stream
```

**実装**:
- `pipe/source/async_process/process_monitor.cpp` (共通実装、約50-100行)
- `pipe/source/async_process/process_monitor_win.cpp` (Windows実装、約200-250行)
- `pipe/source/async_process/process_monitor_unix.cpp` (Linux/macOS実装、約200-250行)

---

#### 11. `pipe/source/async_process/async_process_module.cpp`

**目的**: Python拡張モジュール（C API）

```cpp
// Python拡張モジュール定義
static PyModuleDef async_process_module = {
    PyModuleDef_HEAD_INIT,
    "_async_process",
    "AsyncProcess C++ extension",
    -1,
    async_process_methods
};

PyMODINIT_FUNC PyInit__async_process(void) {
    // モジュール初期化
}

// エクスポート関数
static PyObject* create_line_buffer(PyObject* self, PyObject* args);
static PyObject* create_frame_splitter(PyObject* self, PyObject* args);
static PyObject* create_frame_assembler(PyObject* self, PyObject* args);
static PyObject* create_stream_merger(PyObject* self, PyObject* args);
static PyObject* create_process_monitor(PyObject* self, PyObject* args);
```

**サイズ**: 約400-500行

---

## ビルド設定の変更

### `setup.py` への追加

```python
# 新しい拡張モジュール
async_process_sources = [
    'pipe/source/async_process/ndjson_buffer.cpp',
    'pipe/source/async_process/frame_splitter.cpp',
    'pipe/source/async_process/frame_assembler.cpp',
    'pipe/source/async_process/stream_merger.cpp',
    'pipe/source/async_process/process_monitor.cpp',
]

# プラットフォーム別ソース
if sys.platform == 'win32':
    async_process_sources.append('pipe/source/async_process/process_monitor_win.cpp')
else:
    async_process_sources.append('pipe/source/async_process/process_monitor_unix.cpp')

async_process_sources.append('pipe/source/async_process/async_process_module.cpp')

async_process_module = Extension(
    'pipe_stream._async_process',
    sources=async_process_sources,
    include_dirs=['pipe/include', python_include],
    language='c++',
    extra_compile_args=extra_compile_args,
    extra_link_args=extra_link_args,
)

# ext_modulesに追加
ext_modules=[worker_module, server_module, client_module, async_process_module]
```

---

## テストファイル構造

### `test/test_ndjson.py`

**目的**: NDJSONプロトコルのテスト

**テストケース**:
- `test_encode_simple_dict` - 単純なdictのエンコード
- `test_encode_list` - listのエンコード
- `test_encode_unicode` - Unicode文字列
- `test_encode_with_newline` - 改行を含むJSON
- `test_decode_valid` - 正常なデコード
- `test_decode_invalid` - 不正なJSON
- `test_async_send_receive` - 非同期送受信

**サイズ**: 約200-250行

---

### `test/test_framing.py`

**目的**: フレーム分割/再構築のテスト

**テストケース**:
- `test_small_data_no_split` - 分割不要な小データ
- `test_large_data_split` - 大データの分割
- `test_frame_reassembly` - フレーム再構築
- `test_frame_out_of_order` - 順序不正
- `test_frame_missing` - フレーム欠落
- `test_concurrent_messages` - 並行送信

**サイズ**: 約300-350行

---

### `test/test_stream.py`

**目的**: stdout/stderr統合ストリームのテスト

**テストケース**:
- `test_stdout_only` - stdoutのみ
- `test_stderr_only` - stderrのみ
- `test_both_streams` - 両方同時
- `test_order_preservation` - 順序保証
- `test_no_deadlock` - デッドロック防止
- `test_long_running` - 長時間実行

**サイズ**: 約250-300行

---

### `test/test_monitor.py`

**目的**: プロセス状態監視のテスト

**テストケース**:
- `test_cpu_monitoring` - CPU使用率
- `test_memory_monitoring` - メモリ使用量
- `test_thread_count` - スレッド数
- `test_io_monitoring` - I/O統計
- `test_threshold_events` - 閾値イベント
- `test_process_exit` - プロセス終了検知

**サイズ**: 約250-300行

---

### `test/test_async_process.py`

**目的**: AsyncProcess統合テスト

**テストケース**:
- `test_basic_lifecycle` - 基本的なライフサイクル
- `test_ndjson_communication` - NDJSON通信
- `test_large_data_transfer` - 大量データ送信
- `test_stream_monitoring` - ストリーム監視
- `test_status_watch` - 状態監視
- `test_full_integration` - 全機能統合

**サイズ**: 約400-500行

---

## コード量見積もり

### Python側

| ファイル | 行数 | 複雑度 |
|---------|------|--------|
| process.py | 350 | 高 |
| ndjson.py | 180 | 中 |
| framing.py | 280 | 高 |
| stream.py | 230 | 高 |
| monitor.py | 180 | 中 |
| **合計** | **1,220** | - |

### C++側

| ファイル | 行数 | 複雑度 |
|---------|------|--------|
| ndjson_buffer.hpp | 50 | 低 |
| ndjson_buffer.cpp | 120 | 中 |
| frame_splitter.hpp | 40 | 低 |
| frame_splitter.cpp | 180 | 中 |
| frame_assembler.hpp | 60 | 中 |
| frame_assembler.cpp | 230 | 高 |
| stream_merger.hpp | 50 | 低 |
| stream_merger.cpp | 130 | 中 |
| process_monitor.hpp | 50 | 低 |
| process_monitor.cpp | 80 | 低 |
| process_monitor_win.cpp | 230 | 高 |
| process_monitor_unix.cpp | 230 | 高 |
| async_process_module.cpp | 450 | 高 |
| **合計** | **1,900** | - |

### テストコード

| ファイル | 行数 |
|---------|------|
| test_ndjson.py | 230 |
| test_framing.py | 330 |
| test_stream.py | 280 |
| test_monitor.py | 280 |
| test_async_process.py | 450 |
| **合計** | **1,570** |

### ドキュメント

| ファイル | 行数 |
|---------|------|
| API_REFERENCE.md | 800 |
| NDJSON_PROTOCOL.md | 400 |
| FRAMING_PROTOCOL.md | 500 |
| **合計** | **1,700** |

### サンプルコード

| ファイル | 行数 |
|---------|------|
| async_process_basic.py | 80 |
| ndjson_communication.py | 120 |
| large_data_transfer.py | 150 |
| stream_monitoring.py | 100 |
| process_status_watch.py | 100 |
| full_integration.py | 250 |
| **合計** | **800** |

---

## 総合計

| カテゴリ | 行数 |
|---------|------|
| Python実装 | 1,220 |
| C++実装 | 1,900 |
| テストコード | 1,570 |
| ドキュメント | 1,700 |
| サンプル | 800 |
| **総合計** | **7,190** |

---

## ファイル作成順序

### フェーズ0: 準備

1. ディレクトリ作成
   - `pipe/include/pipe_stream/async_process/`
   - `pipe/source/async_process/`

### フェーズ1: NDJSON (3日)

1. `pipe/include/pipe_stream/async_process/ndjson_buffer.hpp`
2. `pipe/source/async_process/ndjson_buffer.cpp`
3. `pipe_stream/ndjson.py`
4. `test/test_ndjson.py`

### フェーズ2: フレーム分割 (4日)

1. `pipe/include/pipe_stream/async_process/frame_splitter.hpp`
2. `pipe/source/async_process/frame_splitter.cpp`
3. `pipe/include/pipe_stream/async_process/frame_assembler.hpp`
4. `pipe/source/async_process/frame_assembler.cpp`
5. `pipe_stream/framing.py`
6. `test/test_framing.py`

### フェーズ3: ストリーム統合 (3日)

1. `pipe/include/pipe_stream/async_process/stream_merger.hpp`
2. `pipe/source/async_process/stream_merger.cpp`
3. `pipe_stream/stream.py`
4. `test/test_stream.py`

### フェーズ4: プロセス監視 (4日)

1. `pipe/include/pipe_stream/async_process/process_monitor.hpp`
2. `pipe/source/async_process/process_monitor.cpp`
3. `pipe/source/async_process/process_monitor_win.cpp`
4. `pipe/source/async_process/process_monitor_unix.cpp`
5. `pipe_stream/monitor.py`
6. `test/test_monitor.py`

### フェーズ5: 統合 (3日)

1. `pipe/source/async_process/async_process_module.cpp`
2. `pipe_stream/process.py`
3. `setup.py` 更新
4. `test/test_async_process.py`

### フェーズ6: ドキュメント (2日)

1. `docs/API_REFERENCE.md`
2. `docs/NDJSON_PROTOCOL.md`
3. `docs/FRAMING_PROTOCOL.md`
4. `examples/` 配下のサンプル群

---

**作成日**: 2026年1月18日  
**バージョン**: 1.0  
**ステータス**: Draft
