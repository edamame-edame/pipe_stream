"""
pipe - Legacy compatibility wrapper for pipe_stream

DEPRECATED: This module provides backward compatibility.
Please use pipe_stream.worker instead.
"""

import warnings

# 後方互換性のため pipe_stream.worker をインポート
try:
    from pipe_stream.worker import (
        create_worker,
        stop_worker,
        stop_all_workers,
        WorkerHandle,
        version
    )
    
    __version__ = version()
    __all__ = ['create_worker', 'stop_worker', 'stop_all_workers', 'WorkerHandle']
    
    # 非推奨警告
    warnings.warn(
        "The 'pipe' module is deprecated. Please use 'pipe_stream.worker' instead.",
        DeprecationWarning,
        stacklevel=2
    )

except ImportError:
    # ビルド前のフォールバック
    __version__ = '0.1.0'
    __all__ = []
    
    def create_worker(*args, **kwargs):
        raise ImportError(
            "pipe_stream modules not built. Run 'python setup.py build' first. "
            "Note: 'pipe' module is deprecated, use 'pipe_stream.worker' instead."
        )
    
    def stop_worker(*args, **kwargs):
        raise ImportError("pipe_stream modules not built")
    
    def stop_all_workers(*args, **kwargs):
        raise ImportError("pipe_stream modules not built")
