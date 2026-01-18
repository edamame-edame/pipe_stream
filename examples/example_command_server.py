#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Example: Using BaseServerHandle for custom command handling

Demonstrates how to inherit from BaseServerHandle to implement
custom message/command routing logic.
"""

import sys
import asyncio
from typing import Optional, Dict

sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream.base import BaseServerHandle
from pipe_stream import server, worker


class CommandServer(BaseServerHandle):
    """Server with custom command handling.
    
    Routes messages based on prefixes:
    - CMD:xxx - Execute command
    - LOG:xxx - Log message
    - DATA:xxx - Process data
    """
    
    def __init__(self):
        """Initialize the command server."""
        handle = server.create_server()
        super().__init__(handle)
        self.command_count = 0
        self.log_count = 0
        self.data_count = 0
    
    def on_message(self, child_id: int, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle messages with command routing."""
        print(f"\n[Server] Message from child {child_id} ({pipe_name}):")
        print(f"  Raw: {message}")
        
        # Route based on prefix
        if message.startswith(b'CMD:'):
            self.handle_command(child_id, message[4:])
        elif message.startswith(b'LOG:'):
            self.handle_log(child_id, message[4:])
        elif message.startswith(b'DATA:'):
            self.handle_data(child_id, message[5:])
        else:
            print(f"  [Unknown message type]")
    
    def handle_command(self, child_id: int, command: bytes) -> None:
        """Handle a command from child process."""
        self.command_count += 1
        # Strip \r\n from Windows
        command = command.rstrip(b'\r\n')
        cmd_str = command.decode('utf-8', errors='replace')
        print(f"  [Command #{self.command_count}] {cmd_str}")
        
        # Execute command logic here
        if command == b'status':
            print(f"    -> Status: OK (child {child_id})")
        elif command == b'shutdown':
            print(f"    -> Shutdown requested by child {child_id}")
        else:
            print(f"    -> Unknown command: {cmd_str}")
    
    def handle_log(self, child_id: int, log_message: bytes) -> None:
        """Handle a log message from child process."""
        self.log_count += 1
        # Strip \r\n from Windows
        log_message = log_message.rstrip(b'\r\n')
        print(f"  [Log #{self.log_count}] {log_message.decode('utf-8', errors='replace')}")
    
    def handle_data(self, child_id: int, data: bytes) -> None:
        """Handle data from child process."""
        self.data_count += 1
        # Strip \r\n from Windows
        data = data.rstrip(b'\r\n')
        print(f"  [Data #{self.data_count}] {len(data)} bytes: {data[:50]}...")


async def main():
    """Example usage of CommandServer."""
    print("=== CommandServer Example ===\n")
    
    # Create command server
    cmd_server = CommandServer()
    print(f"Created command server")
    
    # Start a child process
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-c',
        '''
import sys
import time

# Send various message types
sys.stdout.write("CMD:status\\n")
sys.stdout.flush()
time.sleep(0.1)

sys.stdout.write("LOG:Application started\\n")
sys.stdout.flush()
time.sleep(0.1)

sys.stdout.write("DATA:Hello from child process!\\n")
sys.stdout.flush()
time.sleep(0.1)

sys.stdout.write("CMD:shutdown\\n")
sys.stdout.flush()
time.sleep(0.1)

sys.stdout.write("LOG:Application terminated\\n")
sys.stdout.flush()
''',
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # Register child and attach worker
    child_id = cmd_server.register_child(process)
    print(f"Registered child process: {child_id}")
    
    # Attach worker with delimiter parser
    # Note: Pass process.stdout directly as reader
    parser_config = worker.create_delimiter_parser(b'\n')
    
    # Create a reader wrapper for the asyncio StreamReader
    class AsyncReader:
        """Wrapper to make asyncio.StreamReader work with synchronous read()."""
        def __init__(self, stream_reader):
            self._reader = stream_reader
            self._loop = asyncio.get_event_loop()
        
        def read(self, size: int) -> bytes:
            """Read size bytes synchronously (blocks the thread)."""
            import concurrent.futures
            # Run the async read in a synchronous way
            future = asyncio.run_coroutine_threadsafe(
                self._reader.read(size), self._loop
            )
            return future.result()
    
    reader = AsyncReader(process.stdout)
    cmd_server.attach_worker(child_id, 'stdout', parser_config, reader)
    print(f"Attached worker to stdout")
    
    # Wait for process to complete
    print(f"\nWaiting for child process...\n")
    return_code = await process.wait()
    print(f"\nChild process exited with code: {return_code}")
    
    # Give workers time to process remaining messages
    await asyncio.sleep(0.5)
    
    # Cleanup is automatic - no need to call detach_worker/unregister_child
    # The destructor will handle it with a warning if needed
    
    print(f"\n=== Statistics ===")
    print(f"Commands: {cmd_server.command_count}")
    print(f"Logs: {cmd_server.log_count}")
    print(f"Data: {cmd_server.data_count}")
    print(f"\nDone!")


if __name__ == '__main__':
    asyncio.run(main())
