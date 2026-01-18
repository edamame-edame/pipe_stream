# Build Script Usage

## Dependencies

### Runtime Dependencies

The following Python packages are required and will be automatically installed:

- **psutil** (>=5.9.0) - Process monitoring and system information
  - Used by: `pipe_stream.monitoring` module for CPU/memory/thread/IO statistics

### Install Dependencies

Dependencies are automatically installed when you install the package:

```bash
pip install -e .
```

Or manually install:

```bash
pip install -r requirements.txt
```

---

## Cross-Platform Support

Build scripts are available for both Windows (PowerShell) and Linux/macOS (Bash).

---

## Windows: PowerShell Script Build

Run the following commands in the project root:

```powershell
# Build
.\build.ps1 build

# Clean
.\build.ps1 clean

# Rebuild (clean + build)
.\build.ps1 rebuild

# Install in development mode
.\build.ps1 install

# Uninstall
.\build.ps1 uninstall

# Full build (clean + build + install)
.\build.ps1 full
```

---

## Linux/macOS: Bash Script Build

Run the following commands in the project root:

```bash
# Grant execute permission (first time only)
chmod +x build.sh

# Build
./build.sh build

# Clean
./build.sh clean

# Rebuild (clean + build)
./build.sh rebuild

# Install in development mode
./build.sh install

# Uninstall
./build.sh uninstall

# Run server example
./build.sh test-server

# Run client example
./build.sh test-client

# Full build (clean + build + install)
./build.sh full

# Show help
./build.sh help
```

---

## Linux/macOS: Makefile Build

```bash
# Configure (first time only)
./configure

# Build
make

# Install
make install

# Development mode install
make develop

# Clean
make clean

# Run tests
make test

# Run examples
make examples
```

---

## Initial Setup

### Windows

```powershell
# 1. Full build + install
.\build.ps1 full

# 2. Verify installation
pip list | Select-String "pipe_stream"
python -c "from pipe_stream.worker import version; print(version())"
```

### Linux/macOS

```bash
# 1. Grant execute permission to script
chmod +x build.sh

# 2. Full build + install
./build.sh full

# 3. Verify installation
pip list | grep pipe_stream
python -c "from pipe_stream.worker import version; print(version())"
```

Or using Makefile:

```bash
# 1. Configure
./configure

# 2. Build and install
make
make install

# 3. Verify installation
python -c "from pipe_stream.worker import version; print(version())"
```

---

## VSCode Task Build

**Note**: VSCode tasks work on Windows/Linux/macOS.

### Default Build
- **Ctrl+Shift+B** - Quick build

### Task Menu
1. Open command palette with **Ctrl+Shift+P**
2. Type "Tasks: Run Task"
3. Select the task to run:
   - Build: pipe_stream (Release)
   - Build: Clean
   - Build: Clean + Build
   - Install: Development Mode
   - Install: Uninstall
   - Test: Run Server Example
   - Test: Run Client Example
   - Development: Full Rebuild + Install

---

## Troubleshooting

### Windows: "Script Execution Disabled" Error

Change PowerShell execution policy:

```powershell
# Run as administrator
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Build Errors (All Platforms)

**Windows:**
```powershell
.\build.ps1 clean
.\build.ps1 build
# Or
.\build.ps1 rebuild
```

**Linux/macOS:**
```bash
./build.sh clean
./build.sh build
# Or
./build.sh rebuild
```

**Makefile:**
```bash
make clean
make
```

### Import Errors (All Platforms)

**Windows:**
```powershell
.\build.ps1 uninstall
.\build.ps1 install
```

**Linux/macOS:**
```bash
./build.sh uninstall
./build.sh install
```

**Makefile:**
```bash
make clean
make develop
```

---

## Direct Command Line Execution

If not using build scripts (all platforms):

```bash
# Build
python setup.py build

# Clean
python setup.py clean --all

# Development install
pip install -e .

# Run examples
python examples/server_example.py
python examples/client_example.py
```

---

## Development Workflow

### When C++ Code is Modified

**Windows:**
```powershell
.\build.ps1 rebuild
```

**Linux/macOS:**
```bash
./build.sh rebuild
```

**Makefile:**
```bash
make clean
make
```

**VSCode (All Platforms):**
```
Ctrl+Shift+B
```

### When Python Code is Modified (All Platforms)

No rebuild needed if installed in development mode:
```bash
python examples/server_example.py
```

### After Major Changes

**Windows:**
```powershell
.\build.ps1 full
```

**Linux/macOS:**
```bash
./build.sh full
```

**Makefile:**
```bash
make distclean
./configure
make
make install
```

---

## Platform-Specific Notes

### Windows
- Visual Studio or Build Tools for Visual Studio required
- C++17 compatible compiler required

### Linux
- GCC 7+ or Clang 5+ required
- Python development headers required: `sudo apt install python3-dev` (Debian/Ubuntu)

### macOS
- Xcode Command Line Tools required: `xcode-select --install`
- Homebrew-installed Python recommended

---

## Multi-Version Python Support

This project supports Python 3.8 through 3.14.

### Building for Specific Python Version

**Windows:**
```powershell
# Activate specific version
.\venv-3.11\Scripts\Activate.ps1

# Build
.\build.ps1 build
```

**Linux/macOS:**
```bash
# Activate specific version
source venv-3.11/bin/activate

# Build
./build.sh build
```

### Building for All Versions

**Windows:**
```powershell
# Build for all versions 3.8-3.14
foreach ($ver in 3.8, 3.9, 3.10, 3.11, 3.12, 3.13, 3.14) {
    .\venv-$ver\Scripts\python.exe setup.py build_ext --inplace
}
```

**Makefile (Linux/macOS):**
```bash
make build-all
```

---

## Additional Resources

- [USAGE.md](../USAGE.md) - Comprehensive usage guide
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide
- [README.md](../README.md) - Project overview
- [.vscode/README.md](../.vscode/README.md) - VSCode task documentation
