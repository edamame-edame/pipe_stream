"""Type stubs for pipe_stream package."""

from typing import Any

__version__: str
__all__: list[str]

# Submodules
from . import worker as worker
from . import server as server
from . import client as client
from . import base as base
from . import manager as manager
from . import async_process as async_process
from . import ndjson as ndjson
from . import framing as framing
from . import stream as stream
from . import monitoring as monitoring

# Convenience imports
from .async_process import AsyncProcess as AsyncProcess
from .ndjson import (
    NDJSONProtocol as NDJSONProtocol,
    NDJSONEncoder as NDJSONEncoder,
    NDJSONDecoder as NDJSONDecoder,
)
from .framing import (
    Frame as Frame,
    FrameSplitter as FrameSplitter,
    FrameAssembler as FrameAssembler,
    FramingProtocol as FramingProtocol,
)
from .stream import (
    UnifiedStream as UnifiedStream,
    StreamEvent as StreamEvent,
    StreamFilter as StreamFilter,
)
from .monitoring import (
    ProcessMonitor as ProcessMonitor,
    ProcessStats as ProcessStats,
)
