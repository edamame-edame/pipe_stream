"""
Basic AsyncProcess usage example

Demonstrates:
- Starting a subprocess
- Sending/receiving JSON data
- Using async context manager
- Error handling
"""

import asyncio
import sys

from pipe_stream.async_process import AsyncProcess


# Simple echo worker script
WORKER_SCRIPT = """
import sys
import json

# Echo worker - reads JSON and echoes back with modifications
for line in sys.stdin:
    try:
        data = json.loads(line)
        
        # Process command
        if data.get('command') == 'echo':
            response = {
                'status': 'ok',
                'echo': data.get('message', ''),
                'length': len(data.get('message', ''))
            }
        elif data.get('command') == 'add':
            numbers = data.get('numbers', [])
            response = {
                'status': 'ok',
                'result': sum(numbers)
            }
        else:
            response = {
                'status': 'error',
                'error': 'unknown command'
            }
        
        print(json.dumps(response), flush=True)
    except Exception as e:
        error_response = {
            'status': 'error',
            'error': str(e)
        }
        print(json.dumps(error_response), flush=True)
"""


async def basic_communication():
    """Basic send/receive example"""
    print("=== Basic Communication ===")
    
    # Create and start process using context manager
    async with AsyncProcess(
        [sys.executable, '-c', WORKER_SCRIPT],
        enable_framing=False  # Use simple NDJSON for this example
    ) as proc:
        print(f"Process started: PID={proc.pid}")
        
        # Send echo command
        await proc.send_json({
            'command': 'echo',
            'message': 'Hello, World!'
        })
        
        # Read response
        response = await proc.read_json(timeout=2.0)
        print(f"Response: {response}")
        
        # Send calculation command
        await proc.send_json({
            'command': 'add',
            'numbers': [1, 2, 3, 4, 5]
        })
        
        response = await proc.read_json(timeout=2.0)
        print(f"Sum result: {response['result']}")
    
    print("Process closed\n")


async def communicate_shortcut():
    """Using communicate() shortcut"""
    print("=== Using communicate() shortcut ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', WORKER_SCRIPT],
        enable_framing=False
    ) as proc:
        # communicate() sends and receives in one call
        response = await proc.communicate(
            {'command': 'echo', 'message': 'Quick message'},
            timeout=2.0
        )
        print(f"Echo: {response['echo']}")
        
        response = await proc.communicate(
            {'command': 'add', 'numbers': [10, 20, 30]},
            timeout=2.0
        )
        print(f"Sum: {response['result']}")
    
    print()


async def error_handling():
    """Error handling example"""
    print("=== Error Handling ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', WORKER_SCRIPT],
        enable_framing=False
    ) as proc:
        try:
            # Send invalid command
            response = await proc.communicate(
                {'command': 'invalid'},
                timeout=2.0
            )
            print(f"Response: {response}")
            
        except asyncio.TimeoutError:
            print("Request timed out!")
        except RuntimeError as e:
            print(f"Runtime error: {e}")
    
    print()


async def multiple_requests():
    """Multiple request/response cycles"""
    print("=== Multiple Requests ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', WORKER_SCRIPT],
        enable_framing=False
    ) as proc:
        # Send multiple requests
        for i in range(5):
            response = await proc.communicate(
                {'command': 'echo', 'message': f'Message {i}'},
                timeout=2.0
            )
            print(f"[{i}] {response['echo']} (length: {response['length']})")
    
    print()


async def manual_lifecycle():
    """Manual process lifecycle management"""
    print("=== Manual Lifecycle ===")
    
    # Create process (not started yet)
    proc = AsyncProcess(
        [sys.executable, '-c', WORKER_SCRIPT],
        enable_framing=False
    )
    
    print(f"Process created, running: {proc.is_running()}")
    
    # Manually start
    await proc.start()
    print(f"Process started: PID={proc.pid}, running: {proc.is_running()}")
    
    # Use the process
    response = await proc.communicate({'command': 'echo', 'message': 'test'})
    print(f"Response: {response['echo']}")
    
    # Manually close
    await proc.close()
    print(f"Process closed, running: {proc.is_running()}")
    print(f"Exit code: {proc.returncode}")
    
    print()


async def main():
    """Run all examples"""
    await basic_communication()
    await communicate_shortcut()
    await error_handling()
    await multiple_requests()
    await manual_lifecycle()


if __name__ == '__main__':
    asyncio.run(main())
