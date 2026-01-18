#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test if worker auto-stops on EOF."""

import sys
sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream import worker
import io
import time

print("Testing auto-stop on EOF...")

data = b"test\n"
reader = io.BytesIO(data)
parser_config = worker.create_delimiter_parser(b'\n')

def callback(msg, meta, stats):
    print(f"Got: {msg}")

worker_handle = worker.create_worker(reader, parser_config, callback)
print("Worker created")

time.sleep(0.5)

# Check if worker is still running
is_running = worker.is_worker_running(worker_handle)
print(f"Worker running: {is_running}")

if is_running:
    print("Stopping worker...")
    worker.stop_worker(worker_handle)
else:
    print("Worker already stopped, skipping stop_worker()")

print("About to delete handle...")
del worker_handle

print("Success! Exiting...")
sys.exit(0)
