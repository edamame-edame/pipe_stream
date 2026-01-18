"""
Test client_example.py by piping data through stdin
"""
import subprocess
import time
import sys
import os

# venvのPythonパスを取得
python_exe = sys.executable

# client_example.pyを子プロセスとして起動
proc = subprocess.Popen(
    [python_exe, "examples/client_example.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=False  # バイナリモード
)

try:
    # メッセージを送信（改行デリミタ）
    messages = [
        b"Hello from test\n",
        b"Second message\n",
        b"Third message\n"
    ]
    
    for msg in messages:
        print(f"Sending: {msg.decode('utf-8').strip()}")
        proc.stdin.write(msg)
        proc.stdin.flush()
        time.sleep(0.5)
    
    # stdinをクローズしてEOFを送信
    proc.stdin.close()
    
    # 処理完了を待機
    time.sleep(3)
    
finally:
    # 子プロセスを終了
    if proc.poll() is None:
        proc.terminate()
    try:
        stdout, stderr = proc.communicate(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
    
    print("\n--- STDOUT ---")
    if stdout:
        print(stdout.decode('utf-8', errors='replace'))
    else:
        print("(empty)")
    print("\n--- STDERR ---")
    if stderr:
        print(stderr.decode('utf-8', errors='replace'))
    else:
        print("(empty)")
