#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Example: Using AutoAttachServerHandle and ServerHandleManager

Demonstrates the advanced server management features:
1. Automatic worker attachment when registering children
2. Dictionary-based configuration
3. Name-based instance management
"""

import sys
import asyncio
from typing import Optional, Dict

sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream.manager import AutoAttachServerHandle, get_server, configure_servers
from pipe_stream import worker


class MyAutoServer(AutoAttachServerHandle):
    """Custom server with automatic worker attachment."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.message_count = 0
    
    def on_message(self, child_id: int, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle messages."""
        self.message_count += 1
        # Strip Windows line endings
        message = message.rstrip(b'\r\n')
        print(f"[{pipe_name}:{child_id}] Message #{self.message_count}: {message.decode('utf-8', errors='replace')}")


async def example1_basic_auto_attach():
    """Example 1: Basic auto-attach with pipe configurations."""
    print("\n=== Example 1: Basic Auto-Attach ===\n")
    
    # Create server with pipe configurations
    pipe_configs = {
        'stdout': {
            'parser': {
                'type': 'delimiter',
                'delimiter': b'\n'
            },
            'enabled': True
        },
        'stderr': {
            'parser': {
                'type': 'delimiter',
                'delimiter': b'\n'
            },
            'enabled': True
        }
    }
    
    auto_server = MyAutoServer(pipe_configs=pipe_configs)
    print("Created server with auto-attach configuration")
    
    # Start a child process
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-c',
        '''
import sys
sys.stdout.write("stdout: Hello from child\\n")
sys.stdout.flush()
sys.stderr.write("stderr: Error message\\n")
sys.stderr.flush()
sys.stdout.write("stdout: Second message\\n")
sys.stdout.flush()
''',
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # Register child - workers automatically attached!
    child_id = auto_server.register_child(process)
    print(f"Registered child {child_id} - workers auto-attached to stdout and stderr!\n")
    
    # Wait for process
    await process.wait()
    await asyncio.sleep(0.5)
    
    print(f"\nTotal messages received: {auto_server.message_count}")
    print("Done!\n")


async def example2_config_based():
    """Example 2: Configuration-based initialization."""
    print("\n=== Example 2: Configuration-Based Initialization ===\n")
    
    # Define configuration
    config = {
        'watchdog_timeout': 0.5,
        'pipes': {
            'stdout': {
                'parser': {
                    'type': 'delimiter',
                    'delimiter': b'\n',
                    'strip_delimiter': False
                },
                'enabled': True
            }
        }
    }
    
    # Create server from config
    class ConfigServer(AutoAttachServerHandle):
        def on_message(self, child_id, pipe_name, message, metadata, stats):
            message = message.rstrip(b'\r\n')
            print(f"[Config Server] {message.decode('utf-8', errors='replace')}")
    
    # Use from_config factory method
    ConfigServer.__bases__ = (AutoAttachServerHandle,)
    config_server = ConfigServer.from_config(config)
    print("Created server from configuration dictionary")
    
    # Start child process
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-c',
        '''
import sys
sys.stdout.write("Config-based message 1\\n")
sys.stdout.flush()
sys.stdout.write("Config-based message 2\\n")
sys.stdout.flush()
''',
        stdout=asyncio.subprocess.PIPE
    )
    
    child_id = config_server.register_child(process, auto_attach=True)
    print(f"Registered child {child_id} with auto-attach\n")
    
    await process.wait()
    await asyncio.sleep(0.5)
    print("Done!\n")


async def example3_named_instances():
    """Example 3: Named server instances (like logging)."""
    print("\n=== Example 3: Named Server Instances ===\n")
    
    # Configure multiple named servers
    configure_servers({
        'servers': {
            'app_server': {
                'watchdog_timeout': 0.5,
                'pipes': {
                    'stdout': {
                        'parser': {'type': 'delimiter', 'delimiter': b'\n'}
                    }
                }
            },
            'monitor_server': {
                'watchdog_timeout': 1.0,
                'pipes': {
                    'stdout': {
                        'parser': {'type': 'delimiter', 'delimiter': b'\n'}
                    },
                    'stderr': {
                        'parser': {'type': 'delimiter', 'delimiter': b'\n'}
                    }
                }
            }
        }
    })
    print("Configured multiple named servers")
    
    # Get server by name
    app_server = get_server('app_server')
    print("Retrieved 'app_server' by name")
    
    # Override on_message for this instance
    def app_message_handler(child_id, pipe_name, message, metadata, stats):
        message = message.rstrip(b'\r\n')
        print(f"[app_server:{child_id}] {message.decode('utf-8', errors='replace')}")
    
    app_server.on_message = app_message_handler
    
    # Start child process
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-c',
        '''
import sys
sys.stdout.write("Message from app_server child\\n")
sys.stdout.flush()
sys.stdout.write("Another message\\n")
sys.stdout.flush()
''',
        stdout=asyncio.subprocess.PIPE
    )
    
    child_id = app_server.register_child(process)
    print(f"Registered child {child_id} to app_server\n")
    
    await process.wait()
    await asyncio.sleep(0.5)
    
    # Get another server
    monitor_server = get_server('monitor_server')
    print(f"\nRetrieved 'monitor_server' by name")
    print("Done!\n")


async def example4_hierarchical_names():
    """Example 4: Hierarchical server names."""
    print("\n=== Example 4: Hierarchical Server Names ===\n")
    
    # Get servers with dot notation (hierarchical naming)
    main_server = get_server('myapp')
    worker1_server = get_server('myapp.worker1')
    worker2_server = get_server('myapp.worker2')
    
    print(f"Created hierarchical servers:")
    print(f"  - myapp")
    print(f"  - myapp.worker1")
    print(f"  - myapp.worker2")
    
    print("\nEach server can have independent configuration and state")
    print("Done!\n")


async def main():
    """Run all examples."""
    print("=" * 60)
    print("AutoAttachServerHandle and ServerHandleManager Examples")
    print("=" * 60)
    
    await example1_basic_auto_attach()
    await example2_config_based()
    await example3_named_instances()
    await example4_hierarchical_names()
    
    print("=" * 60)
    print("All examples completed!")
    print("=" * 60)


if __name__ == '__main__':
    asyncio.run(main())
