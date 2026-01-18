"""
Advanced AsyncProcess usage examples

Demonstrates:
- Large data handling with framing
- Complex worker interactions
- Combined features usage
- Production patterns
"""

import asyncio
import sys
import json

from pipe_stream.async_process import AsyncProcess


# Advanced worker with multiple capabilities
ADVANCED_WORKER = """
import sys
import json
import time
import hashlib

class DataProcessor:
    def __init__(self):
        self.cache = {}
    
    def process_data(self, data, operation):
        if operation == 'hash':
            # Hash data
            return hashlib.sha256(data.encode()).hexdigest()
        elif operation == 'reverse':
            # Reverse data
            return data[::-1]
        elif operation == 'count':
            # Count characters
            return len(data)
        elif operation == 'cache':
            # Cache data
            key = data[:10]
            self.cache[key] = data
            return f"Cached with key: {key}"
        else:
            return None

processor = DataProcessor()

print("[INFO] Advanced worker ready", file=sys.stderr, flush=True)

for line in sys.stdin:
    try:
        request = json.loads(line)
        command = request.get('command')
        
        if command == 'process':
            # Process data
            data = request.get('data', '')
            operation = request.get('operation', 'hash')
            
            print(f"[INFO] Processing {len(data)} bytes with operation '{operation}'",
                  file=sys.stderr, flush=True)
            
            result = processor.process_data(data, operation)
            response = {
                'status': 'ok',
                'result': result,
                'input_size': len(data)
            }
        
        elif command == 'batch':
            # Batch processing
            items = request.get('items', [])
            operation = request.get('operation', 'hash')
            
            results = []
            for item in items:
                result = processor.process_data(item, operation)
                results.append(result)
            
            response = {
                'status': 'ok',
                'results': results,
                'count': len(results)
            }
        
        elif command == 'stats':
            # Return statistics
            response = {
                'status': 'ok',
                'cache_size': len(processor.cache),
                'cache_keys': list(processor.cache.keys())
            }
        
        elif command == 'stop':
            print("[INFO] Stopping worker", file=sys.stderr, flush=True)
            response = {'status': 'ok', 'message': 'stopping'}
            print(json.dumps(response), flush=True)
            break
        
        else:
            response = {'status': 'error', 'error': 'unknown command'}
        
        print(json.dumps(response), flush=True)
    
    except Exception as e:
        error_response = {'status': 'error', 'error': str(e)}
        print(json.dumps(error_response), flush=True)
        print(f"[ERROR] {str(e)}", file=sys.stderr, flush=True)

print("[INFO] Worker finished", file=sys.stderr, flush=True)
"""


async def large_data_handling():
    """Handle large data with automatic framing"""
    print("=== Large Data Handling ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', ADVANCED_WORKER],
        enable_framing=True  # Enable framing for large data
    ) as proc:
        # Create large data (>64KB to trigger framing)
        large_data = "x" * 100000  # 100KB
        
        print(f"Sending {len(large_data)} bytes...")
        
        # Send large data (automatically split into frames)
        await proc.send_json({
            'command': 'process',
            'data': large_data,
            'operation': 'count'
        })
        
        # Receive (automatically reassembled)
        response = await proc.read_json(timeout=5.0)
        
        print(f"Response: {response}")
        print(f"Input size verified: {response['input_size']} bytes")
        
        await proc.send_json({'command': 'stop'})
    
    print()


async def batch_processing():
    """Batch processing with monitoring"""
    print("=== Batch Processing ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', ADVANCED_WORKER],
        enable_framing=False
    ) as proc:
        # Prepare batch data
        items = [f"item_{i:04d}" for i in range(20)]
        
        print(f"Processing {len(items)} items...")
        
        # Get initial stats
        stats1 = proc.get_stats()
        
        # Process batch
        response = await proc.communicate({
            'command': 'batch',
            'items': items,
            'operation': 'hash'
        }, timeout=10.0)
        
        print(f"Processed: {response['count']} items")
        print(f"First result: {response['results'][0][:16]}...")
        
        # Get stats after processing
        stats2 = proc.get_stats()
        
        if stats1 and stats2:
            print(f"\nResource usage:")
            print(f"  CPU time: +{stats2.total_cpu_time_ms - stats1.total_cpu_time_ms}ms")
            print(f"  Memory: {stats2.memory_rss_mb:.2f} MB")
        
        await proc.send_json({'command': 'stop'})
    
    print()


