# Project Structure Summary

## 🎯 Key Changes

### 1. Separation of Headers and Sources
- **Old**: All implementation in header files (inline expansion)
- **New**: Declarations in .hpp, implementation in .cpp (link-time optimization)
- **Benefits**: Reduced compilation time, smaller binary size

### 2. Module Name Changes
- **Old**: `msgstream_worker` (single module)
- **New**: `pipe_stream` (package) + submodules
  - `pipe_stream.worker` - Stream parsing worker
  - `pipe_stream.server` - Server abstraction
  - `pipe_stream.client` - Client abstraction

### 3. Version Management
- Centralized version management in `version.hpp`
- All submodules provide `version()` function
- Synchronized with Python package version

### 4. C++ Struct Initialization Fix
- **Old**: `.member = value` (C99 style, discouraged in C++)
- **New**: Member initialization functions or constructors

### 5. Namespace Unification
- **Old**: `msgstream` namespace
- **New**: `pipe_stream` namespace

## 📂 New File Structure

```
pypipe/
├── pipe_stream/               # New Python package
│   ├── __init__.py           # Package root
│   ├── worker.py             # worker submodule Python wrapper
│   ├── server.py             # server submodule Python wrapper
│   └── client.py             # client submodule Python wrapper
│
├── pipe/                      # Backward compatibility (deprecated)
│   └── __init__.py           # With DeprecationWarning
│
├── pipe/src/                  # C++ source code
│   ├── version.hpp            # Version management (NEW)
│   │
│   ├── message_new.hpp        # Message structure (declaration)
│   ├── message.cpp            # Message structure (implementation)
│   │
│   ├── parser_new.hpp         # Parser base class (declaration)
│   ├── parser.cpp             # Parser base class (implementation)
│   │
│   ├── parser_delimiter_new.hpp      # DelimiterParser (declaration)
│   ├── parser_delimiter.cpp          # DelimiterParser (implementation)
│   │
│   ├── parser_delim_with_start_new.hpp
│   ├── parser_delim_with_start.cpp
│   │
│   ├── parser_fixed_length_new.hpp
│   ├── parser_fixed_length.cpp
│   │
│   ├── parser_length_prefixed_new.hpp
│   ├── parser_length_prefixed.cpp
│   │
│   ├── parser_header_format_new.hpp
│   ├── parser_header_format.cpp
│   │
│   ├── python_interface_new.hpp      # Python interface (declaration)
│   ├── python_interface.cpp          # Python interface (implementation)
│   │
│   ├── worker_new.hpp         # Worker class (declaration)
│   ├── worker.cpp             # Worker class (implementation)
│   │
│   ├── worker_module.cpp      # pipe_stream.worker module
│   ├── server_module.cpp      # pipe_stream.server module (abstract)
│   └── client_module.cpp      # pipe_stream.client module (abstract)
│
├── setup.py                   # Updated: builds 3 modules
├── README.md                  # Updated documentation
└── docs/                      # Documentation folder
    └── PROJECT_STRUCTURE.md   # This file
```

## 🔧 Build Instructions

### 1. Setup Development Environment

```bash
cd /path/to/pypipe
```

### 2. Build

```bash
python setup.py build
```

This builds the following modules:
- `pipe_stream.worker` (worker_module.cpp + shared sources)
- `pipe_stream.server` (server_module.cpp)
- `pipe_stream.client` (client_module.cpp)

### 3. Install

```bash
# Normal installation
python setup.py install

# Or development mode
pip install -e .
```

## 📝 Usage Examples

### New Method (Recommended)

```python
from pipe_stream.worker import create_worker, stop_worker, version
import io

print(f"Version: {version()}")

data = io.BytesIO(b"msg1\nmsg2\nmsg3\n")

def callback(data: bytes, meta: dict):
    print(f"Received: {data.decode()}")

parser = create_delimiter_parser(delimiter=b'\n')

handle = create_worker(data, parser, callback)
# ... processing ...
stop_worker(handle)
```

### Old Method (Deprecated, Still Compatible)

```python
# Displays DeprecationWarning
from pipe import create_worker, stop_worker
```

## 🏗️ C++ Compilation Structure

### Shared Source Files (used by worker module)

1. `message.cpp` - Message, Header, MessageMeta
2. `parser.cpp` - Parser base class
3. `parser_delimiter.cpp` - DelimiterParser
4. `parser_delim_with_start.cpp` - DelimWithStartParser
5. `parser_fixed_length.cpp` - FixedLengthParser
6. `parser_length_prefixed.cpp` - LengthPrefixedParser
7. `parser_header_format.cpp` - HeaderFormatParser
8. `python_interface.cpp` - ReaderAdapter, PyCallback, GIL management
9. `worker.cpp` - Worker class

### Module-Specific Sources

- `worker_module.cpp` - pipe_stream.worker
- `server_module.cpp` - pipe_stream.server
- `client_module.cpp` - pipe_stream.client

## 🔍 Key Technical Improvements

### 1. C++ Struct Initialization

**Old (Error):**
```cpp
static PyTypeObject PyWorkerHandleType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "...",  // Not supported in C++
    .tp_basicsize = sizeof(PyWorkerHandle),
    ...
};
```

**New (Correct):**
```cpp
static PyTypeObject PyWorkerHandleType = {
    PyVarObject_HEAD_INIT(NULL, 0)
};

static void init_worker_handle_type() {
    PyWorkerHandleType.tp_name = "pipe_stream.worker.WorkerHandle";
    PyWorkerHandleType.tp_basicsize = sizeof(PyWorkerHandle);
    ...
}
```

### 2. Namespace Consistency

All C++ code uses `pipe_stream` namespace:

```cpp
namespace pipe_stream {
    class Parser { ... };
    class Worker { ... };
    // etc.
}
```

### 3. Version Management

Centralized in `version.hpp`:

```cpp
#define PIPE_STREAM_VERSION "0.1.0"

namespace pipe_stream {
    struct Version {
        static constexpr const char* string = "0.1.0";
        static constexpr int major = 0;
        static constexpr int minor = 1;
        static constexpr int patch = 0;
    };
}
```

## 📋 Migration Guide

### Updating Python Code

**Old:**
```python
from pipe import create_worker, stop_worker
import msgstream_worker
```

**New:**
```python
from pipe_stream.worker import create_worker, stop_worker
# msgstream_worker is replaced with pipe_stream.worker
```

### Updating C++ Tests

**Old:**
```cpp
#include "parser.hpp"
using namespace msgstream;
```

**New:**
```cpp
#include "parser_new.hpp"
using namespace pipe_stream;
```

## ✅ Next Steps

1. **Build and Test**
   ```bash
   python setup.py build
   python setup.py install
   pytest pipe/tests/ -v
   ```

2. **Run Examples**
   ```bash
   python examples/example_delimiter.py
   ```

3. **Review Documentation**
   ```bash
   cat README.md
   ```

4. **Implement server/client**
   - Currently abstract implementations (stubs)
   - Future: add actual TCP/UDP implementations

## 🎨 Design Philosophy

1. **Separation of Implementation and Interface**: Headers define API, .cpp contains implementation
2. **Modularity**: Separate functionality into worker/server/client
3. **Version Management**: All modules provide version information
4. **Backward Compatibility**: Old API still works (with warnings)
5. **Future Extensibility**: server/client abstractions prepare for future implementations
