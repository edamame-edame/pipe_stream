# Quick Build Script
# ビルドを簡単に実行するためのスクリプト

param(
    [Parameter(Position=0)]
    [ValidateSet("build", "clean", "rebuild", "install", "uninstall", "test-server", "test-client", "full")]
    [string]$Action = "build"
)

$ErrorActionPreference = "Stop"

function Write-Status {
    param([string]$Message)
    Write-Host "`n==== $Message ====`n" -ForegroundColor Cyan
}

function Invoke-Build {
    Write-Status "Building pipe_stream"
    python setup.py build
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Build failed"
        exit 1
    }
}

function Invoke-Clean {
    Write-Status "Cleaning build artifacts"
    python setup.py clean --all
    if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
    if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }
    if (Test-Path "pipe_stream.egg-info") { Remove-Item -Recurse -Force "pipe_stream.egg-info" }
    Write-Host "Clean completed" -ForegroundColor Green
}

function Invoke-Install {
    Write-Status "Installing in development mode"
    pip install -e .
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Install failed"
        exit 1
    }
    Write-Host "Install completed" -ForegroundColor Green
}

function Invoke-Uninstall {
    Write-Status "Uninstalling pipe_stream"
    pip uninstall -y pipe_stream
    Write-Host "Uninstall completed" -ForegroundColor Green
}

function Invoke-TestServer {
    Write-Status "Running server example"
    python examples/server_example.py
}

function Invoke-TestClient {
    Write-Status "Running client example"
    python examples/client_example.py
}

# メインロジック
switch ($Action) {
    "build" {
        Invoke-Build
    }
    "clean" {
        Invoke-Clean
    }
    "rebuild" {
        Invoke-Clean
        Invoke-Build
    }
    "install" {
        Invoke-Install
    }
    "uninstall" {
        Invoke-Uninstall
    }
    "test-server" {
        Invoke-TestServer
    }
    "test-client" {
        Invoke-TestClient
    }
    "full" {
        Invoke-Clean
        Invoke-Build
        Invoke-Install
        Write-Host "`n==== All operations completed successfully ====`n" -ForegroundColor Green
    }
}