async def streaming_with_monitoring():
    """Combine streaming and monitoring"""
    print("=== Streaming + Monitoring ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', ADVANCED_WORKER],
        enable_framing=False
    ) as proc:
        # Monitoring task
        stats_history = []
        
        async def monitor():
            while proc.is_running():
                stats = proc.get_stats()
                if stats:
                    stats_history.append({
                        'cpu': stats.cpu_percent,
                        'memory': stats.memory_rss_mb
                    })
                await asyncio.sleep(0.2)
        
        # Stream collection task
        stderr_messages = []
        
        async def collect_stderr():
            stderr_filter = proc.create_filter(channel="stderr")
            async for event in proc.stream():
                if stderr_filter.matches(event):
                    stderr_messages.append(event.data.strip())
        
        # Start background tasks
        monitor_task = asyncio.create_task(monitor())
        stream_task = asyncio.create_task(collect_stderr())
        
        # Do work
        for i in range(5):
            response = await proc.communicate({
                'command': 'process',
                'data': "test" * 1000,
                'operation': 'hash'
            }, timeout=5.0)
            await asyncio.sleep(0.1)
        
        await proc.send_json({'command': 'stop'})
        
        # Wait for background tasks
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass
        
        await stream_task
        
        # Show results
        print(f"Collected {len(stats_history)} stat snapshots")
        print(f"Collected {len(stderr_messages)} stderr messages")
        
        if stats_history:
            avg_cpu = sum(s['cpu'] for s in stats_history) / len(stats_history)
            max_memory = max(s['memory'] for s in stats_history)
            print(f"\nMonitoring summary:")
            print(f"  Average CPU: {avg_cpu:.1f}%")
            print(f"  Peak memory: {max_memory:.2f} MB")
        
        print(f"\nStderr log:")
        for msg in stderr_messages:
            print(f"  {msg}")
    
    print()


async def error_recovery():
    """Error handling and recovery"""
    print("=== Error Recovery ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', ADVANCED_WORKER],
        enable_framing=False
    ) as proc:
        # Send valid request
        response = await proc.communicate({
            'command': 'process',
            'data': 'test',
            'operation': 'hash'
        }, timeout=5.0)
        print(f"Valid request: {response['status']}")
        
        # Send invalid request
        response = await proc.communicate({
            'command': 'invalid_command'
        }, timeout=5.0)
        print(f"Invalid request: {response}")
        
        # Continue after error
        response = await proc.communicate({
            'command': 'process',
            'data': 'recovery',
            'operation': 'reverse'
        }, timeout=5.0)
        print(f"After recovery: {response['result']}")
        
        await proc.send_json({'command': 'stop'})
    
    print()


async def timeout_handling():
    """Handle timeouts gracefully"""
    print("=== Timeout Handling ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', ADVANCED_WORKER],
        enable_framing=False
    ) as proc:
        # Normal request (should succeed)
        try:
            response = await proc.communicate({
                'command': 'process',
                'data': 'quick',
                'operation': 'hash'
            }, timeout=2.0)
            print(f"Quick request: {response['status']}")
        except asyncio.TimeoutError:
            print("Quick request timed out (unexpected)")
        
        # Very short timeout (might timeout)
        try:
            response = await proc.communicate({
                'command': 'batch',
                'items': ['a'] * 100,
                'operation': 'hash'
            }, timeout=0.01)  # Very short timeout
            print(f"Batch with short timeout: {response['status']}")
        except asyncio.TimeoutError:
            print("Batch request timed out (expected)")
        
        # Continue after timeout
        response = await proc.communicate({
            'command': 'stats'
        }, timeout=5.0)
        print(f"Stats after timeout: {response}")
        
        await proc.send_json({'command': 'stop'})
    
    print()


async def production_pattern():
    """Production-ready pattern with full error handling"""
    print("=== Production Pattern ===")
    
    proc = None
    try:
        # Create process
        proc = AsyncProcess(
            [sys.executable, '-c', ADVANCED_WORKER],
            enable_framing=True,
            enable_monitoring=True
        )
        
        # Start with timeout
        await asyncio.wait_for(proc.start(), timeout=5.0)
        print(f"Worker started: PID={proc.pid}")
        
        # Health check
        response = await proc.communicate({'command': 'stats'}, timeout=2.0)
        if response['status'] != 'ok':
            raise RuntimeError("Worker health check failed")
        print("Health check: OK")
        
        # Do work with error handling
        results = []
        errors = []
        
        for i in range(10):
            try:
                response = await proc.communicate({
                    'command': 'process',
                    'data': f'data_{i}',
                    'operation': 'hash'
                }, timeout=2.0)
                
                if response['status'] == 'ok':
                    results.append(response['result'])
                else:
                    errors.append(response.get('error'))
            
            except asyncio.TimeoutError:
                errors.append(f"Timeout on item {i}")
            except Exception as e:
                errors.append(f"Error on item {i}: {e}")
        
        print(f"\nProcessed: {len(results)} items")
        print(f"Errors: {len(errors)}")
        
        # Final stats
        stats = proc.get_stats()
        if stats:
            print(f"\nFinal statistics:")
            print(f"  CPU: {stats.cpu_percent:.1f}%")
            print(f"  Memory: {stats.memory_rss_mb:.2f} MB")
            print(f"  Threads: {stats.thread_count}")
        
        # Graceful shutdown
        await proc.send_json({'command': 'stop'})
        await proc.wait(timeout=5.0)
        print(f"Worker exited: code={proc.returncode}")
    
    except asyncio.TimeoutError:
        print("Operation timed out")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if proc:
            await proc.close()
    
    print()


async def main():
    """Run all advanced examples"""
    await large_data_handling()
    await batch_processing()
    await streaming_with_monitoring()
    await error_recovery()
    await timeout_handling()
    await production_pattern()


if __name__ == '__main__':
    asyncio.run(main())
