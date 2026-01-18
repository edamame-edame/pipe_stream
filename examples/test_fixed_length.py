"""
Test fixed length parser with optimized chunk size
"""
import sys
from pipe_stream.worker import create_worker, create_fixed_length_parser

class DummyReader:
    def __init__(self):
        # 10バイトメッセージ x 3
        self.data = b"0123456789ABCDEFGHIJabcdefghij"
        self.pos = 0
        self.read_count = 0
    
    def read(self, n):
        if self.pos >= len(self.data):
            print(f"[DummyReader] EOF reached after {self.read_count} reads", file=sys.stderr)
            return b""
        
        chunk = self.data[self.pos:self.pos+n]
        self.pos += n
        self.read_count += 1
        print(f"[DummyReader] read({n}) -> {len(chunk)} bytes: {chunk!r} (read #{self.read_count})", file=sys.stderr)
        return chunk

messages_received = []

def callback(data, header, meta):
    msg = data.decode('utf-8', errors='replace')
    print(f"[Callback] Received: {msg}", file=sys.stderr)
    messages_received.append(msg)

print("[Test] Creating worker with fixed length parser (message_length=10)", file=sys.stderr)
reader = DummyReader()
parser_config = create_fixed_length_parser(message_length=10)
print(f"[Test] Parser config: {parser_config}", file=sys.stderr)

worker = create_worker(
    reader=reader,
    parser_config=parser_config,
    callback=callback
)

print("[Test] Worker created, waiting for processing...", file=sys.stderr)
import time
time.sleep(3)

from pipe_stream.worker import stop_worker
stop_worker(worker)
time.sleep(1)

print(f"\n[Test] Messages received: {len(messages_received)}", file=sys.stderr)
for i, msg in enumerate(messages_received):
    print(f"  {i+1}: {msg}", file=sys.stderr)
print(f"[Test] Total read() calls: {reader.read_count}", file=sys.stderr)
print(f"[Test] Expected: 3 reads (10 bytes each) for 3 messages", file=sys.stderr)
