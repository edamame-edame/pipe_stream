# Quick Start Guide

## Overview

pipe_stream is a high-performance Python module for asynchronous process management with advanced features:
- **NDJSON/Framing** - Structured data communication with automatic frame splitting
- **Unified Streaming** - Combined stdout/stderr with timestamps and filtering
- **Process Monitoring** - Real-time CPU/memory/thread/IO statistics
- **Async/Await** - Modern asyncio-based API

## Installation

```bash
# Install with dependencies
pip install -e .

# Dependencies will be automatically installed:
# - psutil>=5.9.0
```

## Quick Examples

### 1. Basic AsyncProcess Usage

```python
import asyncio
from pipe_stream.async_process import AsyncProcess

async def main():
    # Create subprocess with async context manager
    async with AsyncProcess(['python', 'worker.py']) as proc:
        # Send JSON data
        await proc.send_json({'command': 'process', 'data': [1, 2, 3]})
        
        # Receive response
        response = await proc.read_json(timeout=5.0)
        print(f"Result: {response}")

asyncio.run(main())
```

### 2. Process Monitoring

```python
async with AsyncProcess(['python', 'worker.py']) as proc:
    # Get process statistics
    stats = proc.get_stats()
    
    print(f"CPU: {stats.cpu_percent:.1f}%")
    print(f"Memory: {stats.memory_rss_mb:.1f} MB")
    print(f"Threads: {stats.thread_count}")
```

### 3. Stream Output

```python
async with AsyncProcess(['python', 'worker.py']) as proc:
    # Stream stdout and stderr
    async for event in proc.stream():
        channel = "OUT" if event.channel == "stdout" else "ERR"
        print(f"[{channel}] {event.data}")
```

### 4. Filter Stderr Only

```python
async with AsyncProcess(['python', 'worker.py']) as proc:
    # Create filter for stderr
    error_filter = proc.create_filter(channel="stderr")
    
    async for event in proc.stream():
        if error_filter.matches(event):
            print(f"ERROR: {event.data}")
```

### 5. Large Data Handling

```python
# Automatic frame splitting for data >64KB
async with AsyncProcess(
    ['python', 'worker.py'],
    enable_framing=True  # Default: enabled
) as proc:
    # Large data automatically split into frames
    large_data = {"data": "x" * 100000}
    await proc.send_json(large_data)
    
    # Response automatically reassembled
    response = await proc.read_json()
```

## Complete Example

```python
import asyncio
from pipe_stream.async_process import AsyncProcess

async def process_worker():
    """Example with all features"""
    async with AsyncProcess(
        ['python', 'worker.py'],
        enable_monitoring=True,    # Enable monitoring
        enable_framing=True,       # Enable frame splitting
        decode_output=True         # Decode output to strings
    ) as proc:
        print(f"Process PID: {proc.pid}")
        
        # Send request
        await proc.send_json({
            'command': 'process',
            'data': 'input data'
        })
        
        # Receive response with timeout
        response = await proc.read_json(timeout=10.0)
        print(f"Response: {response}")
        
        # Monitor resources
        stats = proc.get_stats()
        if stats:
            print(f"CPU: {stats.cpu_percent:.1f}%")
            print(f"Memory: {stats.memory_rss_mb:.2f} MB")
        
        # Stream output
        stderr_filter = proc.create_filter(channel="stderr")
        async for event in proc.stream():
            if stderr_filter.matches(event):
                print(f"[ERROR] {event.data}")

asyncio.run(process_worker())
```

## More Examples

Check the `examples/` directory for detailed examples:
- `example_async_process_basic.py` - Basic usage patterns
- `example_async_process_monitoring.py` - Resource monitoring
- `example_async_process_streaming.py` - Stream filtering
- `example_async_process_advanced.py` - Production patterns

## Legacy Worker API

The original worker API is still available:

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

For legacy API details, see [USAGE.md](../USAGE.md).

## API Reference

See [API_REFERENCE.md](API_REFERENCE.md) for complete API documentation.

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

See [BUILD.md](BUILD.md) for detailed build instructions.

## Running Tests

```bash
# Run all tests
pytest test/ -v

# Run specific feature tests
pytest test/test_async_process.py -v
pytest test/test_ndjson.py -v
pytest test/test_framing.py -v
pytest test/test_stream.py -v
pytest test/test_monitoring.py -v
```

## Features Summary

| Feature | Description | Default |
|---------|-------------|---------|
| NDJSON Protocol | Line-delimited JSON communication | Enabled |
| Frame Splitting | Automatic splitting for data >64KB | Enabled |
| Unified Streaming | Combined stdout/stderr with timestamps | Enabled |
| Process Monitoring | CPU/memory/thread/IO statistics | Enabled |
| Stream Filtering | Filter by channel/pattern/predicate | Available |
| Async Context Manager | Automatic resource cleanup | Supported |

## Platform Support

- ✅ Windows 10/11
- ✅ Linux (kernel 2.6+)
- ✅ macOS (10.12+)

## Dependencies

- **Python** 3.8+
- **psutil** >=5.9.0 (automatically installed)

## Next Steps

1. Read [API_REFERENCE.md](API_REFERENCE.md) for detailed API documentation
2. Explore examples in `examples/` directory
3. Check [BUILD.md](BUILD.md) for build configuration options
4. See [USAGE.md](../USAGE.md) for legacy worker API
