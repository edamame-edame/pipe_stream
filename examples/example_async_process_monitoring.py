"""
AsyncProcess monitoring example

Demonstrates:
- Real-time process monitoring
- CPU usage tracking
- Memory consumption tracking
- Thread and I/O statistics
"""

import asyncio
import sys
import time

from pipe_stream.async_process import AsyncProcess


# CPU-intensive worker
CPU_WORKER = """
import sys
import json
import time

for line in sys.stdin:
    data = json.loads(line)
    command = data.get('command')
    
    if command == 'cpu_work':
        # CPU-intensive operation
        iterations = data.get('iterations', 100000)
        result = sum(i * i for i in range(iterations))
        print(json.dumps({'result': result}), flush=True)
    
    elif command == 'memory_work':
        # Allocate memory
        size = data.get('size', 1000000)
        data_list = [0] * size
        print(json.dumps({'allocated': len(data_list)}), flush=True)
    
    elif command == 'sleep':
        # Just sleep
        duration = data.get('duration', 1.0)
        time.sleep(duration)
        print(json.dumps({'slept': duration}), flush=True)
    
    else:
        print(json.dumps({'error': 'unknown command'}), flush=True)
"""


async def basic_monitoring():
    """Basic monitoring example"""
    print("=== Basic Monitoring ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', CPU_WORKER],
        enable_framing=False
    ) as proc:
        # Check if monitoring is available
        if proc.is_monitor_available():
            print("Process monitoring: ENABLED")
        else:
            print("Process monitoring: DISABLED")
            return
        
        # Get initial statistics
        stats = proc.get_stats()
        if stats:
            print(f"PID: {proc.pid}")
            print(f"Memory RSS: {stats.memory_rss_mb:.2f} MB")
            print(f"Memory VMS: {stats.memory_vms_mb:.2f} MB")
            print(f"Threads: {stats.thread_count}")
            print(f"CPU (initial): {stats.cpu_percent:.1f}%")
    
    print()


async def cpu_monitoring():
    """Monitor CPU usage during intensive work"""
    print("=== CPU Usage Monitoring ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', CPU_WORKER],
        enable_framing=False
    ) as proc:
        # Get baseline
        stats1 = proc.get_stats()
        print(f"Baseline CPU: {stats1.cpu_percent:.1f}%")
        
        # Do CPU work
        print("Starting CPU-intensive work...")
        await proc.send_json({'command': 'cpu_work', 'iterations': 500000})
        
        # Monitor during work
        for i in range(3):
            await asyncio.sleep(0.1)
            stats = proc.get_stats()
            print(f"  [{i}] CPU: {stats.cpu_percent:.1f}%, "
                  f"User: {stats.user_time_ms}ms, "
                  f"System: {stats.system_time_ms}ms")
        
        # Read result
        response = await proc.read_json(timeout=5.0)
        print(f"Work completed: result={response.get('result')}")
        
        # Final stats
        stats2 = proc.get_stats()
        print(f"Final CPU: {stats2.cpu_percent:.1f}%")
        print(f"Total CPU time increase: "
              f"{stats2.total_cpu_time_ms - stats1.total_cpu_time_ms}ms")
    
    print()


async def memory_monitoring():
    """Monitor memory usage"""
    print("=== Memory Usage Monitoring ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', CPU_WORKER],
        enable_framing=False
    ) as proc:
        # Get baseline memory
        stats1 = proc.get_stats()
        print(f"Baseline memory: {stats1.memory_rss_mb:.2f} MB")
        
        # Allocate memory
        print("Allocating 10MB...")
        await proc.send_json({'command': 'memory_work', 'size': 10000000})
        response = await proc.read_json(timeout=5.0)
        print(f"Allocated: {response['allocated']} elements")
        
        # Check memory after allocation
        await asyncio.sleep(0.2)
        stats2 = proc.get_stats()
        print(f"After allocation: {stats2.memory_rss_mb:.2f} MB")
        print(f"Memory increase: {stats2.memory_rss_mb - stats1.memory_rss_mb:.2f} MB")
        print(f"Peak memory: {stats2.memory_peak_mb:.2f} MB")
    
    print()


