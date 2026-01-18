"""
Direct test of worker creation and callback
"""
import sys
from pipe_stream.worker import create_worker, create_delimiter_parser
import threading
import time

# テスト用のダミーreader
class DummyReader:
    def __init__(self):
        self.data = b"Hello\nWorld\nTest\n"
        self.pos = 0
    
    def read(self, n):
        if self.pos >= len(self.data):
            print(f"[DummyReader] EOF reached", file=sys.stderr)
            return b""
        
        chunk = self.data[self.pos:self.pos+n]
        self.pos += n
        print(f"[DummyReader] read({n}) -> {len(chunk)} bytes: {chunk!r} (contains \\n: {b'\n' in chunk})", file=sys.stderr)
        time.sleep(0.1)  # 読み取り速度をシミュレート
        return chunk

messages_received = []

def callback(data, header, meta):
    msg = data.decode('utf-8', errors='replace')
    print(f"[Callback] Received: {msg}", file=sys.stderr)
    messages_received.append(msg)

print("[Test] Creating worker with DummyReader", file=sys.stderr)
reader = DummyReader()
parser_config = create_delimiter_parser(delimiter=b'\n')

worker = create_worker(
    reader=reader,
    parser_config=parser_config,
    callback=callback,
    read_chunk_size=100  # 全データを1回で読み取る
)

print("[Test] Worker created, waiting for processing...", file=sys.stderr)
time.sleep(5)

from pipe_stream.worker import stop_worker
stop_worker(worker)
time.sleep(1)

print(f"\n[Test] Messages received: {len(messages_received)}", file=sys.stderr)
for i, msg in enumerate(messages_received):
    print(f"  {i+1}: {msg}", file=sys.stderr)
