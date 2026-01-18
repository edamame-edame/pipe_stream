# pipe_stream Module Usage Guide

## Overview

pipe_stream is a module that provides Inter-Process Communication (IPC) using standard input/output streams.

### Three Submodules

1. **pipe_stream.worker** - Worker that parses messages from streams
2. **pipe_stream.server** - Manages multiple child processes (1:N communication)
3. **pipe_stream.client** - Uses its own stdin/stdout (1:1 communication)

## Architecture

### PipeServer (Parent Process)
- Spawns and manages multiple child processes via `asyncio.subprocess.Process`
- Assigns each child process's `stdin`/`stdout`/`stderr` (StreamReader/StreamWriter) to workers
- Only one worker can be assigned per pipe
- **Use case**: Separate pipes for logging and communication (e.g., stdout=communication, stderr=logs)

### PipeClient (Child Process)
- Uses its own `sys.stdin.buffer` / `sys.stdout.buffer` / `sys.stderr.buffer`
- Communicates 1:1 with parent process
- A client can also have other clients as children
- **Constraint**: Circular calls are forbidden (parent→child is OK, child→parent is not)

## Basic Usage

### 1. Creating a Worker (Common)

```python
from pipe_stream.worker import (
    create_worker, 
    create_delimiter_parser,
    start_worker, 
    stop_worker
)

# Create parser (newline-delimited)
parser = create_delimiter_parser(delimiter=b'\n')

# Callback function
def on_message(data: bytes, meta: dict):
    print(f"Received: {data.decode()}")

# Create worker
worker = create_worker(
    reader=stream,  # StreamReader or BytesIO
    parser=parser,
    callback=on_message
)

# Start worker
start_worker(worker)

# When done
stop_worker(worker)
```

### 2. Server Usage (Parent Process)

```python
import asyncio
from pipe_stream.server import (
    create_server, 
    register_child, 
    attach_worker,
    unregister_child
)
from pipe_stream.worker import create_worker, create_delimiter_parser, start_worker

async def main():
    # Create server
    server = create_server()
    
    # Spawn child process
    child_proc = await asyncio.create_subprocess_exec(
        "python", "child.py",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # Register child process
    child_id = register_child(server, child_proc)
    
    # Create and attach worker
    parser = create_delimiter_parser(b'\n')
    worker = create_worker(child_proc.stdout, parser, callback)
    attach_worker(server, child_id, "stdout", worker)
    start_worker(worker)
    
    # Send message to child process
    child_proc.stdin.write(b"Hello\n")
    await child_proc.stdin.drain()
    
    # Cleanup
    await child_proc.wait()
    unregister_child(server, child_id)

asyncio.run(main())
```

### 3. Client Usage (Child Process)

```python
import sys
from pipe_stream.client import create_client, attach_worker
from pipe_stream.worker import create_worker, create_delimiter_parser, start_worker

# Create client
client = create_client()

# Attach worker to stdin
parser = create_delimiter_parser(b'\n')
worker = create_worker(
    sys.stdin.buffer,  # BytesIO
    parser,
    callback
)
attach_worker(client, "stdin", worker)
start_worker(worker)

# Write to stdout to send to parent process
sys.stdout.write("Hello from child\n")
sys.stdout.flush()
```

## Parser Types

```python
from pipe_stream.worker import (
    create_delimiter_parser,
    create_delim_with_start_parser,
    create_fixed_length_parser,
    create_length_prefixed_parser,
    create_header_format_parser
)

# 1. Delimiter-separated
parser = create_delimiter_parser(delimiter=b'\n', max_message_size=1048576)

# 2. Start and end delimiters
parser = create_delim_with_start_parser(
    start_delimiter=b'<MSG>',
    end_delimiter=b'</MSG>',
    max_message_size=1048576
)

# 3. Fixed length
parser = create_fixed_length_parser(message_length=1024)

# 4. Length-prefixed
parser = create_length_prefixed_parser(
    length_bytes=4,
    byte_order='big',  # 'big' or 'little'
    max_message_size=10485760
)

# 5. Header format (structured)
parser = create_header_format_parser(
    header_format='<IHH',  # struct format
    length_field_index=0,
    max_message_size=10485760
)
```

## Best Practices

### stdout vs stderr Usage

- **stdout**: Communication (structured messages)
- **stderr**: Logging (debug info, error messages)

```python
# Child process side
sys.stdout.write("MESSAGE\n")  # Send to parent process
sys.stdout.flush()

print("Debug info", file=sys.stderr)  # Log output
```

### Preventing Circular Calls

```
OK:
  Parent Process (Server)
    → Child Process 1 (Client)
    → Child Process 2 (Client)
      → Grandchild Process (Client)

NG:
  Parent Process (Server)
    → Child Process (Server + Client)
      → Calls Parent Process  # Circular reference!
```

## Running Examples

```bash
# Build
python setup.py build

# Run server example (parent process)
python examples/server_example.py

# Run client example standalone (as child process)
python examples/client_example.py
```

## Notes

1. **GIL Management**: The C++ side automatically acquires/releases GIL when calling Python callbacks
2. **Thread Safety**: Worker uses internal threads, so callbacks must be thread-safe
3. **Buffering**: Don't forget `sys.stdout.flush()` (buffering may delay messages)
4. **Error Handling**: Parser calls error callback when `max_message_size` is exceeded

## API Reference

### pipe_stream.worker

- `create_worker(reader, parser, callback, error_callback=None) -> WorkerHandle`
- `start_worker(handle) -> None`
- `stop_worker(handle) -> None`
- `is_worker_running(handle) -> bool`

### pipe_stream.server

- `create_server() -> ServerHandle`
- `register_child(handle, process) -> int`  # Returns child_id
- `attach_worker(handle, child_id, pipe_name, worker_handle) -> None`
- `detach_worker(handle, child_id, pipe_name) -> None`
- `unregister_child(handle, child_id) -> None`
- `get_children(handle) -> list[int]`
- `get_process(handle, child_id) -> asyncio.subprocess.Process`

### pipe_stream.client

- `create_client() -> ClientHandle`
- `attach_worker(handle, pipe_name, worker_handle) -> None`
- `detach_worker(handle, pipe_name) -> None`
- `get_worker(handle, pipe_name) -> WorkerHandle`
- `get_workers(handle) -> dict[str, WorkerHandle]`

## Version Information

```python
from pipe_stream.worker import version
print(version())  # "0.1.0"
```
