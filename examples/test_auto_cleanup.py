#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify automatic cleanup warnings
"""

import sys
import asyncio
import gc
import warnings

sys.path.insert(0, r'E:\create\pymodule\pypipe')

# Enable ResourceWarning display
warnings.simplefilter('always', ResourceWarning)

from pipe_stream.base import BaseServerHandle, BaseClientHandle
from pipe_stream import server, client, worker
import os


class SimpleServer(BaseServerHandle):
    def __init__(self):
        handle = server.create_server()
        super().__init__(handle)
    
    def on_message(self, child_id, pipe_name, message, metadata, stats):
        print(f"Got message: {message}")


class SimpleClient(BaseClientHandle):
    def __init__(self):
        handle = client.create_client()
        super().__init__(handle)
    
    def on_message(self, pipe_name, message, metadata, stats):
        print(f"Got message: {message}")


async def test_server_auto_cleanup():
    """Test that server auto-cleanup warning is shown."""
    print("\n=== Test 1: Server Auto-Cleanup ===")
    
    simple_server = SimpleServer()
    
    # Start a simple child process
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-c', 'import time; print("Hello"); time.sleep(0.1)',
        stdout=asyncio.subprocess.PIPE
    )
    
    # Register child and attach worker
    child_id = simple_server.register_child(process)
    
    # Attach worker to stdout
    parser_config = worker.create_delimiter_parser(b'\n')
    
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
    simple_server.attach_worker(child_id, 'stdout', parser_config, reader)
    
    # Don't call unregister_child - let destructor handle it
    print("Registered child and attached worker, now deleting server object without cleanup...")
    print(f"Reference count before del: {sys.getrefcount(simple_server)}")
    sys.stdout.flush()
    sys.stderr.flush()
    simple_server_id = id(simple_server)
    del simple_server  # This should trigger warning
    print(f"After del, running gc.collect...")
    gc.collect()  # Force garbage collection to trigger destructor
    print(f"gc.collect() returned")
    await asyncio.sleep(0.1)  # Wait a bit
    sys.stdout.flush()
    sys.stderr.flush()
    print("Server object deleted")
    
    await process.wait()


def test_client_auto_cleanup():
    """Test that client auto-cleanup warning is shown."""
    print("\n=== Test 2: Client Auto-Cleanup ===")
    
    simple_client = SimpleClient()
    
    # Create a fake stdin pipe
    read_fd, write_fd = os.pipe()
    stdin_reader = os.fdopen(read_fd, 'rb', buffering=0)
    fake_stdin = os.fdopen(write_fd, 'wb', buffering=0)
    
    # Attach worker
    parser_config = worker.create_delimiter_parser(b'\n')
    simple_client.attach_worker('stdin', parser_config, stdin_reader)
    
    # Write one message
    fake_stdin.write(b"Test message\n")
    fake_stdin.close()
    
    # Don't call detach_worker - let destructor handle it
    print("Attached worker, now deleting client object without cleanup...")
    del simple_client  # This should trigger warning
    gc.collect()  # Force garbage collection to trigger destructor
    print("Client object deleted")
    
    stdin_reader.close()


async def main():
    """Run all tests."""
    print("Testing automatic cleanup warnings...")
    
    await test_server_auto_cleanup()
    test_client_auto_cleanup()
    
    print("\n=== All Tests Complete ===")
    print("You should have seen warnings above about automatic cleanup.")


if __name__ == '__main__':
    asyncio.run(main())
