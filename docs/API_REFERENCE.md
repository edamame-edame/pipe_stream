# API Reference

Complete API documentation for pipe_stream module extensions.

---

## Table of Contents

- [AsyncProcess](#asyncprocess) - Unified async process interface
- [NDJSON Protocol](#ndjson-protocol) - Line-delimited JSON communication
- [Framing Protocol](#framing-protocol) - Large data frame splitting
- [Stream Integration](#stream-integration) - Unified stdout/stderr streaming
- [Process Monitoring](#process-monitoring) - CPU/memory/thread/IO statistics

---

## AsyncProcess

High-level unified interface combining all features.

### Import

```python
from pipe_stream.async_process import AsyncProcess
```

### Constructor

```python
AsyncProcess(
    args: Union[str, List[str]],
    *,
    cwd: Optional[Union[str, Path]] = None,
    env: Optional[Dict[str, str]] = None,
    enable_monitoring: bool = True,
    enable_framing: bool = True,
    decode_output: bool = True,
    encoding: str = "utf-8",
    **kwargs
)
```

**Parameters:**
- `args` - Command and arguments (string or list)
- `cwd` - Working directory for subprocess
- `env` - Environment variables dictionary
- `enable_monitoring` - Enable process resource monitoring (default: True)
- `enable_framing` - Enable automatic frame splitting for large data (default: True)
- `decode_output` - Decode stdout/stderr to strings (default: True)
- `encoding` - Text encoding for output (default: "utf-8")
- `**kwargs` - Additional arguments for `asyncio.create_subprocess_exec`

### Methods

#### start()

```python
async def start() -> None
```

Start the subprocess. Called automatically by async context manager.

**Raises:**
- `RuntimeError` - If already started

#### close()

```python
async def close() -> None
```

Close subprocess gracefully. Attempts graceful shutdown (5s), then terminate (2s), then kill.

#### wait()

```python
async def wait(timeout: Optional[float] = None) -> int
```

Wait for process to complete.

**Parameters:**
- `timeout` - Maximum time to wait in seconds

**Returns:**
- Exit code

**Raises:**
- `asyncio.TimeoutError` - If timeout expires
- `RuntimeError` - If process not started

#### send_json()

```python
async def send_json(data: Any) -> None
```

Send JSON data to subprocess. Automatically uses framing for large data if enabled.

**Parameters:**
- `data` - Data to send (must be JSON serializable)

**Raises:**
- `RuntimeError` - If process not started

#### read_json()

```python
async def read_json(timeout: Optional[float] = None) -> Any
```

Read JSON data from subprocess. Automatically handles frame reassembly.

**Parameters:**
- `timeout` - Maximum time to wait in seconds

**Returns:**
- Decoded JSON data

**Raises:**
- `asyncio.TimeoutError` - If timeout expires
- `RuntimeError` - If process not started

#### communicate()

```python
async def communicate(data: Any, timeout: Optional[float] = None) -> Any
```

Send data and wait for response (convenience method).

**Parameters:**
- `data` - Data to send
- `timeout` - Maximum time to wait for response

**Returns:**
- Response data

#### stream()

```python
async def stream() -> AsyncGenerator[StreamEvent, None]
```

Get unified stream of stdout/stderr events.

**Yields:**
- `StreamEvent` with channel, timestamp, and data

**Raises:**
- `RuntimeError` - If process not started

#### create_filter()

```python
def create_filter(
    channel: Optional[str] = None,
    pattern: Optional[str] = None,
    predicate: Optional[Callable] = None
) -> StreamFilter
```

Create a stream filter for selective event processing.

**Parameters:**
- `channel` - Filter by channel ('stdout' or 'stderr')
- `pattern` - Filter by regex pattern in data
- `predicate` - Custom filter function

**Returns:**
- `StreamFilter` instance

#### get_stats()

```python
def get_stats() -> Optional[ProcessStats]
```

Get current process statistics.

**Returns:**
- `ProcessStats` with CPU/memory/thread/IO info, or None if monitoring disabled

#### is_monitor_available()

```python
def is_monitor_available() -> bool
```

Check if process monitoring is available.

**Returns:**
- True if monitoring is enabled and functional

### Properties

- `pid: Optional[int]` - Process ID (None if not started)
- `returncode: Optional[int]` - Exit code (None if still running)

### Methods (Status)

- `is_running() -> bool` - Check if process is running

### Example

```python
async with AsyncProcess(['python', 'worker.py']) as proc:
    # Send request
    await proc.send_json({'command': 'process', 'data': [1, 2, 3]})
    
    # Receive response
    response = await proc.read_json(timeout=5.0)
    
    # Monitor resources
    stats = proc.get_stats()
    print(f"CPU: {stats.cpu_percent:.1f}%")
    print(f"Memory: {stats.memory_rss_mb:.1f} MB")
    
    # Stream output
    async for event in proc.stream():
        if event.channel == 'stderr':
            print(f"[ERROR] {event.data}")
```

---

## NDJSON Protocol

Line-delimited JSON communication protocol.

### Import

```python
from pipe_stream.ndjson import NDJSONProtocol, NDJSONEncoder, NDJSONDecoder
```

### NDJSONProtocol

```python
NDJSONProtocol(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    encoding: str = "utf-8",
    errors: str = "strict"
)
```

**Methods:**

#### send_json()

```python
async def send_json(data: Any) -> None
```

Send JSON object as NDJSON line.

#### read_ndjson()

```python
async def read_ndjson() -> AsyncGenerator[Any, None]
```

Read NDJSON lines and yield decoded objects.

### NDJSONEncoder

```python
NDJSONEncoder(encoding: str = "utf-8")
```

**Methods:**

#### encode()

```python
def encode(data: Any) -> bytes
```

Encode data to NDJSON line (with newline).

### NDJSONDecoder

```python
NDJSONDecoder(encoding: str = "utf-8", errors: str = "strict")
```

**Methods:**

#### decode()

```python
def decode(line: bytes) -> Any
```

Decode NDJSON line to Python object.

### Example

```python
protocol = NDJSONProtocol(reader, writer)

# Send
await protocol.send_json({"message": "hello"})

# Receive
async for data in protocol.read_ndjson():
    print(data)
    break
```

---

## Framing Protocol

Automatic frame splitting for large data (>64KB).

### Import

```python
from pipe_stream.framing import FramingProtocol, Frame, FrameSplitter, FrameAssembler
```

### FramingProtocol

Extends NDJSONProtocol with automatic frame splitting/reassembly.

```python
FramingProtocol(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    encoding: str = "utf-8",
    frame_timeout: float = 30.0
)
```

**Methods:**

#### send_large_json()

```python
async def send_large_json(data: Any) -> None
```

Send JSON data with automatic frame splitting for large payloads.

#### read_framed()

```python
async def read_framed() -> AsyncGenerator[Any, None]
```

Read and reassemble framed messages.

### Frame

```python
@dataclass
class Frame:
    message_id: str    # UUID for message
    index: int         # Frame index (0-based)
    total: int         # Total frames in message
    payload: str       # Frame payload data
```

### Example

```python
protocol = FramingProtocol(reader, writer)

# Send large data (automatically split into frames)
large_data = {"data": "x" * 100000}
await protocol.send_large_json(large_data)

# Receive (automatically reassembled)
async for data in protocol.read_framed():
    print(len(data["data"]))  # 100000
    break
```

---

## Stream Integration

Unified stdout/stderr streaming with timestamps.

### Import

```python
from pipe_stream.stream import UnifiedStream, StreamEvent, StreamFilter
```

### UnifiedStream

```python
UnifiedStream(
    stdout_reader: Optional[asyncio.StreamReader] = None,
    stderr_reader: Optional[asyncio.StreamReader] = None,
    decode: bool = True,
    encoding: str = "utf-8",
    errors: str = "replace"
)
```

**Methods:**

#### stream()

```python
async def stream() -> AsyncGenerator[StreamEvent, None]
```

Get unified stream of stdout/stderr events in timestamp order.

### StreamEvent

```python
@dataclass
class StreamEvent:
    channel: Literal["stdout", "stderr"]  # Output channel
    timestamp: float                       # Event timestamp
    data: Union[str, bytes]               # Event data
```

### StreamFilter

```python
StreamFilter(
    channels: Optional[Set[str]] = None,
    pattern: Optional[str] = None,
    predicate: Optional[Callable] = None
)
```

**Methods:**

#### matches()

```python
def matches(event: StreamEvent) -> bool
```

Check if event matches filter criteria.

### Example

```python
stream = UnifiedStream(stdout_reader, stderr_reader)

# Stream all events
async for event in stream.stream():
    print(f"[{event.channel}] {event.data}")

# Filter stderr only
stream_filter = StreamFilter(channels={"stderr"})
async for event in stream.stream():
    if stream_filter.matches(event):
        print(f"ERROR: {event.data}")
```

---

## Process Monitoring

Process resource monitoring (CPU/memory/threads/IO).

### Import

```python
from pipe_stream.monitoring import ProcessMonitor, ProcessStats
```

### ProcessMonitor

```python
ProcessMonitor(pid: int)
```

**Parameters:**
- `pid` - Process ID to monitor

**Raises:**
- `ValueError` - If process does not exist

**Methods:**

#### get_stats()

```python
def get_stats() -> ProcessStats
```

Get current process statistics. CPU percentage calculated from previous call.

**Returns:**
- `ProcessStats` object

**Raises:**
- `RuntimeError` - If unable to retrieve statistics

#### is_running()

```python
def is_running() -> bool
```

Check if process is still running.

#### get_exit_code()

```python
def get_exit_code() -> Optional[int]
```

Get process exit code if terminated.

### ProcessStats

```python
@dataclass
class ProcessStats:
    # CPU statistics
    cpu_percent: float         # CPU usage % (0-100 per core)
    user_time_ms: int         # User mode CPU time (ms)
    system_time_ms: int       # System mode CPU time (ms)
    
    # Memory statistics
    memory_rss_bytes: int     # Resident Set Size (bytes)
    memory_vms_bytes: int     # Virtual Memory Size (bytes)
    memory_peak_bytes: int    # Peak memory usage (bytes)
    
    # Thread statistics
    thread_count: int         # Number of threads
    
    # I/O statistics
    io_read_bytes: int        # Bytes read from I/O
    io_write_bytes: int       # Bytes written to I/O
    io_read_count: int        # Number of read operations
    io_write_count: int       # Number of write operations
    
    # Timestamp
    timestamp: datetime       # Snapshot timestamp
```

**Properties:**
- `memory_rss_mb: float` - RSS in megabytes
- `memory_vms_mb: float` - VMS in megabytes
- `memory_peak_mb: float` - Peak memory in megabytes
- `total_cpu_time_ms: int` - Total CPU time (user + system)

**Methods:**

#### calculate_cpu_usage()

```python
def calculate_cpu_usage(previous: ProcessStats) -> float
```

Calculate CPU usage between two snapshots.

### Example

```python
monitor = ProcessMonitor(process.pid)

# Get statistics
stats = monitor.get_stats()
print(f"CPU: {stats.cpu_percent:.1f}%")
print(f"Memory: {stats.memory_rss_mb:.1f} MB")
print(f"Threads: {stats.thread_count}")
print(f"I/O Read: {stats.io_read_bytes / 1024:.1f} KB")

# Check status
if not monitor.is_running():
    exit_code = monitor.get_exit_code()
    print(f"Process exited with code: {exit_code}")
```

---

## Dependencies

### Runtime Dependencies

- **psutil** (>=5.9.0) - Process monitoring and system information
  - Used by: `pipe_stream.monitoring` module

Install dependencies:

```bash
pip install -r requirements.txt
```

Or install package with dependencies:

```bash
pip install -e .
```

---

## Error Handling

### Common Exceptions

#### RuntimeError
- Process not started when calling communication methods
- Unable to retrieve process statistics

#### asyncio.TimeoutError
- Timeout expired while waiting for response
- Timeout expired while waiting for process to complete

#### ValueError
- Invalid process ID when creating ProcessMonitor
- Invalid configuration parameters

### Best Practices

```python
async with AsyncProcess(['python', 'worker.py']) as proc:
    try:
        # Use timeout for operations
        response = await proc.read_json(timeout=5.0)
    except asyncio.TimeoutError:
        print("Request timed out")
    except RuntimeError as e:
        print(f"Process error: {e}")
```

---

## Performance Considerations

### Frame Splitting

- Enabled by default (`enable_framing=True`)
- Automatically splits data >64KB
- Small overhead for small messages
- Disable for maximum performance with small messages: `enable_framing=False`

### Process Monitoring

- Enabled by default (`enable_monitoring=True`)
- Minimal overhead (~1% CPU)
- Disable if not needed: `enable_monitoring=False`

### Stream Decoding

- Enabled by default (`decode_output=True`)
- Decodes bytes to strings automatically
- Disable for binary data: `decode_output=False`

---

## Platform Support

- **Windows** - Full support (Windows 10/11)
- **Linux** - Full support (kernel 2.6+)
- **macOS** - Full support (10.12+)

### Platform-Specific Notes

#### Windows
- Process monitoring uses Win32 APIs
- Thread count via Thread32First/Thread32Next
- I/O counters via GetProcessIoCounters

#### Linux/macOS
- Process monitoring via psutil library
- /proc filesystem on Linux
- System calls on macOS
