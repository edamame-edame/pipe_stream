# pipe_stream 新機能 - C++/Python責務分離マトリクス

## 概要

このドキュメントでは、4つの新機能において、C++側とPython側の責務を明確に分離し、最適な実装配置を定義します。

---

## 基本方針

### C++側の責務
- ✅ **高速処理**: 大量データの処理、バイト列操作
- ✅ **低レベルI/O**: OS API、パイプ操作
- ✅ **OS依存処理**: プラットフォーム固有のAPI呼び出し
- ✅ **メモリ効率**: バッファ管理、コピー最小化
- ✅ **並行処理**: スレッド管理、同期プリミティブ

### Python側の責務
- ✅ **高レベルAPI**: ユーザー向けインタフェース
- ✅ **プロトコル定義**: カスタマイズ可能な仕様
- ✅ **イベント処理**: asyncio統合、例外処理
- ✅ **柔軟性**: JSON処理、エンコーディング選択
- ✅ **拡張性**: プラグイン機構、戦略パターン

---

## 機能別責務分離

### 1. NDJSONパイプ通信インタフェース

#### C++側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **LineBuffer** | パイプからの行単位読み取り | 高速なバイト列処理、メモリ効率 |
| **行バッファリング** | 改行までのバッファリング | OS I/Oの最小化 |
| **UTF-8バリデーション** | バイト列のUTF-8検証 | 高速なバイトレベル処理 |
| **バックプレッシャー制御** | 書き込みバッファ管理 | 低レベルI/O制御 |

**実装ファイル**:
```
pipe/source/async_process/ndjson_buffer.hpp
pipe/source/async_process/ndjson_buffer.cpp
```

**主要API**:
```cpp
class LineBuffer {
    std::optional<std::string> read_line();
    void feed(const char* data, size_t len);
    void clear();
    size_t pending_size() const;
};
```

#### Python側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **NDJSONEncoder** | JSONシリアライズ | json.dumpsの柔軟性 |
| **NDJSONDecoder** | JSONデシリアライズ | json.loadsのカスタマイズ性 |
| **NDJSONProtocol** | プロトコル定義 | ユーザーAPI、エラー処理 |
| **エラーハンドリング** | JSON/Unicode例外処理 | Pythonの例外機構 |

**実装ファイル**:
```
pipe_stream/ndjson.py
```

**主要API**:
```python
class NDJSONProtocol:
    async def send_json(self, obj: dict | list) -> None
    async def read_ndjson(self) -> AsyncGenerator[dict, None]
```

---

### 2. 大量データの自動フレーム分割送信

#### C++側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **FrameSplitter** | データの高速分割 | メモリコピー最小化 |
| **UUID生成** | メッセージID生成 | 高速なランダム生成 |
| **FrameAssembler** | フレーム再構築バッファ | 高速なmap/配列操作 |
| **完成判定** | 全フレーム受信確認 | 高速な状態管理 |
| **タイムアウト管理** | 不完全メッセージのクリーンアップ | タイマー管理 |

**実装ファイル**:
```
pipe/source/async_process/frame_splitter.hpp
pipe/source/async_process/frame_splitter.cpp
pipe/source/async_process/frame_assembler.hpp
pipe/source/async_process/frame_assembler.cpp
```

**主要API**:
```cpp
class FrameSplitter {
    static constexpr size_t FRAME_SIZE_LIMIT = 64 * 1024;
    std::vector<Frame> split(const std::string& data);
};

class FrameAssembler {
    void add_frame(const Frame& frame);
    std::optional<std::string> try_assemble(const std::string& message_id);
    bool is_complete(const std::string& message_id) const;
};
```

#### Python側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **FramingProtocol** | フレーミング戦略選択 | カスタマイズ性 |
| **payload エンコード** | base64/rawの選択 | 柔軟性 |
| **ユーザーAPI** | send_large_json() | 使いやすさ |
| **エラーイベント** | フレーム欠落通知 | asyncioイベント統合 |

**実装ファイル**:
```
pipe_stream/framing.py
```

**主要API**:
```python
class FramingProtocol(NDJSONProtocol):
    FRAME_SIZE_LIMIT = 64 * 1024
    
    async def send_large_json(self, obj: dict | list) -> None
    async def read_framed(self) -> AsyncGenerator[dict, None]
```

---

### 3. stdout/stderr統合ストリーム処理

#### C++側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **StreamMerger** | タイムスタンプ付きイベントキュー | 高速な優先度キュー |
| **タイムスタンプ生成** | 高精度時刻取得 | OS APIでマイクロ秒精度 |
| **イベント構造体** | channel/timestamp/data | C++構造体の効率 |
| **スレッドセーフ** | マルチスレッド対応 | mutex管理 |

