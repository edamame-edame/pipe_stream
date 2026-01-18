"""
Example: Header Format Parser
"""
import io
import struct
from pipe_stream.worker import create_worker, stop_worker
import time


def main():
    # ヘッダフォーマット: [type:1byte][flags:1byte][length:2bytes]
    # メッセージを作成
    data = io.BytesIO()
    
    messages = [
        (1, 0x00, b"First message"),
        (2, 0x01, b"Second message with flag"),
        (1, 0x02, b"Another type-1 message"),
        (3, 0xFF, b"Last message"),
    ]
    
    for msg_type, flags, payload in messages:
        header = struct.pack('>BBH', msg_type, flags, len(payload))
        data.write(header)
        data.write(payload)
    
    data.seek(0)
    
    received = []
    
    def on_message(payload, header, meta):
        received.append({
            'payload': payload,
            'header': header,
            'meta': meta
        })
        
        print(f"[Message {meta['sequence_id'] + 1}]")
        print(f"  Type: {header['type']}")
        print(f"  Flags: 0x{header['flags']:02X}")
        print(f"  Length: {header['length']}")
        print(f"  Payload: {payload.decode()}")
        print(f"  Total size: {meta['raw_size']} bytes (header: {meta['header_size']}, payload: {meta['payload_size']})")
        print()
    
    parser_config = {
        'type': 'header_format',
        'struct_format': 'BBH',  # unsigned char, unsigned char, unsigned short
        'length_field_index': 2,
        'field_names': ['type', 'flags', 'length'],
        'byteorder': 'big'
    }
    
    print("Starting worker with header format parser...")
    handle = create_worker(data, parser_config, on_message)
    
    time.sleep(0.2)
    
    print("Stopping worker...")
    stop_worker(handle)
    
    print(f"\nTotal messages: {len(received)}")
    
    # 統計情報
    type_counts = {}
    for msg in received:
        msg_type = msg['header']['type']
        type_counts[msg_type] = type_counts.get(msg_type, 0) + 1
    
    print("\nMessage type distribution:")
    for msg_type, count in sorted(type_counts.items()):
        print(f"  Type {msg_type}: {count} message(s)")


if __name__ == '__main__':
    main()
