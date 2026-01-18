"""
PipeServer の使用例

親プロセス側で複数の子プロセスを管理し、
各子プロセスの stdin/stdout/stderr にワーカーを割り当てて通信する。
"""

import asyncio
import sys
from pipe_stream.server import create_server, register_child, attach_worker, get_children
from pipe_stream.worker import create_worker, create_delimiter_parser


async def handle_message(msg_data: bytes, header: bytes, meta: dict):
    """メッセージ受信時のコールバック"""
    print(f"[Parent] Received from child {meta.get('child_id', '?')}: {msg_data.decode('utf-8', errors='replace')}")


async def main():
    # サーバーハンドルを作成
    server = create_server()
    print("[Parent] Server created")
    
    # 子プロセス1を起動
    child1_proc = await asyncio.create_subprocess_exec(
        sys.executable, "child_app1.py",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # 子プロセス1を登録
    child1_id = register_child(server, child1_proc)
    print(f"[Parent] Child1 registered with ID: {child1_id}")
    
    # 子プロセス1の stdout にワーカーを割り当て（デリミタは改行）
    parser1_config = create_delimiter_parser(delimiter=b'\n')
    worker1 = create_worker(
        reader=child1_proc.stdout,  # StreamReader
        parser_config=parser1_config,
        callback=lambda data, header, meta: handle_message(data, header, {**meta, 'child_id': child1_id})
    )
    attach_worker(server, child1_id, "stdout", worker1)
    print(f"[Parent] Worker attached to child1 stdout")
    
    # 子プロセス2を起動
    child2_proc = await asyncio.create_subprocess_exec(
        sys.executable, "child_app2.py",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # 子プロセス2を登録
    child2_id = register_child(server, child2_proc)
    print(f"[Parent] Child2 registered with ID: {child2_id}")
    
    # 子プロセス2の stdout にワーカーを割り当て
    parser2_config = create_delimiter_parser(delimiter=b'\n')
    worker2 = create_worker(
        reader=child2_proc.stdout,
        parser_config=parser2_config,
        callback=lambda data, header, meta: handle_message(data, header, {**meta, 'child_id': child2_id})
    )
    attach_worker(server, child2_id, "stdout", worker2)
    print(f"[Parent] Worker attached to child2 stdout")
    
    # 子プロセスにメッセージを送信
    child1_proc.stdin.write(b"Hello from parent to child1\n")
    await child1_proc.stdin.drain()
    
    child2_proc.stdin.write(b"Hello from parent to child2\n")
    await child2_proc.stdin.drain()
    
    # 少し待機
    await asyncio.sleep(2)
    
    # 登録されている子プロセスIDを確認
    children = get_children(server)
    print(f"[Parent] Registered children: {children}")
    
    # 終了処理
    child1_proc.stdin.close()
    child2_proc.stdin.close()
    await child1_proc.wait()
    await child2_proc.wait()
    
    print("[Parent] All children terminated")


if __name__ == "__main__":
    asyncio.run(main())
