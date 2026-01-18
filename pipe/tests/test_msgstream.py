"""
Python tests for msgstream_worker
"""
import pytest
import io
import time
from pipe import create_worker, stop_worker, stop_all_workers


class TestDelimiterParser:
    """DelimiterParser のテスト"""
    
    def test_basic_delimiter(self):
        """基本的なデリミタ区切り"""
        data = io.BytesIO(b"hello\nworld\n")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'delimiter',
            'delimiter': b'\n',
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)  # ワーカー処理待ち
        stop_worker(handle)
        
        assert len(messages) == 2
        assert messages[0] == b'hello'
        assert messages[1] == b'world'
    
    def test_include_delimiter(self):
        """デリミタを含める"""
        data = io.BytesIO(b"abc\ndef\n")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'delimiter',
            'delimiter': b'\n',
            'include_delimiter': True,
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 2
        assert messages[0] == b'abc\n'
        assert messages[1] == b'def\n'
    
    def test_multi_byte_delimiter(self):
        """複数バイトのデリミタ"""
        data = io.BytesIO(b"msg1\r\nmsg2\r\nmsg3\r\n")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'delimiter',
            'delimiter': b'\r\n',
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 3
        assert messages[0] == b'msg1'
        assert messages[1] == b'msg2'
        assert messages[2] == b'msg3'


class TestFixedLengthParser:
    """FixedLengthParser のテスト"""
    
    def test_basic_fixed_length(self):
        """固定長メッセージ"""
        data = io.BytesIO(b"aaaabbbbccccdddd")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'fixed_length',
            'message_size': 4,
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 4
        assert messages[0] == b'aaaa'
        assert messages[1] == b'bbbb'
        assert messages[2] == b'cccc'
        assert messages[3] == b'dddd'
    
    def test_allow_partial_at_eof(self):
        """EOF での部分メッセージ許可"""
        data = io.BytesIO(b"aaaabbbbcc")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'fixed_length',
            'message_size': 4,
            'allow_partial_at_eof': True,
        }
        
        handle = create_worker(data, parser_config, callback, drain_remaining=True)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 3
        assert messages[0] == b'aaaa'
        assert messages[1] == b'bbbb'
        assert messages[2] == b'cc'


class TestLengthPrefixedParser:
    """LengthPrefixedParser のテスト"""
    
    def test_basic_length_prefixed(self):
        """長さプレフィックス付きメッセージ"""
        # 各メッセージ: [長さ1バイト][ペイロード]
        data = io.BytesIO(b"\x05hello\x05world")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'length_prefixed',
            'length_field_size': 1,
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 2
        assert messages[0] == b'hello'
        assert messages[1] == b'world'
    
    def test_two_byte_big_endian(self):
        """2バイト長フィールド（ビッグエンディアン）"""
        data = io.BytesIO(b"\x00\x03abc\x00\x02xy")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'length_prefixed',
            'length_field_size': 2,
            'byteorder': 'big',
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 2
        assert messages[0] == b'abc'
        assert messages[1] == b'xy'
    
    def test_two_byte_little_endian(self):
        """2バイト長フィールド（リトルエンディアン）"""
        data = io.BytesIO(b"\x03\x00abc\x02\x00xy")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'length_prefixed',
            'length_field_size': 2,
            'byteorder': 'little',
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 2
        assert messages[0] == b'abc'
        assert messages[1] == b'xy'


class TestHeaderFormatParser:
    """HeaderFormatParser のテスト"""
    
    def test_basic_header_format(self):
        """基本的なヘッダフォーマット"""
        # ヘッダ: [type:1byte][length:2bytes]
        # メッセージ1: type=1, length=5, payload="hello"
        # メッセージ2: type=2, length=3, payload="bye"
        data = io.BytesIO(
            b"\x01\x00\x05hello" +
            b"\x02\x00\x03bye"
        )
        messages = []
        headers = []
        
        def callback(payload, header, meta):
            messages.append(payload)
            headers.append(header)
        
        parser_config = {
            'type': 'header_format',
            'struct_format': 'BH',  # unsigned char + unsigned short
            'length_field_index': 1,
            'field_names': ['type', 'length'],
            'byteorder': 'big',
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(messages) == 2
        assert messages[0] == b'hello'
        assert messages[1] == b'bye'
        
        assert headers[0]['type'] == 1
        assert headers[0]['length'] == 5
        assert headers[1]['type'] == 2
        assert headers[1]['length'] == 3
    
    def test_header_with_meta(self):
        """メタ情報の検証"""
        data = io.BytesIO(b"\x01\x00\x03abc")
        metas = []
        
        def callback(payload, header, meta):
            metas.append(meta)
        
        parser_config = {
            'type': 'header_format',
            'struct_format': 'BH',
            'length_field_index': 1,
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.1)
        stop_worker(handle)
        
        assert len(metas) == 1
        assert metas[0]['header_size'] == 3
        assert metas[0]['payload_size'] == 3
        assert metas[0]['raw_size'] == 6
        assert metas[0]['sequence_id'] == 0
        assert metas[0]['timestamp_ns'] > 0


class TestWorkerControl:
    """Worker 制御のテスト"""
    
    def test_stop_all_workers(self):
        """すべてのワーカーを停止"""
        data1 = io.BytesIO(b"msg1\nmsg2\n")
        data2 = io.BytesIO(b"msg3\nmsg4\n")
        
        def callback(payload, header, meta):
            pass
        
        parser_config = {
            'type': 'delimiter',
            'delimiter': b'\n',
        }
        
        handle1 = create_worker(data1, parser_config, callback)
        handle2 = create_worker(data2, parser_config, callback)
        
        time.sleep(0.1)
        stop_all_workers()
        
        # エラーなく終了すれば OK
        assert True
    
    def test_callback_exception(self):
        """コールバックが例外を投げる場合"""
        data = io.BytesIO(b"msg1\nmsg2\nmsg3\n")
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
            if len(messages) == 2:
                raise ValueError("Test exception")
        
        parser_config = {
            'type': 'delimiter',
            'delimiter': b'\n',
        }
        
        handle = create_worker(data, parser_config, callback)
        time.sleep(0.2)  # 例外が発生するのを待つ
        stop_worker(handle)
        
        # 例外が発生しても Worker は継続する
        assert len(messages) >= 2


class TestIntegration:
    """統合テスト"""
    
    def test_chunked_read(self):
        """reader が分割して返すケース"""
        class ChunkedReader:
            def __init__(self, data, chunk_size):
                self.data = data
                self.chunk_size = chunk_size
                self.pos = 0
            
            def read(self, n):
                # 常に chunk_size バイトずつ返す
                if self.pos >= len(self.data):
                    return b''
                end = min(self.pos + self.chunk_size, len(self.data))
                chunk = self.data[self.pos:end]
                self.pos = end
                return chunk
        
        reader = ChunkedReader(b"aaa\nbbb\nccc\nddd\n", 5)
        messages = []
        
        def callback(payload, header, meta):
            messages.append(payload)
        
        parser_config = {
            'type': 'delimiter',
            'delimiter': b'\n',
        }
        
        handle = create_worker(reader, parser_config, callback, read_chunk_size=100)
        time.sleep(0.2)
        stop_worker(handle)
        
        assert len(messages) == 4
        assert messages[0] == b'aaa'
        assert messages[1] == b'bbb'
        assert messages[2] == b'ccc'
        assert messages[3] == b'ddd'
