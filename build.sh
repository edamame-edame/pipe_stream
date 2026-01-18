#!/bin/bash
# Quick Build Script for Linux/macOS
# ビルドを簡単に実行するためのスクリプト

set -e

# 色付き出力
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_status() {
    echo -e "\n${CYAN}==== $1 ====${NC}\n"
}

print_success() {
    echo -e "${GREEN}$1${NC}"
}

print_error() {
    echo -e "${RED}$1${NC}"
}

do_build() {
    print_status "Building pipe_stream"
    python setup.py build
    print_success "Build completed"
}

do_clean() {
    print_status "Cleaning build artifacts"
    python setup.py clean --all
    rm -rf build dist pipe_stream.egg-info
    print_success "Clean completed"
}

do_install() {
    print_status "Installing in development mode"
    pip install -e .
    print_success "Install completed"
}

do_uninstall() {
    print_status "Uninstalling pipe_stream"
    pip uninstall -y pipe_stream || true
    print_success "Uninstall completed"
}

do_test_server() {
    print_status "Running server example"
    python examples/server_example.py
}

do_test_client() {
    print_status "Running client example"
    python examples/client_example.py
}

do_full() {
    do_clean
    do_build
    do_install
    echo -e "\n${GREEN}==== All operations completed successfully ====${NC}\n"
}

show_help() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  build         Build the extension modules"
    echo "  clean         Clean build artifacts"
    echo "  rebuild       Clean and build"
    echo "  install       Install in development mode"
    echo "  uninstall     Uninstall pipe_stream"
    echo "  test-server   Run server example"
    echo "  test-client   Run client example"
    echo "  full          Clean + Build + Install"
    echo "  help          Show this help message"
    echo ""
    echo "Example:"
    echo "  $0 build"
    echo "  $0 full"
}

# メインロジック
case "${1:-build}" in
    build)
        do_build
        ;;
    clean)
        do_clean
        ;;
    rebuild)
        do_clean
        do_build
        ;;
    install)
        do_install
        ;;
    uninstall)
        do_uninstall
        ;;
    test-server)
        do_test_server
        ;;
    test-client)
        do_test_client
        ;;
    full)
        do_full
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
