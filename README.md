# pipe_stream

High-performance stream parsing worker with Inter-Process Communication (IPC) support using Python C API.

## Overview

`pipe_stream` is a Python extension module that provides a C++-implemented stream parsing worker. It efficiently extracts messages from binary streams and processes them asynchronously. It also supports Inter-Process Communication (IPC) using standard input/output.

## Features

- **High Performance**: Fast parsing with C++-implemented parsers
- **Asynchronous**: Runs in separate threads without blocking Python's main thread
- **Flexible**: Supports 5 different parser types
- **GIL Optimized**: Acquires GIL only when necessary
- **IPC Support**: Server/Client modules for stdin/stdout-based IPC

## Module Structure

- **pipe_stream.worker** - Stream parsing worker
- **pipe_stream.server** - Manages multiple child processes (1:N communication)
- **pipe_stream.client** - Uses own stdin/stdout (1:1 communication)

## Supported Parsers

1. **DelimiterParser**: Extracts messages using termination delimiters
2. **DelimWithStartParser**: Start code + termination delimiter
3. **FixedLengthParser**: Fixed-length messages
4. **LengthPrefixedParser**: Length-prefixed messages
5. **HeaderFormatParser**: Structured header + payload

## Build and Installation

### Method 1: Build Scripts (Recommended)

**Windows (PowerShell):**
```powershell
# Full build + install
.\build.ps1 full

# Or run individually
.\build.ps1 build      # Build only
.\build.ps1 install    # Development mode install
.\build.ps1 rebuild    # Clean build
```

**Linux/macOS (Bash):**
```bash
# Grant execute permission (first time only)
chmod +x build.sh

# Full build + install
./build.sh full

# Or run individually
./build.sh build       # Build only
./build.sh install     # Development mode install
./build.sh rebuild     # Clean build
```

**Linux/macOS (Makefile):**
```bash
# Configure (first time only)
./configure

# Build
make

# Install
make install

# Development mode
make develop
```

### Method 2: Command Line (All Platforms)

```bash
# Build
python setup.py build

# Development mode install
pip install -e .
```

For detailed build instructions, see [docs/BUILD.md](docs/BUILD.md).

## Quick Start

### Worker - Newline-Delimited Messages

```python
import io
from pipe_stream.worker import (
    create_worker, 
    create_delimiter_parser, 
    start_worker, 
    stop_worker
)

# Data source
data = io.BytesIO(b"message1\nmessage2\nmessage3\n")

# Callback function
def on_message(data: bytes, meta: dict):
    print(f"Received: {data.decode()}")
    print(f"Sequence: {meta['sequence_id']}")

# Create parser
parser = create_delimiter_parser(delimiter=b'\n')

# Create and start worker
worker = create_worker(data, parser, on_message)
start_worker(worker)

# ... Worker is running ...

# Stop worker
stop_worker(worker)
```

### Fixed Length Parser

```python
import io
from pipe_stream.worker import (
    create_worker,
    create_fixed_length_parser,
    start_worker,
    stop_worker
)

data = io.BytesIO(b"aaaabbbbccccdddd")

def on_message(data: bytes, meta: dict):
    print(f"Message: {data.decode()}")

parser = create_fixed_length_parser(message_length=4)

worker = create_worker(data, parser, on_message)
start_worker(worker)
# ... processing ...
stop_worker(worker)
```

### Length-Prefixed Parser

```python
import io
from pipe_stream.worker import (
    create_worker,
    create_length_prefixed_parser,
    start_worker,
    stop_worker
)

# Each message: [4-byte length][payload]
data = io.BytesIO(b"\x00\x00\x00\x05hello\x00\x00\x00\x05world")

def on_message(data: bytes, meta: dict):
    print(f"Payload: {data.decode()}")

parser = create_length_prefixed_parser(
    length_bytes=4,
    byte_order='big'
)

worker = create_worker(data, parser, on_message)
start_worker(worker)
stop_worker(worker)
```

### Header Format Parser

```python
import io
from pipe_stream.worker import (
    create_worker,
    create_header_format_parser,
    start_worker,
    stop_worker
)

# Header: [type:1byte][flags:1byte][length:2bytes]
data = io.BytesIO(b"\x01\x00\x00\x05hello\x02\x01\x00\x03bye")

def on_message(data: bytes, meta: dict):
    print(f"Payload: {data.decode()}")

parser = create_header_format_parser(
    header_format='<BBH',  # struct format
    length_field_index=2
)

worker = create_worker(data, parser, on_message)
start_worker(worker)
stop_worker(worker)
```

## Parser Reference

All parser creation functions support common parameters:
- `max_message_size`: Maximum message size (default: 1MB)

### Delimiter Parser

```python
create_delimiter_parser(
    delimiter=b'\n',
    max_message_size=1048576
)
```

### Delimiter with Start Parser

```python
create_delim_with_start_parser(
    start_delimiter=b'<MSG>',
    end_delimiter=b'</MSG>',
    max_message_size=1048576
)
```

### Fixed Length Parser

```python
create_fixed_length_parser(
    message_length=1024
)
```

### Length-Prefixed Parser

```python
create_length_prefixed_parser(
    length_bytes=4,           # 1, 2, 4, or 8
    byte_order='big',         # 'big' or 'little'
    max_message_size=10485760
)
```

### Header Format Parser

```python
create_header_format_parser(
    header_format='<IHH',     # struct format string
    length_field_index=0,     # Which field contains the length
    max_message_size=10485760
)
```

## Callback Function

Callback functions should have the following signature:

```python
def callback(data: bytes, meta: dict) -> None:
    pass
```

### Parameters

- `data`: Message payload (bytes)
- `meta`: Metadata dictionary containing:
  - `sequence_id`: Message sequence number (starts from 0)
  - `timestamp_ns`: Timestamp in nanoseconds

## Server and Client Modules

For inter-process communication examples, see [USAGE.md](USAGE.md).

## Multi-Version Support

This project supports Python 3.8 through 3.14. Separate virtual environments are provided:

```bash
# Activate specific Python version
.\venv-3.8\Scripts\activate   # Python 3.8
.\venv-3.11\Scripts\activate  # Python 3.11
.\venv-3.14\Scripts\activate  # Python 3.14
```

## Documentation

- [USAGE.md](USAGE.md) - Comprehensive usage guide
- [docs/QUICKSTART.md](docs/QUICKSTART.md) - Quick start guide
- [docs/BUILD.md](docs/BUILD.md) - Detailed build instructions
- [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) - Project structure overview

## Testing

### Python Tests

```bash
pip install -r requirements-test.txt
pytest -v
```

### C++ Tests (GoogleTest)

```bash
cd pipe/tests
cmake .
cmake --build .
ctest
```

## Examples

See the `examples/` directory for more usage examples:
- `example_command_server.py` - Command routing example
- `example_message_client.py` - Message client example
- `example_watchdog.py` - Watchdog timeout example
- `example_manager.py` - Process manager example

## Requirements

- Python 3.8 or higher
- C++11 compatible compiler
- CMake 3.10+ (for C++ tests)

## License

MIT License

## Version

```python
from pipe_stream.worker import version
print(version())  # "0.1.0"
```
