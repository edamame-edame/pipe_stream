"""
Simple test for worker with BytesIO
"""
import io
from pipe_stream.worker import create_worker, create_delimiter_parser
import time

messages_received = []

def handle_message(msg_data: bytes, header: bytes, meta: dict):
    """メッセージ受信時のコールバック"""
    try:
        messages_received.append(msg_data.decode('utf-8', errors='replace'))
        print(f"Received: {msg_data.decode('utf-8', errors='replace')}")
    except Exception as e:
        print(f"ERROR in callback: {e}")
        import traceback
        traceback.print_exc()

# テストデータ
test_data = b"Hello\nWorld\nTest message\n"
reader = io.BytesIO(test_data)

# パーサー設定
parser_config = create_delimiter_parser(delimiter=b'\n')

# ワーカー作成
print("Creating worker...")
worker = create_worker(
    reader=reader,
    parser_config=parser_config,
    callback=handle_message
)

# ワーカーがデータを処理するまで待機
print("Waiting for worker to process data...")
time.sleep(5)

from pipe_stream.worker import stop_worker
stop_worker(worker)
time.sleep(1)

print(f"\nTotal messages received: {len(messages_received)}")
for i, msg in enumerate(messages_received):
    print(f"  {i+1}: {msg}")
