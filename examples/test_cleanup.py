#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test automatic cleanup on Python exit.
This test creates workers and then exits - cleanup handler should stop all workers.
"""

import sys
import io
import time

# Add parent directory to path
sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream.worker import create_worker, create_delimiter_parser

class TestReader:
    """Reader that simulates slow reading."""
    def __init__(self):
        self.data = b"message1\nmessage2\nmessage3\n"
        self.index = 0
        print(f"[TestReader] Created with {len(self.data)} bytes")
    
    def read(self, size):
        if self.index >= len(self.data):
            print(f"[TestReader] EOF reached")
            return b''
        
        chunk = self.data[self.index:self.index + size]
        self.index += size
        print(f"[TestReader] read({size}) -> {len(chunk)} bytes")
        time.sleep(0.1)  # Simulate slow I/O
        return chunk

def callback(message_bytes, sequence_id, timestamp_ns):
    print(f"[Callback] Message #{sequence_id}: {message_bytes}")

def main():
    print("=== Testing Worker Cleanup on Exit ===\n")
    
    # Create reader
    reader = TestReader()
    
    # Create parser
    parser_config = create_delimiter_parser(b'\n')
    print(f"[Test] Parser: delimiter")
    
    # Create worker (automatically started)
    worker = create_worker(
        reader=reader,
        parser_config=parser_config,
        callback=callback
    )
    
    print(f"[Test] Worker created and started: {worker}")
    
    # Wait a bit to let worker process some data
    time.sleep(2.0)
    
    # Exit WITHOUT calling stop() - cleanup handler should handle it
    print("\n[Test] Exiting Python - cleanup handler should stop worker automatically")
    print("[Test] If you see this message and no crash, cleanup is working!")
    sys.exit(0)  # Normal exit - triggers Py_AtExit callbacks

if __name__ == '__main__':
    main()
