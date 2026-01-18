# Quick Start Guide

## Overview

pipe_stream is a high-speed stream parsing worker built with Python C API.

## Installation

```bash
# Build and install
python setup.py build
python setup.py install

# Or install in development mode
pip install -e .
```

## Usage Example

```python
import io
from pipe_stream.worker import create_worker, stop_worker

data = io.BytesIO(b"hello\nworld\n")

def callback(data: bytes, meta: dict):
    print(f"Received: {data.decode()}")

parser = create_delimiter_parser(delimiter=b'\n')

handle = create_worker(data, parser, callback)
# ... processing ...
stop_worker(handle)
```

For more details, see [USAGE.md](../USAGE.md).

## Running Tests

```bash
# Python tests
pip install -r requirements-test.txt
pytest pipe/tests/test_msgstream.py -v

# C++ tests
cd pipe/tests
cmake .
cmake --build .
ctest
```

## Building from Source

### Windows

```powershell
.\build.ps1 full
```

### Linux/macOS

```bash
chmod +x build.sh
./build.sh full
```

Or using Makefile:

```bash
./configure
make
make install
```

See [BUILD.md](BUILD.md) for detailed build instructions.
