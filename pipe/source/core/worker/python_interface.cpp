#include "python_interface.hpp"

namespace pipe_stream {

// GILGuard implementation
GILGuard::GILGuard() : state_(PyGILState_Ensure()) {}
GILGuard::~GILGuard() { PyGILState_Release(state_); }

// GILUnlock implementation
GILUnlock::GILUnlock() : state_(PyEval_SaveThread()) {}
GILUnlock::~GILUnlock() { PyEval_RestoreThread(state_); }

// ReaderAdapter implementation
ReaderAdapter::ReaderAdapter(PyObject* reader) : reader_(reader) {
    if (!reader_) {
        throw std::invalid_argument("reader is nullptr");
    }
    Py_INCREF(reader_);
}

ReaderAdapter::~ReaderAdapter() {
    GILGuard gil;
    Py_XDECREF(reader_);
}

ReaderAdapter::ReaderAdapter(ReaderAdapter&& other) noexcept : reader_(other.reader_) {
    other.reader_ = nullptr;
}

ReaderAdapter& ReaderAdapter::operator=(ReaderAdapter&& other) noexcept {
    if (this != &other) {
        GILGuard gil;
        Py_XDECREF(reader_);
        reader_ = other.reader_;
        other.reader_ = nullptr;
    }
    return *this;
}

std::vector<uint8_t> ReaderAdapter::read(size_t n) {
    GILGuard gil;
    
    PyObject* result = PyObject_CallMethod(
        reader_, "read", "n", static_cast<Py_ssize_t>(n)
    );
    
    if (!result) {
        PyErr_Print();
        throw std::runtime_error("reader.read() failed");
    }
    
    std::vector<uint8_t> data;
    if (PyBytes_Check(result)) {
        char* buffer;
        Py_ssize_t length;
        PyBytes_AsStringAndSize(result, &buffer, &length);
        data.assign(
            reinterpret_cast<uint8_t*>(buffer),
            reinterpret_cast<uint8_t*>(buffer) + length
        );
    }
    
    Py_DECREF(result);
    return data;
}

// PyCallback implementation
PyCallback::PyCallback(PyObject* callback) : callback_(callback) {
    if (!callback_) {
        throw std::invalid_argument("callback is nullptr");
    }
    Py_INCREF(callback_);
}

PyCallback::~PyCallback() {
    GILGuard gil;
    Py_XDECREF(callback_);
}

PyCallback::PyCallback(PyCallback&& other) noexcept : callback_(other.callback_) {
    other.callback_ = nullptr;
}

PyCallback& PyCallback::operator=(PyCallback&& other) noexcept {
    if (this != &other) {
        GILGuard gil;
        Py_XDECREF(callback_);
        callback_ = other.callback_;
        other.callback_ = nullptr;
    }
    return *this;
}

void PyCallback::call(const Message& msg) {
    GILGuard gil;
    
    PyObject* py_payload = PyBytes_FromStringAndSize(
        reinterpret_cast<const char*>(msg.payload.data()),
        msg.payload.size()
    );
    
    if (!py_payload) {
        PyErr_Print();
        return;
    }
    
    PyObject* py_header = Py_None;
    if (msg.header.has_value()) {
        py_header = header_to_dict(msg.header.value());
    } else {
        Py_INCREF(Py_None);
    }
    
    PyObject* py_meta = meta_to_dict(msg.meta);
    
    PyObject* result = PyObject_CallFunctionObjArgs(
        callback_, py_payload, py_header, py_meta, nullptr
    );
    
    Py_DECREF(py_payload);
    Py_DECREF(py_header);
    Py_DECREF(py_meta);
    
    if (!result) {
        PyErr_Print();
    } else {
        Py_DECREF(result);
    }
}

PyObject* PyCallback::header_to_dict(const Header& header) {
    PyObject* dict = PyDict_New();
    if (!dict) {
        return Py_None;
    }
    
    for (const auto& field : header.fields) {
        PyObject* key = PyUnicode_FromString(field.name.c_str());
        PyObject* value = PyLong_FromUnsignedLongLong(field.value);
        PyDict_SetItem(dict, key, value);
        Py_DECREF(key);
        Py_DECREF(value);
    }
    
    return dict;
}

PyObject* PyCallback::meta_to_dict(const MessageMeta& meta) {
    PyObject* dict = PyDict_New();
    if (!dict) {
        Py_INCREF(Py_None);
        return Py_None;
    }
    
    PyDict_SetItemString(dict, "raw_size", 
        PyLong_FromSize_t(meta.raw_size));
    PyDict_SetItemString(dict, "payload_size", 
        PyLong_FromSize_t(meta.payload_size));
    PyDict_SetItemString(dict, "header_size", 
        PyLong_FromSize_t(meta.header_size));
    PyDict_SetItemString(dict, "sequence_id", 
        PyLong_FromUnsignedLongLong(meta.sequence_id));
    PyDict_SetItemString(dict, "timestamp_ns", 
        PyLong_FromUnsignedLongLong(meta.timestamp_ns));
    
    return dict;
}

} // namespace pipe_stream
