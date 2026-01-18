from setuptools import setup, Extension, find_packages
import sys
import os
import sysconfig

# Python インクルードパスを取得（クロスプラットフォーム対応）
if sys.platform == 'win32':
    python_include = os.path.join(os.path.dirname(sys.executable), 'include')
else:
    python_include = sysconfig.get_path('include')

# 共通ソースファイル（core/message + core/worker）
common_sources = [
    # core/message
    'pipe/source/core/message/message.cpp',
    'pipe/source/core/message/parser.cpp',
    'pipe/source/core/message/parser_delimiter.cpp',
    'pipe/source/core/message/parser_delim_with_start.cpp',
    'pipe/source/core/message/parser_fixed_length.cpp',
    'pipe/source/core/message/parser_length_prefixed.cpp',
    'pipe/source/core/message/parser_header_format.cpp',
    # core/worker
    'pipe/source/core/worker/python_interface.cpp',
    'pipe/source/core/worker/worker.cpp',
]

# コンパイルオプション（プラットフォーム別）
if sys.platform == 'win32':
    extra_compile_args = ['/std:c++17', '/EHsc']
    extra_link_args = []
else:
    extra_compile_args = ['-std=c++17', '-pthread']
    extra_link_args = ['-pthread']

# C++ 拡張モジュール定義
worker_module = Extension(
    'pipe_stream._worker',
    sources=common_sources + ['pipe/source/core/worker/worker_module.cpp'],
    include_dirs=['pipe/include', python_include],
    language='c++',
    extra_compile_args=extra_compile_args,
    extra_link_args=extra_link_args,
)

server_module = Extension(
    'pipe_stream._server',
    sources=['pipe/source/server/server_module.cpp'],
    include_dirs=['pipe/include', python_include],
    language='c++',
    extra_compile_args=extra_compile_args,
    extra_link_args=extra_link_args,
)

client_module = Extension(
    'pipe_stream._client',
    sources=['pipe/source/client/client_module.cpp'],
    include_dirs=['pipe/include', python_include],
    language='c++',
    extra_compile_args=extra_compile_args,
    extra_link_args=extra_link_args,
)

setup(
    name='pipe_stream',
    version='0.2.0',
    description='Pipe Stream - Async Process Management with NDJSON, Framing, Streaming, and Monitoring',
    long_description=open('README.md', 'r', encoding='utf-8').read(),
    long_description_content_type='text/markdown',
    author='Your Name',
    author_email='your.email@example.com',
    url='https://github.com/yourusername/pipe_stream',
    ext_modules=[worker_module, server_module, client_module],
    packages=find_packages(),
    package_data={
        'pipe_stream': ['*.pyi', 'py.typed'],
    },
    install_requires=[
        'psutil>=5.9.0',
    ],
    python_requires='>=3.8',
    license='MIT',
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'Topic :: Software Development :: Libraries :: Python Modules',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Programming Language :: C++',
    ],
    zip_safe=False,
)
