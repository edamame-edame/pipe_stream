"""
pipe_stream - High-performance stream parser with Python C API

Submodules:
- pipe_stream.worker: Stream parsing worker
- pipe_stream.server: Server abstraction for managing child processes
- pipe_stream.client: Client abstraction for stdin/stdout/stderr
- pipe_stream.base: Base classes for extensible handles
- pipe_stream.manager: Advanced server handle manager with auto-attach
- pipe_stream.async_process: Unified async process management (v0.2.0+)
- pipe_stream.ndjson: NDJSON protocol for line-delimited JSON communication
- pipe_stream.framing: Frame splitting and assembly for large data
- pipe_stream.stream: Unified stdout/stderr streaming with timestamps
- pipe_stream.monitoring: Process resource monitoring (CPU, memory, threads, IO)
"""

__version__ = '0.2.0'
__all__ = [
    'worker',
    'server',
    'client',
    'base',
    'manager',
    'async_process',
    'ndjson',
    'framing',
    'stream',
    'monitoring',
]

# Convenience imports for new features
from pipe_stream.async_process import AsyncProcess
from pipe_stream.ndjson import NDJSONProtocol, NDJSONEncoder, NDJSONDecoder
from pipe_stream.framing import Frame, FrameSplitter, FrameAssembler, FramingProtocol
from pipe_stream.stream import UnifiedStream, StreamEvent, StreamFilter
from pipe_stream.monitoring import ProcessMonitor, ProcessStats

__all__.extend([
    'AsyncProcess',
    'NDJSONProtocol',
    'NDJSONEncoder',
    'NDJSONDecoder',
    'Frame',
    'FrameSplitter',
    'FrameAssembler',
    'FramingProtocol',
    'UnifiedStream',
    'StreamEvent',
    'StreamFilter',
    'ProcessMonitor',
    'ProcessStats',
])