async def continuous_monitoring():
    """Continuously monitor process during operations"""
    print("=== Continuous Monitoring ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', CPU_WORKER],
        enable_framing=False
    ) as proc:
        print(f"Monitoring PID {proc.pid}...")
        print()
        
        # Create monitoring task
        async def monitor_loop():
            """Background monitoring loop"""
            while proc.is_running():
                stats = proc.get_stats()
                if stats:
                    print(f"[Monitor] CPU: {stats.cpu_percent:5.1f}% | "
                          f"Memory: {stats.memory_rss_mb:6.2f} MB | "
                          f"Threads: {stats.thread_count}")
                await asyncio.sleep(0.5)
        
        # Start monitoring in background
        monitor_task = asyncio.create_task(monitor_loop())
        
        # Do work while monitoring
        await proc.send_json({'command': 'cpu_work', 'iterations': 200000})
        await proc.read_json(timeout=5.0)
        
        await proc.send_json({'command': 'sleep', 'duration': 1.0})
        await proc.read_json(timeout=5.0)
        
        await proc.send_json({'command': 'cpu_work', 'iterations': 200000})
        await proc.read_json(timeout=5.0)
        
        # Cancel monitoring
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass
    
    print()


async def monitoring_disabled():
    """Example with monitoring disabled"""
    print("=== Monitoring Disabled ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', CPU_WORKER],
        enable_monitoring=False,  # Disable monitoring
        enable_framing=False
    ) as proc:
        print(f"Monitoring available: {proc.is_monitor_available()}")
        
        stats = proc.get_stats()
        print(f"Statistics: {stats}")  # Will be None
        
        # Process still works normally
        response = await proc.communicate(
            {'command': 'cpu_work', 'iterations': 100000},
            timeout=5.0
        )
        print(f"Work result: {response.get('result')}")
    
    print()


async def compare_statistics():
    """Compare statistics between snapshots"""
    print("=== Statistics Comparison ===")
    
    async with AsyncProcess(
        [sys.executable, '-c', CPU_WORKER],
        enable_framing=False
    ) as proc:
        # Collect snapshots
        snapshots = []
        
        for i in range(5):
            # Do some work
            await proc.send_json({'command': 'cpu_work', 'iterations': 100000})
            await proc.read_json(timeout=5.0)
            
            # Get stats
            stats = proc.get_stats()
            snapshots.append(stats)
            await asyncio.sleep(0.1)
        
        # Compare snapshots
        print("\nStatistics Timeline:")
        print(f"{'Time':<10} {'CPU%':<8} {'Memory MB':<12} {'CPU Time ms':<15}")
        print("-" * 50)
        
        for i, stats in enumerate(snapshots):
            print(f"[{i}]        "
                  f"{stats.cpu_percent:6.1f}%  "
                  f"{stats.memory_rss_mb:10.2f}  "
                  f"{stats.total_cpu_time_ms:12}")
        
        # Calculate deltas
        print("\nDeltas from first snapshot:")
        first = snapshots[0]
        for i, stats in enumerate(snapshots[1:], 1):
            cpu_delta = stats.total_cpu_time_ms - first.total_cpu_time_ms
            mem_delta = stats.memory_rss_mb - first.memory_rss_mb
            print(f"[{i}] CPU time: +{cpu_delta}ms, Memory: {mem_delta:+.2f} MB")
    
    print()


async def main():
    """Run all monitoring examples"""
    await basic_monitoring()
    await cpu_monitoring()
    await memory_monitoring()
    await continuous_monitoring()
    await monitoring_disabled()
    await compare_statistics()


if __name__ == '__main__':
    asyncio.run(main())