**実装ファイル**:
```
pipe/source/async_process/stream_merger.hpp
pipe/source/async_process/stream_merger.cpp
```

**主要API**:
```cpp
struct StreamEvent {
    enum Channel { STDOUT, STDERR };
    Channel channel;
    double timestamp;
    std::string data;
};

class StreamMerger {
    void push(StreamEvent event);
    std::optional<StreamEvent> pop();
    size_t size() const;
};
```

#### Python側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **UnifiedStream** | 統合ストリームAPI | asyncio統合 |
| **非同期タスク管理** | stdout/stderrタスク起動 | asyncio.create_task |
| **イベントフィルタリング** | ユーザー定義フィルター | Pythonの柔軟性 |
| **デッドロック防止** | バッファリング戦略 | asyncioキュー |

**実装ファイル**:
```
pipe_stream/stream.py
```

**主要API**:
```python
@dataclass
class StreamEvent:
    channel: Literal["stdout", "stderr"]
    timestamp: float
    data: str | bytes

class UnifiedStream:
    async def stream(self) -> AsyncGenerator[StreamEvent, None]
```

---

### 4. サブプロセス状態監視機能

#### C++側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **ProcessMonitor** | OS API呼び出し | プラットフォーム固有 |
| **CPU計算** | 差分計算、使用率算出 | 高速な数値計算 |
| **メモリ取得** | RSS/VMS取得 | OS API直接呼び出し |
| **I/O統計** | 読み書きバイト数 | OS API直接呼び出し |
| **スレッド数** | スレッド数取得 | OS API直接呼び出し |

**実装ファイル**:
```
pipe/source/async_process/process_monitor.hpp
pipe/source/async_process/process_monitor.cpp
pipe/source/async_process/process_monitor_win.cpp    # Windows
pipe/source/async_process/process_monitor_unix.cpp   # Linux/macOS
```

**主要API**:
```cpp
struct ProcessStatus {
    double cpu_percent;
    size_t memory_bytes;
    size_t threads;
    size_t io_read_bytes;
    size_t io_write_bytes;
    double timestamp;
};

class ProcessMonitor {
    virtual ProcessStatus poll() = 0;
    static std::unique_ptr<ProcessMonitor> create(platform_pid_t pid);
};
```

**Windows実装**:
```cpp
class ProcessMonitorWindows : public ProcessMonitor {
    // GetProcessMemoryInfo
    // GetProcessTimes
    // GetProcessIoCounters
    // NtQueryInformationProcess
};
```

**Linux/macOS実装**:
```cpp
class ProcessMonitorUnix : public ProcessMonitor {
    // /proc/<pid>/stat
    // /proc/<pid>/io
    // getrusage
};
```

#### Python側の実装

| コンポーネント | 責務 | 理由 |
|--------------|------|------|
| **ProcessMonitor** | 監視API、イベントループ統合 | asyncio統合 |
| **閾値管理** | 閾値超過判定 | ユーザー設定 |
| **イベント発火** | on_high_memory等 | Pythonコールバック |
| **監視間隔制御** | asyncio.sleep統合 | イベントループ |

**実装ファイル**:
```
pipe_stream/monitor.py
```

**主要API**:
```python
@dataclass
class ProcessStatus:
    cpu: float
    memory: int
    threads: int
    io_read: int
    io_write: int
    timestamp: float

class ProcessMonitor:
    async def watch_status(self, interval: float = 1.0) -> AsyncGenerator[ProcessStatus, None]
    def on_high_memory(self, threshold: int) -> None
    def on_hang_detected(self, timeout: float) -> None
```

---

## レイヤー構造

```
┌─────────────────────────────────────────────────────────────┐
│                     User Application                         │
│                  (async/await syntax)                        │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│               Python High-Level API Layer                    │
│  - AsyncProcess.send_json()                                  │
│  - AsyncProcess.read_ndjson()                                │
│  - AsyncProcess.stream()                                     │
│  - AsyncProcess.watch_status()                               │
│                                                              │
│  [pipe_stream/process.py]                                    │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│             Python Protocol Layer                            │
│  - NDJSONProtocol          [pipe_stream/ndjson.py]          │
│  - FramingProtocol         [pipe_stream/framing.py]         │
│  - UnifiedStream           [pipe_stream/stream.py]          │
│  - ProcessMonitor          [pipe_stream/monitor.py]         │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Python C API Binding Layer                      │
│  [pipe/source/async_process/async_process_module.cpp]       │
│  - PyObject* wrappers                                        │
│  - GIL management                                            │
│  - Exception conversion                                      │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                C++ Core Implementation                       │
│  - LineBuffer         [ndjson_buffer.cpp]                   │
│  - FrameSplitter      [frame_splitter.cpp]                  │
│  - FrameAssembler     [frame_assembler.cpp]                 │
│  - StreamMerger       [stream_merger.cpp]                   │
│  - ProcessMonitor     [process_monitor_*.cpp]               │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    OS API Layer                              │
│  - Windows: GetProcessMemoryInfo, GetProcessTimes           │
│  - Linux: /proc/<pid>/stat, /proc/<pid>/io                  │
│  - macOS: getrusage, task_info                              │
└─────────────────────────────────────────────────────────────┘
```

