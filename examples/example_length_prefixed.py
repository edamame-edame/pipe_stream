"""
Example: Length Prefixed Parser
"""
import io
from pipe_stream.worker import create_worker, stop_worker
import time


def main():
    # サンプルデータ: [長さ1バイト][ペイロード]
    data = io.BytesIO()
    
    messages = [
        b"Hello",
        b"World",
        b"This is a longer message",
        b"Short",
        b"End"
    ]
    
    # 各メッセージを長さプレフィックス付きで書き込む
    for msg in messages:
        data.write(bytes([len(msg)]))  # 長さ（1バイト）
        data.write(msg)                # ペイロード
    
    data.seek(0)  # 先頭に戻る
    
    received = []
    
    def on_message(payload, header, meta):
        received.append(payload)
        print(f"Received: {payload.decode()}")
        print(f"  Raw size: {meta['raw_size']} (header: {meta['header_size']} + payload: {meta['payload_size']})")
        print(f"  Sequence: {meta['sequence_id']}")
        print()
    
    parser_config = {
        'type': 'length_prefixed',
        'length_field_size': 1,
        'byteorder': 'big'
    }
    
    print("Starting worker...")
    handle = create_worker(data, parser_config, on_message)
    
    time.sleep(0.2)
    
    print("Stopping worker...")
    stop_worker(handle)
    
    print(f"\nTotal messages: {len(received)}")
    for i, msg in enumerate(received):
        print(f"  {i+1}: {msg.decode()}")


if __name__ == '__main__':
    main()
