"""
pipe_stream - High-performance stream parser with Python C API

Submodules:
- pipe_stream.worker: Stream parsing worker
- pipe_stream.server: Server abstraction for managing child processes
- pipe_stream.client: Client abstraction for stdin/stdout/stderr
- pipe_stream.base: Base classes for extensible handles
- pipe_stream.manager: Advanced server handle manager with auto-attach
"""

__version__ = '0.1.0'
__all__ = ['worker', 'server', 'client', 'base', 'manager']