---

## データフロー

### NDJSON送信フロー

```
[Python]                     [C++]                    [OS]
  user dict
     ↓
  json.dumps()
     ↓
  NDJSONProtocol.send_json()
     ↓
  line.encode('utf-8')
     ↓
  _async_process.write_line() ──→ LineBuffer.feed()
                                        ↓
                                   buffer管理
                                        ↓
                                   write() ───→ パイプ
```

### NDJSON受信フロー

```
[OS]                    [C++]                      [Python]
パイプ
  ↓
read() ───→ LineBuffer.read_line()
                 ↓
             改行検出
                 ↓
           std::string ──→ PyUnicode_FromString()
                                     ↓
                              NDJSONProtocol.read_ndjson()
                                     ↓
                              json.loads()
                                     ↓
                              dict/list to user
```

### フレーム分割送信フロー

```
[Python]                     [C++]                    [OS]
  large dict (10MB)
     ↓
  json.dumps()
     ↓
  FramingProtocol.send_large_json()
     ↓
  if size > 64KB
     ↓
  _async_process.split_frame() ──→ FrameSplitter.split()
                                        ↓
                                   UUID生成
                                        ↓
                                   64KB毎に分割
                                        ↓
                              vector<Frame> ──→ Python
     ↓
  for frame in frames:
     await send_json(frame)
```

### ストリーム統合フロー

```
[OS]                    [C++]                      [Python]
stdout pipe
  ↓
read() ───→ StreamEvent(STDOUT, time, data)
                 ↓
            StreamMerger.push() ──→ priority_queue
                                           ↓
stderr pipe                            timestamp順
  ↓                                        ↓
read() ───→ StreamEvent(STDERR, time, data)
                 ↓                         ↓
            StreamMerger.push() ──→ priority_queue
                                           ↓
                                   StreamMerger.pop() ──→ Python
                                                              ↓
                                                     UnifiedStream.stream()
                                                              ↓
                                                         async for event
```

### プロセス監視フロー

```
[OS]                    [C++]                      [Python]
Process Info API
  ↓
GetProcessMemoryInfo() ──→ ProcessMonitor.poll()
GetProcessTimes()              ↓
GetProcessIoCounters()    CPU差分計算
  ↓                            ↓
/proc/<pid>/stat          ProcessStatus ──→ Python
/proc/<pid>/io                                 ↓
  ↓                                    ProcessMonitor.watch_status()
getrusage()                                    ↓
                                          async for status:
                                            if status.memory > threshold:
                                                on_high_memory()
```

---

## GIL管理戦略

### GILを解放すべき処理

1. **長時間のI/O待機** (C++側)
   ```cpp
   Py_BEGIN_ALLOW_THREADS
   // パイプからの読み取り待機
   size_t n = read(fd, buffer, size);
   Py_END_ALLOW_THREADS
   ```

2. **大量データの分割** (C++側)
   ```cpp
   Py_BEGIN_ALLOW_THREADS
   // 10MBのデータを64KBずつ分割
   auto frames = splitter.split(large_data);
   Py_END_ALLOW_THREADS
   ```

3. **OS APIの呼び出し** (C++側)
   ```cpp
   Py_BEGIN_ALLOW_THREADS
   // プロセス情報取得（OS API）
   GetProcessMemoryInfo(handle, &info, sizeof(info));
   Py_END_ALLOW_THREADS
   ```

### GILを保持すべき処理

1. **PythonオブジェクトへのアクセS**
   ```cpp
   // GIL保持中
   PyObject* py_dict = PyDict_New();
   PyDict_SetItemString(py_dict, "key", value);
   ```

2. **Pythonコールバック呼び出し**
   ```cpp
   // GIL保持中
   PyObject* result = PyObject_CallFunction(callback, "O", py_obj);
   ```

3. **例外の設定**
   ```cpp
   // GIL保持中
   PyErr_SetString(PyExc_ValueError, "Invalid frame");
   ```

---

## メモリ管理戦略

### C++側のメモリ管理

