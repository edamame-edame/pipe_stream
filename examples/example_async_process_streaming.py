"""
AsyncProcess streaming example

Demonstrates:
- Unified stdout/stderr streaming
- Stream filtering
- Real-time output processing
- Pattern matching
"""

import asyncio
import sys
import re

from pipe_stream.async_process import AsyncProcess


# Worker that outputs to both stdout and stderr
OUTPUT_WORKER = """
import sys
import time
import json

# Mixed output worker
print("[INFO] Worker started", flush=True)
print("[ERROR] This is an error message", file=sys.stderr, flush=True)

for line in sys.stdin:
    data = json.loads(line)
    command = data.get('command')
    
    if command == 'log':
        level = data.get('level', 'info')
        message = data.get('message', '')
        
        if level == 'error':
            print(f"[ERROR] {message}", file=sys.stderr, flush=True)
        elif level == 'warning':
            print(f"[WARNING] {message}", file=sys.stderr, flush=True)
        else:
            print(f"[INFO] {message}", flush=True)
        
        print(json.dumps({'logged': True}), flush=True)
    
    elif command == 'progress':
        total = data.get('total', 10)
        for i in range(total):
            print(f"[PROGRESS] {i+1}/{total}", flush=True)
            time.sleep(0.05)
        print(json.dumps({'completed': total}), flush=True)
    
    elif command == 'stop':
        print("[INFO] Stopping worker", flush=True)
        break
    
    else:
        print(json.dumps({'error': 'unknown command'}), flush=True)

print("[INFO] Worker finished", flush=True)
"""


async def basic_streaming():
    """Basic stream output example"""
    print("=== Basic Streaming ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False
    ) as proc:
        # Send log commands
        await proc.send_json({'command': 'log', 'level': 'info', 'message': 'Test message'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'log', 'level': 'error', 'message': 'Error occurred'})
        await proc.read_json(timeout=2.0)
        
        # Send stop
        await proc.send_json({'command': 'stop'})
        
        # Stream all output
        print("\nStreaming output:")
        async for event in proc.stream():
            channel_label = "STDOUT" if event.channel == "stdout" else "STDERR"
            print(f"[{channel_label}] {event.data.strip()}")
    
    print()


async def filter_by_channel():
    """Filter stream by channel (stdout/stderr)"""
    print("=== Filter by Channel ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False
    ) as proc:
        # Send mixed log messages
        await proc.send_json({'command': 'log', 'level': 'info', 'message': 'Normal message'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'log', 'level': 'error', 'message': 'Error 1'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'log', 'level': 'warning', 'message': 'Warning 1'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'stop'})
        
        # Filter stderr only (errors and warnings)
        stderr_filter = proc.create_filter(channel="stderr")
        
        print("Errors and warnings only:")
        async for event in proc.stream():
            if stderr_filter.matches(event):
                print(f"  {event.data.strip()}")
    
    print()


async def filter_by_pattern():
    """Filter stream by text pattern"""
    print("=== Filter by Pattern ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False
    ) as proc:
        # Generate progress output
        await proc.send_json({'command': 'progress', 'total': 5})
        await proc.read_json(timeout=5.0)
        
        await proc.send_json({'command': 'stop'})
        
        # Filter progress messages only
        progress_filter = proc.create_filter(pattern="PROGRESS")
        
        print("Progress messages only:")
        async for event in proc.stream():
            if progress_filter.matches(event):
                print(f"  {event.data.strip()}")
    
    print()


async def custom_filter():
    """Custom filter using predicate function"""
    print("=== Custom Filter ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False
    ) as proc:
        # Send various messages
        await proc.send_json({'command': 'log', 'level': 'info', 'message': 'Info 1'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'log', 'level': 'error', 'message': 'Critical error'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'log', 'level': 'warning', 'message': 'Minor warning'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'stop'})
        
        # Custom filter: Only ERROR messages containing "Critical"
        def is_critical_error(event):
            return (event.channel == "stderr" and 
                    "ERROR" in event.data and 
                    "Critical" in event.data)
        
        critical_filter = proc.create_filter(predicate=is_critical_error)
        
        print("Critical errors only:")
        async for event in proc.stream():
            if critical_filter.matches(event):
                print(f"  !!! {event.data.strip()}")
    
    print()


