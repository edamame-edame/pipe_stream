#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test script to investigate exit code issue."""

import sys
import atexit

sys.path.insert(0, r'E:\create\pymodule\pypipe')

# Register a debug handler
def debug_exit():
    print("\n[DEBUG] atexit handler called", file=sys.stderr)
    import traceback
    traceback.print_stack(file=sys.stderr)

atexit.register(debug_exit)

try:
    from pipe_stream import worker, server
    
    print("Imported modules successfully")
    
    # Create and immediately destroy a server
    handle = server.create_server()
    print(f"Created server: {handle}")
    
    # Let it clean up naturally
    del handle
    
    print("Deleted server handle")
    print("Exiting normally...")
    
except Exception as e:
    import traceback
    print(f"\n[ERROR] Exception during test:", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    sys.exit(1)

# Explicit exit with 0
sys.exit(0)
