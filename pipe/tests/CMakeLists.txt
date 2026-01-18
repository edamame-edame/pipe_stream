# CMake configuration for C++ unit tests
cmake_minimum_required(VERSION 3.14)
project(msgstream_tests)

# C++ 標準
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# GoogleTest
include(FetchContent)
FetchContent_Declare(
  googletest
  GIT_REPOSITORY https://github.com/google/googletest.git
  GIT_TAG release-1.12.1
)
FetchContent_MakeAvailable(googletest)

# インクルードディレクトリ
include_directories(../src)

# テストの実行ファイル
add_executable(
  msgstream_tests
  test_main.cpp
  test_parser_delimiter.cpp
  test_parser_fixed_length.cpp
  test_parser_length_prefixed.cpp
  test_parser_header_format.cpp
)

# GoogleTest リンク
target_link_libraries(
  msgstream_tests
  GTest::gtest_main
)

# テスト検出
include(GoogleTest)
gtest_discover_tests(msgstream_tests)
