#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test without calling stop_worker."""

import sys
sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream import worker
import io
import time

print("Test: Create worker and let it auto-cleanup")

data = b"test\n"
reader = io.BytesIO(data)
parser_config = worker.create_delimiter_parser(b'\n')

def callback(msg, meta, stats):
    print(f"Got: {msg}")

worker_handle = worker.create_worker(reader, parser_config, callback)
print("Worker created")

time.sleep(0.5)
print("Received message")

print("Deleting handle without calling stop_worker...")
del worker_handle

print("Handle deleted")
print("Exiting...")
sys.exit(0)
