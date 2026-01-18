"""
PipeClient の使用例（子プロセス側）

自身の stdin/stdout を使用して親プロセスと通信する。
"""

import sys
import time
from pipe_stream.client import create_client, attach_worker
from pipe_stream.worker import create_worker, create_delimiter_parser


def handle_message(msg_data: bytes, header: bytes, meta: dict):
    """メッセージ受信時のコールバック"""
    print(f"[Child] Callback invoked! msg_data={msg_data}, header={header}, meta={meta}", file=sys.stderr)
    msg = msg_data.decode('utf-8', errors='replace')
    print(f"[Child] Received: {msg}", file=sys.stderr)  # stderr はログ用
    
    # 親プロセスに返信（stdout を通信用に使用）
    response = f"Echo: {msg}\n"
    sys.stdout.write(response)
    sys.stdout.flush()


def main():
    # クライアントハンドルを作成
    client = create_client()
    print("[Child] Client created", file=sys.stderr)
    
    # stdin にワーカーを割り当て（デリミタは改行）
    parser_config = create_delimiter_parser(delimiter=b'\n')
    worker = create_worker(
        reader=sys.stdin.buffer,  # BytesIO
        parser_config=parser_config,
        callback=handle_message,
        read_chunk_size=1  # 1バイトずつ読み取る
    )
    attach_worker(client, "stdin", worker)
    print("[Child] Worker attached to stdin", file=sys.stderr)
    
    # 親プロセスからのメッセージを待機
    print("[Child] Waiting for messages...", file=sys.stderr)
    
    # ワーカーがバックグラウンドで動作するので、メインスレッドは待機
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("[Child] Interrupted", file=sys.stderr)


if __name__ == "__main__":
    main()
