#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Example: Using watchdog timeout for slow message processing detection

Demonstrates how to use the watchdog_timeout parameter to detect
when message processing takes too long.
"""

import sys
import asyncio
import time
from typing import Optional, Dict

sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream.base import BaseServerHandle
from pipe_stream import server, worker


class WatchdogServer(BaseServerHandle):
    """Server with watchdog timeout enabled."""
    
    def __init__(self):
        """Initialize the server with 0.2 second watchdog timeout."""
        handle = server.create_server()
        # Set watchdog_timeout to 0.2 seconds (will trigger on 0.5s sleep)
        super().__init__(handle, watchdog_timeout=0.2)
        self.message_count = 0
    
    def on_message(self, child_id: int, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle messages with simulated slow processing."""
        self.message_count += 1
        message = message.rstrip(b'\r\n')
        msg_str = message.decode('utf-8', errors='replace')
        
        print(f"[Message #{self.message_count}] {msg_str}")
        
        # Simulate slow processing for some messages
        if b'SLOW' in message:
            print(f"  -> Processing slowly (0.5 seconds)...")
            time.sleep(0.5)  # Reduced to avoid blocking too long
            print(f"  -> Done!")
        else:
            print(f"  -> Fast processing")


async def main():
    """Example usage of WatchdogServer."""
    print("=== Watchdog Server Example ===\n")
    
    # Create watchdog server with 0.2 second timeout
    wd_server = WatchdogServer()
    print(f"Created server with 0.2s watchdog timeout\n")
    
    # Start a child process
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-c',
        '''
import sys
import time

# Send fast messages
sys.stdout.write("Fast message 1\\n")
sys.stdout.flush()
time.sleep(0.1)

# Send slow message (will trigger watchdog)
sys.stdout.write("SLOW message (this will take 0.5 seconds)\\n")
sys.stdout.flush()
time.sleep(0.1)

# Send more fast messages
sys.stdout.write("Fast message 2\\n")
sys.stdout.flush()
time.sleep(0.1)

sys.stdout.write("Another SLOW message\\n")
sys.stdout.flush()
time.sleep(0.1)

sys.stdout.write("Final fast message\\n")
sys.stdout.flush()
''',
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # Register child and attach worker
    child_id = wd_server.register_child(process)
    print(f"Registered child process: {child_id}\n")
    
    # Attach worker with delimiter parser
    parser_config = worker.create_delimiter_parser(b'\n')
    
    # Create AsyncReader wrapper
    class AsyncReader:
        def __init__(self, stream_reader):
            self._reader = stream_reader
            self._loop = asyncio.get_event_loop()
        
        def read(self, size: int) -> bytes:
            import concurrent.futures
            future = asyncio.run_coroutine_threadsafe(
                self._reader.read(size), self._loop
            )
            return future.result()
    
    reader = AsyncReader(process.stdout)
    wd_server.attach_worker(child_id, 'stdout', parser_config, reader)
    print(f"Attached worker to stdout\n")
    
    # Wait for process to complete
    print(f"Processing messages...\n")
    return_code = await process.wait()
    print(f"\nChild process exited with code: {return_code}")
    
    # Give workers time to process remaining messages
    print("Waiting for workers to finish...")
    await asyncio.sleep(1.0)
    
    # Cleanup is automatic - no need to call detach_worker/unregister_child
    # The destructor will handle it with a warning if needed
    
    print(f"\n=== Statistics ===")
    print(f"Total messages: {wd_server.message_count}")
    print(f"\nNote: You should see watchdog warnings for SLOW messages")
    print(f"Done!")


if __name__ == '__main__':
    asyncio.run(main())
