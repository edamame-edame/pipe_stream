"""
Test if sys.stdin.buffer.read() works in subprocess
"""
import sys
import time

print("[Test] Starting stdin reader", file=sys.stderr)
print(f"[Test] stdin.buffer type: {type(sys.stdin.buffer)}", file=sys.stderr)

try:
    while True:
        chunk = sys.stdin.buffer.read(4096)
        if not chunk:
            print("[Test] EOF reached", file=sys.stderr)
            break
        print(f"[Test] Read {len(chunk)} bytes: {chunk}", file=sys.stderr)
except Exception as e:
    print(f"[Test] ERROR: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc(file=sys.stderr)
