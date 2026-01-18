# AutoAttachServerHandle and ServerHandleManager

## Overview

The `pipe_stream.manager` module provides advanced features:

1. **Automatic Worker Attachment** - Workers are automatically attached when registering child processes
2. **Dictionary-Based Configuration** - Configuration style similar to `logging.dictConfig`
3. **Name-Based Management** - Instance management like `logging.getLogger()`

## AutoAttachServerHandle

When you register a child process, workers are automatically attached based on configuration.

### Basic Usage

```python
from pipe_stream.manager import AutoAttachServerHandle

# Define pipe configurations
pipe_configs = {
    'stdout': {
        'parser': {'type': 'delimiter', 'delimiter': b'\n'},
        'enabled': True
    },
    'stderr': {
        'parser': {'type': 'delimiter', 'delimiter': b'\n'},
        'enabled': True
    }
}

# Create server
class MyServer(AutoAttachServerHandle):
    def on_message(self, child_id, pipe_name, message, metadata, stats):
        print(f"[{pipe_name}] {message.decode()}")

server = MyServer(pipe_configs=pipe_configs)

# Register child process - workers are automatically attached
child_id = server.register_child(process)
```

### Configuration-Based Initialization

```python
config = {
    'watchdog_timeout': 0.5,
    'pipes': {
        'stdout': {
            'parser': {'type': 'delimiter', 'delimiter': b'\n'},
            'enabled': True
        }
    }
}

server = MyServer.from_config(config)
```

## ServerHandleManager

Like the logging module, manages server instances by name.

### Basic Usage

```python
from pipe_stream.manager import get_server, configure_servers

# Configure multiple servers
configure_servers({
    'servers': {
        'app_server': {
            'watchdog_timeout': 0.5,
            'pipes': {
                'stdout': {'parser': {'type': 'delimiter', 'delimiter': b'\n'}}
            }
        },
        'monitor_server': {
            'watchdog_timeout': 1.0,
            'pipes': {
                'stdout': {'parser': {'type': 'delimiter', 'delimiter': b'\n'}},
                'stderr': {'parser': {'type': 'delimiter', 'delimiter': b'\n'}}
            }
        }
    }
})

# Get server by name
app_server = get_server('app_server')
monitor_server = get_server('monitor_server')
```

### Hierarchical Names

```python
# Use dot notation for hierarchical names
main_server = get_server('myapp')
worker1_server = get_server('myapp.worker1')
worker2_server = get_server('myapp.worker2')
```

## Parser Configuration

Supported parser types:

### Delimiter Parser

```python
{
    'type': 'delimiter',
    'delimiter': b'\n',
    'max_message_size': 1048576  # Optional
}
```

### Fixed Length Parser

```python
{
    'type': 'fixed_length',
    'message_size': 1024
}
```

### Length Prefixed Parser

```python
{
    'type': 'length_prefixed',
    'length_field_size': 4,
    'max_message_size': 1048576  # Optional
}
```

### Delimiter with Start Code Parser

```python
{
    'type': 'delim_with_start',
    'start_delimiter': b'<START>',
    'end_delimiter': b'<END>',
    'max_message_size': 1048576  # Optional
}
```

### Header Format Parser

```python
{
    'type': 'header_format',
    'struct_format': 'I',  # struct format string
    'length_field_index': 0,
    'max_message_size': 1048576  # Optional
}
```

## Complete Example

```python
import asyncio
from pipe_stream.manager import AutoAttachServerHandle, get_server, configure_servers

class MyAppServer(AutoAttachServerHandle):
    def on_message(self, child_id, pipe_name, message, metadata, stats):
        print(f"[{pipe_name}:{child_id}] {message.decode('utf-8', errors='replace')}")

async def main():
    # Initialize servers with configuration
    configure_servers({
        'servers': {
            'app': {
                'watchdog_timeout': 0.5,
                'pipes': {
                    'stdout': {
                        'parser': {'type': 'delimiter', 'delimiter': b'\n'},
                        'enabled': True
                    }
                }
            }
        }
    })
    
    # Get server
    app_server = get_server('app')
    
    # Set custom handler
    class CustomServer(MyAppServer):
        pass
    
    # Or override on_message directly
    def custom_handler(child_id, pipe_name, message, metadata, stats):
        print(f"Custom: {message.decode()}")
    
    app_server.on_message = custom_handler
    
    # Launch child process
    process = await asyncio.create_subprocess_exec(
        'python', '-c', 'print("Hello World")',
        stdout=asyncio.subprocess.PIPE
    )
    
    # Register - workers are automatically attached
    child_id = app_server.register_child(process)
    
    await process.wait()
    await asyncio.sleep(0.5)

if __name__ == '__main__':
    asyncio.run(main())
```

## Benefits

1. **Code Simplicity** - No need to manually attach workers
2. **Centralized Configuration** - Manage all settings in dictionaries
3. **Reusability** - Share and reuse instances by name
4. **Hierarchical Management** - Logically group using dot notation
5. **Automatic Cleanup** - Resources are automatically released on program exit

## Notes

- `AutoAttachServerHandle` inherits from `BaseServerHandle`, so all basic functionality is available
- To disable automatic attachment, use `register_child(process, auto_attach=False)`
- Setting `'enabled': False` in pipe configuration prevents automatic attachment for that pipe
