"""
Example: Chunked reader simulation
Demonstrates how the parser handles data arriving in small chunks
"""
import time
from pipe_stream.worker import create_worker, stop_worker


class ChunkedDataSource:
    """
    シミュレーション用のデータソース
    データを小さなチャンクで返す
    """
    def __init__(self, data, chunk_size=8, delay=0.01):
        self.data = data
        self.chunk_size = chunk_size
        self.delay = delay
        self.position = 0
    
    def read(self, n):
        if self.position >= len(self.data):
            return b''
        
        # 遅延をシミュレート
        if self.delay > 0:
            time.sleep(self.delay)
        
        # chunk_size バイトずつ返す
        end = min(self.position + self.chunk_size, len(self.data))
        chunk = self.data[self.position:end]
        self.position = end
        
        print(f"[Reader] Read {len(chunk)} bytes (position: {self.position}/{len(self.data)})")
        
        return chunk


def main():
    # 改行区切りのデータ
    data = b"Message number 1\n"
    data += b"Message number 2\n"
    data += b"This is a much longer message that will be split across multiple chunks\n"
    data += b"Short\n"
    data += b"Another message\n"
    
    print(f"Total data size: {len(data)} bytes\n")
    
    # チャンクサイズ8バイトのデータソース
    reader = ChunkedDataSource(data, chunk_size=8, delay=0.05)
    
    message_count = [0]
    
    def on_message(payload, header, meta):
        message_count[0] += 1
        print(f"[Callback] Message {message_count[0]}: {payload.decode()}")
        print(f"           Sequence: {meta['sequence_id']}, Size: {meta['payload_size']} bytes\n")
    
    parser_config = {
        'type': 'delimiter',
        'delimiter': b'\n',
        'strip_delimiter': True
    }
    
    print("Starting worker with chunked reader...")
    print("=" * 60)
    handle = create_worker(reader, parser_config, on_message, read_chunk_size=100)
    
    # データがすべて読み込まれるまで待つ
    time.sleep(2.0)
    
    print("=" * 60)
    print("Stopping worker...")
    stop_worker(handle)
    
    print(f"\nTotal messages processed: {message_count[0]}")


if __name__ == '__main__':
    main()
