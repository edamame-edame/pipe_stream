#ifndef PIPE_STREAM_PYTHON_INTERFACE_HPP
#define PIPE_STREAM_PYTHON_INTERFACE_HPP

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "message.hpp"
#include <memory>
#include <stdexcept>

namespace pipe_stream {

class GILGuard {
public:
    GILGuard();
    ~GILGuard();
    GILGuard(const GILGuard&) = delete;
    GILGuard& operator=(const GILGuard&) = delete;
private:
    PyGILState_STATE state_;
};

class GILUnlock {
public:
    GILUnlock();
    ~GILUnlock();
    GILUnlock(const GILUnlock&) = delete;
    GILUnlock& operator=(const GILUnlock&) = delete;
private:
    PyThreadState* state_;
};

class ReaderAdapter {
public:
    explicit ReaderAdapter(PyObject* reader);
    ~ReaderAdapter();
    
    ReaderAdapter(const ReaderAdapter&) = delete;
    ReaderAdapter& operator=(const ReaderAdapter&) = delete;
    ReaderAdapter(ReaderAdapter&& other) noexcept;
    ReaderAdapter& operator=(ReaderAdapter&& other) noexcept;
    
    std::vector<uint8_t> read(size_t n);
    
private:
    PyObject* reader_;
};

class PyCallback {
public:
    explicit PyCallback(PyObject* callback);
    ~PyCallback();
    
    PyCallback(const PyCallback&) = delete;
    PyCallback& operator=(const PyCallback&) = delete;
    PyCallback(PyCallback&& other) noexcept;
    PyCallback& operator=(PyCallback&& other) noexcept;
    
    void call(const Message& msg);
    
private:
    PyObject* callback_;
    
    PyObject* header_to_dict(const Header& header);
    PyObject* meta_to_dict(const MessageMeta& meta);
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PYTHON_INTERFACE_HPP
