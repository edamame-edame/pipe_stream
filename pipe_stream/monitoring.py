"""
Process monitoring module for tracking subprocess statistics

This module provides cross-platform process monitoring capabilities including
CPU usage, memory consumption, thread count, and I/O statistics.

Classes:
    ProcessStats: Container for process statistics
    ProcessMonitor: Monitor a process and retrieve statistics
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

__all__ = ["ProcessStats", "ProcessMonitor"]


@dataclass
class ProcessStats:
    """
    Process statistics snapshot
    
    Attributes:
        cpu_percent: CPU usage percentage (0-100 per core)
        user_time_ms: User mode CPU time in milliseconds
        system_time_ms: System mode CPU time in milliseconds
        memory_rss_bytes: Resident Set Size in bytes
        memory_vms_bytes: Virtual Memory Size in bytes
        memory_peak_bytes: Peak memory usage in bytes
        thread_count: Number of threads
        io_read_bytes: Bytes read from I/O
        io_write_bytes: Bytes written to I/O
        io_read_count: Number of read operations
        io_write_count: Number of write operations
        timestamp: Time of snapshot
    """
    
    cpu_percent: float = 0.0
    user_time_ms: int = 0
    system_time_ms: int = 0
    memory_rss_bytes: int = 0
    memory_vms_bytes: int = 0
    memory_peak_bytes: int = 0
    thread_count: int = 0
    io_read_bytes: int = 0
    io_write_bytes: int = 0
    io_read_count: int = 0
    io_write_count: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def memory_rss_mb(self) -> float:
        """Get RSS memory in megabytes"""
        return self.memory_rss_bytes / (1024 * 1024)
    
    @property
    def memory_vms_mb(self) -> float:
        """Get VMS memory in megabytes"""
        return self.memory_vms_bytes / (1024 * 1024)
    
    @property
    def memory_peak_mb(self) -> float:
        """Get peak memory in megabytes"""
        return self.memory_peak_bytes / (1024 * 1024)
    
    @property
    def total_cpu_time_ms(self) -> int:
        """Get total CPU time (user + system) in milliseconds"""
        return self.user_time_ms + self.system_time_ms
    
    def calculate_cpu_usage(self, previous: "ProcessStats") -> float:
        """
        Calculate CPU usage between two snapshots
        
        Args:
            previous: Previous statistics snapshot
            
        Returns:
            CPU usage percentage (0-100 per core)
        """
        time_delta = (self.timestamp - previous.timestamp).total_seconds()
        if time_delta <= 0:
            return 0.0
        
        cpu_time_delta = (self.total_cpu_time_ms - previous.total_cpu_time_ms) / 1000.0
        return (cpu_time_delta / time_delta) * 100.0


class ProcessMonitor:
    """
    Cross-platform process monitoring
    
    Monitors a subprocess and provides statistics including CPU usage,
    memory consumption, thread count, and I/O statistics.
    
    Example:
        >>> monitor = ProcessMonitor(process.pid)
        >>> stats = monitor.get_stats()
        >>> print(f"CPU: {stats.cpu_percent:.1f}%")
        >>> print(f"Memory: {stats.memory_rss_mb:.1f} MB")
    """
    
    def __init__(self, pid: int):
        """
        Initialize process monitor
        
        Args:
            pid: Process ID to monitor
            
        Raises:
            ValueError: If process does not exist
        """
        self._pid = pid
        self._previous_stats: Optional[ProcessStats] = None
        self._validate_process()
    
    def _validate_process(self) -> None:
        """Validate that process exists"""
        if not self.is_running():
            raise ValueError(f"Process {self._pid} does not exist")
    
    @property
    def pid(self) -> int:
        """Get process ID being monitored"""
        return self._pid
    
    def is_running(self) -> bool:
        """
        Check if process is still running
        
        Returns:
            True if process exists and is running
        """
        try:
            import psutil
            process = psutil.Process(self._pid)
            return process.is_running()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return False
    
    def get_exit_code(self) -> Optional[int]:
        """
        Get process exit code
        
        Returns:
            Exit code if process has terminated, None otherwise
        """
        try:
            import psutil
            process = psutil.Process(self._pid)
            
            if process.is_running():
                return None
            
            # Process has terminated, try to get exit code
            # Note: This may not work on all platforms
            status = process.status()
            if status == psutil.STATUS_ZOMBIE:
                # Try to get exit code from wait()
                try:
                    return process.wait(timeout=0)
                except psutil.TimeoutExpired:
                    return None
            
            return None
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
    
    def get_stats(self) -> ProcessStats:
        """
        Get current process statistics
        
        Retrieves CPU, memory, thread, and I/O statistics.
        CPU percentage is calculated based on the previous call.
        
        Returns:
            ProcessStats with current statistics
            
        Raises:
            RuntimeError: If unable to retrieve statistics
        """
        try:
            import psutil
            process = psutil.Process(self._pid)
            
            # Get CPU times
            cpu_times = process.cpu_times()
            user_time_ms = int(cpu_times.user * 1000)
            system_time_ms = int(cpu_times.system * 1000)
            
            # Get memory info
            mem_info = process.memory_info()
            memory_rss = mem_info.rss
            memory_vms = mem_info.vms
            
            # Get peak memory (Windows specific)
            memory_peak = memory_rss
            if hasattr(mem_info, 'peak_wset'):
                memory_peak = mem_info.peak_wset
            
            # Get thread count
            thread_count = process.num_threads()
            
            # Get I/O statistics
            io_read_bytes = 0
            io_write_bytes = 0
            io_read_count = 0
            io_write_count = 0
            
            try:
                io_counters = process.io_counters()
                io_read_bytes = io_counters.read_bytes
                io_write_bytes = io_counters.write_bytes
                io_read_count = io_counters.read_count
                io_write_count = io_counters.write_count
            except (AttributeError, psutil.AccessDenied):
                # I/O counters not available on this platform
                pass
            
            # Create stats object
            stats = ProcessStats(
                cpu_percent=0.0,  # Will be calculated below
                user_time_ms=user_time_ms,
                system_time_ms=system_time_ms,
                memory_rss_bytes=memory_rss,
                memory_vms_bytes=memory_vms,
                memory_peak_bytes=memory_peak,
                thread_count=thread_count,
                io_read_bytes=io_read_bytes,
                io_write_bytes=io_write_bytes,
                io_read_count=io_read_count,
                io_write_count=io_write_count,
                timestamp=datetime.now()
            )
            
            # Calculate CPU percentage if we have previous stats
            if self._previous_stats is not None:
                stats.cpu_percent = stats.calculate_cpu_usage(self._previous_stats)
            
            # Save for next calculation
            self._previous_stats = stats
            
            return stats
            
        except psutil.NoSuchProcess:
            raise RuntimeError(f"Process {self._pid} no longer exists")
        except psutil.AccessDenied:
            raise RuntimeError(f"Access denied to process {self._pid}")
        except Exception as e:
            raise RuntimeError(f"Failed to get statistics: {e}")
