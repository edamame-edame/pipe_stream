"""
Test stdin reader
"""
import subprocess
import time
import sys

proc = subprocess.Popen(
    [sys.executable, "examples/test_stdin_read.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=False
)

try:
    messages = [b"Hello\n", b"World\n"]
    
    for msg in messages:
        print(f"Sending: {msg}")
        proc.stdin.write(msg)
        proc.stdin.flush()
        time.sleep(0.5)
    
    time.sleep(1)
    
finally:
    proc.terminate()
    try:
        stdout, stderr = proc.communicate(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
    
    print("\n--- STDERR ---")
    print(stderr.decode('utf-8', errors='replace'))
