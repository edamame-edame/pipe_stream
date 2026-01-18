"""
Example: Delimiter Parser with file stream
"""
import sys
from pipe_stream.worker import create_worker, stop_worker
import time


def main():
    # サンプルデータファイルを作成
    with open('sample_data.txt', 'wb') as f:
        f.write(b"Line 1\n")
        f.write(b"Line 2\n")
        f.write(b"Line 3\n")
        f.write(b"This is a longer line with more content\n")
        f.write(b"Final line\n")
    
    # ファイルを開く
    file = open('sample_data.txt', 'rb')
    
    # メッセージカウンター
    message_count = [0]
    
    def on_message(payload, header, meta):
        message_count[0] += 1
        print(f"[Message {message_count[0]}]")
        print(f"  Payload: {payload.decode()}")
        print(f"  Size: {meta['payload_size']} bytes")
        print(f"  Sequence: {meta['sequence_id']}")
        print(f"  Timestamp: {meta['timestamp_ns']} ns")
        print()
    
    # Parser 設定
    parser_config = {
        'type': 'delimiter',
        'delimiter': b'\n',
        'strip_delimiter': True,
        'max_size': 1024,
        'oversize_action': 'truncate'
    }
    
    print("Starting worker...")
    handle = create_worker(file, parser_config, on_message)
    
    # Worker が処理を完了するまで待つ
    time.sleep(0.5)
    
    print("Stopping worker...")
    stop_worker(handle)
    
    file.close()
    print(f"Total messages processed: {message_count[0]}")


if __name__ == '__main__':
    main()