async def real_time_processing():
    """Process stream output in real-time"""
    print("=== Real-time Processing ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False
    ) as proc:
        # Start progress task
        progress_task = asyncio.create_task(
            proc.send_json({'command': 'progress', 'total': 10})
        )
        
        # Process stream in real-time
        error_count = 0
        warning_count = 0
        info_count = 0
        
        print("Processing stream...")
        async for event in proc.stream():
            data = event.data.strip()
            
            if not data:
                continue
            
            # Count message types
            if "[ERROR]" in data:
                error_count += 1
                print(f"  ❌ {data}")
            elif "[WARNING]" in data:
                warning_count += 1
                print(f"  ⚠️  {data}")
            elif "[INFO]" in data:
                info_count += 1
                print(f"  ℹ️  {data}")
            elif "[PROGRESS]" in data:
                # Show progress inline
                print(f"  ⏳ {data}", end='\r')
            elif data.startswith('{'):
                # JSON response
                break
        
        print()  # New line after progress
        await progress_task
        await proc.read_json(timeout=2.0)
        
        print(f"\nSummary:")
        print(f"  Errors: {error_count}")
        print(f"  Warnings: {warning_count}")
        print(f"  Info: {info_count}")
        
        # Send stop
        await proc.send_json({'command': 'stop'})
        
        # Drain remaining output
        async for event in proc.stream():
            pass
    
    print()


async def parallel_communication_and_streaming():
    """Use communication and streaming in parallel"""
    print("=== Parallel Communication & Streaming ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False
    ) as proc:
        # Task to collect all stream output
        all_output = []
        
        async def collect_output():
            async for event in proc.stream():
                all_output.append(event)
        
        # Start stream collector
        collector_task = asyncio.create_task(collect_output())
        
        # Do communication while streaming
        print("Sending commands...")
        
        await proc.send_json({'command': 'log', 'level': 'info', 'message': 'Starting'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'progress', 'total': 3})
        await proc.read_json(timeout=5.0)
        
        await proc.send_json({'command': 'log', 'level': 'info', 'message': 'Done'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'stop'})
        
        # Wait for collector to finish
        await collector_task
        
        # Analyze collected output
        print(f"\nCollected {len(all_output)} events")
        
        stdout_events = [e for e in all_output if e.channel == "stdout"]
        stderr_events = [e for e in all_output if e.channel == "stderr"]
        
        print(f"  stdout: {len(stdout_events)} events")
        print(f"  stderr: {len(stderr_events)} events")
    
    print()


async def no_decode_streaming():
    """Stream without decoding (raw bytes)"""
    print("=== No Decode Streaming ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', OUTPUT_WORKER],
        enable_framing=False,
        decode_output=False  # Get raw bytes
    ) as proc:
        # Send command
        await proc.send_json({'command': 'log', 'level': 'info', 'message': 'Test'})
        await proc.read_json(timeout=2.0)
        
        await proc.send_json({'command': 'stop'})
        
        # Stream raw bytes
        print("Raw byte output:")
        async for event in proc.stream():
            if event.data:
                print(f"  [{event.channel}] bytes: {event.data}")
                print(f"             decoded: {event.data.decode('utf-8').strip()}")
    
    print()


async def main():
    """Run all streaming examples"""
    await basic_streaming()
    await filter_by_channel()
    await filter_by_pattern()
    await custom_filter()
    await real_time_processing()
    await parallel_communication_and_streaming()
    await no_decode_streaming()


if __name__ == '__main__':
    asyncio.run(main())