1. **RAII原則の徹底**
   ```cpp
   class LineBuffer {
   public:
       LineBuffer() { /* 初期化 */ }
       ~LineBuffer() { /* 自動クリーンアップ */ }
   private:
       std::string partial_line_;  // 自動管理
   };
   ```

2. **std::stringの活用**
   ```cpp
   // 動的メモリ管理を標準ライブラリに任せる
   std::string data = read_large_data();
   ```

3. **スマートポインタの使用**
   ```cpp
   std::unique_ptr<ProcessMonitor> monitor = 
       ProcessMonitor::create(pid);
   ```

### Python/C++境界のメモリ管理

1. **PyObject参照カウント**
   ```cpp
   PyObject* obj = PyDict_New();  // ref=1
   // ... 使用 ...
   Py_DECREF(obj);  // ref=0 → 解放
   ```

2. **所有権の明確化**
   ```cpp
   // 所有権をPythonに渡す（borrowed reference）
   PyObject* borrowed = PyTuple_GET_ITEM(tuple, 0);
   
   // 所有権を得る（new reference）
   PyObject* owned = PyTuple_GetItem(tuple, 0);
   Py_DECREF(owned);
   ```

---

## エラーハンドリング戦略

### C++側のエラー処理

1. **例外は使わない（Python C APIのため）**
   ```cpp
   // ❌ 避ける
   throw std::runtime_error("Error");
   
   // ✅ 推奨
   PyErr_SetString(PyExc_RuntimeError, "Error");
   return nullptr;
   ```

2. **std::optionalの活用**
   ```cpp
   std::optional<std::string> read_line() {
       if (error) {
           return std::nullopt;  // エラーを示す
       }
       return line;
   }
   ```

3. **エラーコードの返却**
   ```cpp
   enum class ErrorCode {
       SUCCESS,
       INVALID_FRAME,
       TIMEOUT,
       IO_ERROR
   };
   ```

### Python側のエラー処理

1. **明示的な例外クラス**
   ```python
   class NDJSONDecodeError(Exception):
       """NDJSON decoding failed"""
       
   class FrameAssemblyError(Exception):
       """Frame assembly failed"""
   ```

2. **asyncioの例外処理**
   ```python
   async def read_ndjson(self):
       try:
           async for line in self._readline():
               yield json.loads(line)
       except json.JSONDecodeError as e:
           logger.error(f"JSON decode error: {e}")
           raise NDJSONDecodeError(str(e)) from e
   ```

---

## パフォーマンス最適化ポイント

### C++側の最適化

1. **メモリコピーの最小化**
   ```cpp
   // ❌ 避ける（2回コピー）
   std::string temp = data;
   std::string result = process(temp);
   
   // ✅ 推奨（move）
   std::string result = process(std::move(data));
   ```

2. **reserve()で事前確保**
   ```cpp
   std::string buffer;
   buffer.reserve(1024 * 1024);  // 1MB予約
   ```

3. **string_viewの活用**
   ```cpp
   void process(std::string_view data) {
       // コピーなしで読み取り専用アクセス
   }
   ```

### Python側の最適化

1. **asyncioのバッチ処理**
   ```python
   # ✅ 複数フレームを一度に送信
   async with asyncio.TaskGroup() as tg:
       for frame in frames:
           tg.create_task(self.send_json(frame))
   ```

2. **generator式の活用**
   ```python
   # メモリ効率的
   async for event in self.stream():
       yield process(event)
   ```

---

## 拡張性の確保

### プラガブル設計

1. **フレーミング戦略の差し替え**
   ```python
   class FramingStrategy(ABC):
       @abstractmethod
       def should_split(self, data: str) -> bool: ...
   
   class FixedSizeStrategy(FramingStrategy):
       def should_split(self, data: str) -> bool:
           return len(data) > 64 * 1024
   ```

2. **パーサーの追加**
   ```python
   class CustomProtocol(NDJSONProtocol):
       def encode(self, obj):
           # カスタムエンコーディング
           return msgpack.packb(obj)
   ```

---

## まとめ

| 機能 | C++責務 | Python責務 | 境界 |
|------|---------|-----------|------|
| NDJSON | 行バッファリング、I/O | JSON encode/decode、API | `write_line()` |
| フレーム分割 | 分割・再構築 | プロトコル選択、API | `split()`, `assemble()` |
| ストリーム統合 | イベントマージ | asyncio統合、API | `pop_event()` |
| プロセス監視 | OS API呼び出し | イベントループ、API | `poll()` |

**原則**: 
- **速度が必要** → C++
- **柔軟性が必要** → Python
- **境界を明確に** → シンプルなC API

---

**作成日**: 2026年1月18日  
**バージョン**: 1.0  
**ステータス**: Draft
