#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test script with worker creation."""

import sys
import atexit
import io

sys.path.insert(0, r'E:\create\pymodule\pypipe')

def debug_exit():
    print("\n[DEBUG] atexit handler called", file=sys.stderr)

atexit.register(debug_exit)

try:
    from pipe_stream import worker
    
    print("Imported worker module")
    
    # Create a simple reader
    data = b"test1\ntest2\ntest3\n"
    reader = io.BytesIO(data)
    
    # Create parser config
    parser_config = worker.create_delimiter_parser(b'\n')
    print(f"Created parser config: {parser_config}")
    
    # Create callback
    messages = []
    def callback(msg, meta, stats):
        messages.append(msg)
        print(f"Received message: {msg}")
    
    # Create worker
    worker_handle = worker.create_worker(reader, parser_config, callback)
    print(f"Created worker: {worker_handle}")
    
    # Start worker (already started by create_worker)
    # worker.start_worker(worker_handle)
    print("Worker auto-started")
    
    # Wait a bit
    import time
    time.sleep(0.5)
    
    print("\n[DEBUG] Before stop_worker")
    
    # Stop worker
    try:
        worker.stop_worker(worker_handle)
        print("[DEBUG] stop_worker succeeded")
    except Exception as e:
        print(f"[ERROR] stop_worker failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
    
    print("[DEBUG] After stop_worker")
    
    # Delete worker
    print("[DEBUG] Before del worker_handle")
    del worker_handle
    print("[DEBUG] After del worker_handle")
    
    print(f"\nReceived {len(messages)} messages")
    print("Exiting normally...")
    
except Exception as e:
    import traceback
    print(f"\n[ERROR] Exception:", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    sys.exit(1)

sys.exit(0)
