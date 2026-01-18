"""Type stubs for monitoring module"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class ProcessStats:
    """Process statistics snapshot"""
    
    cpu_percent: float
    user_time_ms: int
    system_time_ms: int
    memory_rss_bytes: int
    memory_vms_bytes: int
    memory_peak_bytes: int
    thread_count: int
    io_read_bytes: int
    io_write_bytes: int
    io_read_count: int
    io_write_count: int
    timestamp: datetime
    
    @property
    def memory_rss_mb(self) -> float: ...
    
    @property
    def memory_vms_mb(self) -> float: ...
    
    @property
    def memory_peak_mb(self) -> float: ...
    
    @property
    def total_cpu_time_ms(self) -> int: ...
    
    def calculate_cpu_usage(self, previous: ProcessStats) -> float: ...

class ProcessMonitor:
    """Cross-platform process monitoring"""
    
    def __init__(self, pid: int) -> None: ...
    
    @property
    def pid(self) -> int: ...
    
    def is_running(self) -> bool: ...
    
    def get_exit_code(self) -> Optional[int]: ...
    
    def get_stats(self) -> ProcessStats: ...
