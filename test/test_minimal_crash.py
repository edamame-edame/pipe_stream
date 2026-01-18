#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal test to isolate the crash."""

import sys
sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream import worker
import io
import time

print("Starting minimal test...")

# Create a reader that will EOF immediately
data = b"test\n"
reader = io.BytesIO(data)

# Create parser
parser_config = worker.create_delimiter_parser(b'\n')

# Create callback
def callback(msg, meta, stats):
    print(f"Got: {msg}")

print("Creating worker...")
worker_handle = worker.create_worker(reader, parser_config, callback)

print("Sleeping to let worker finish...")
time.sleep(0.5)

print("About to stop worker...")
try:
    worker.stop_worker(worker_handle)
    print("Stop succeeded!")
except Exception as e:
    print(f"Stop failed: {e}")
    import traceback
    traceback.print_exc()

print("About to exit...")
sys.exit(0)
