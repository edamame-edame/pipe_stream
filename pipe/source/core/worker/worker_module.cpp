#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "version.hpp"
#include "worker.hpp"
#include "parser_delimiter.hpp"
#include "parser_delim_with_start.hpp"
#include "parser_fixed_length.hpp"
#include "parser_length_prefixed.hpp"
#include "parser_header_format.hpp"
#include <map>
#include <vector>
#include <memory>
#include <mutex>

using namespace pipe_stream;

/** @brief Global worker management */
static std::map<int, std::unique_ptr<Worker>> g_workers;
static std::mutex g_workers_mutex;
static int g_next_worker_id = 1;

/** @brief PyWorkerHandle type definition */
typedef struct {
    PyObject_HEAD
    int worker_id;
} PyWorkerHandle;

/** @brief PyWorkerHandle methods */
static void PyWorkerHandle_dealloc(PyWorkerHandle* self) {
    Py_TYPE(self)->tp_free((PyObject*)self);
}

static PyObject* PyWorkerHandle_new(PyTypeObject* type, PyObject* args, PyObject* kwds) {
    PyWorkerHandle* self = (PyWorkerHandle*)type->tp_alloc(type, 0);
    if (self != nullptr) {
        self->worker_id = -1;
    }
    return (PyObject*)self;
}

static int PyWorkerHandle_init(PyWorkerHandle* self, PyObject* args, PyObject* kwds) {
    return 0;
}

/** @brief PyWorkerHandle type definition (C++11+ designated initializers not available) */
static PyTypeObject PyWorkerHandleType = {
    PyVarObject_HEAD_INIT(NULL, 0)
};

static void init_worker_handle_type() {
    PyWorkerHandleType.tp_name = "pipe_stream.worker.WorkerHandle";
    PyWorkerHandleType.tp_basicsize = sizeof(PyWorkerHandle);
    PyWorkerHandleType.tp_dealloc = (destructor)PyWorkerHandle_dealloc;
    PyWorkerHandleType.tp_flags = Py_TPFLAGS_DEFAULT;
    PyWorkerHandleType.tp_doc = "Worker Handle";
    PyWorkerHandleType.tp_new = PyWorkerHandle_new;
    PyWorkerHandleType.tp_init = (initproc)PyWorkerHandle_init;
}

/** @brief Helper functions */
static std::vector<uint8_t> py_bytes_to_vector(PyObject* obj) {
    if (!PyBytes_Check(obj)) {
        throw std::invalid_argument("Expected bytes object");
    }
    
    char* buffer;
    Py_ssize_t length;
    PyBytes_AsStringAndSize(obj, &buffer, &length);
    
    return std::vector<uint8_t>(
        reinterpret_cast<uint8_t*>(buffer),
        reinterpret_cast<uint8_t*>(buffer) + length
    );
}

static std::unique_ptr<Parser> create_parser_from_dict(PyObject* parser_config) {
    if (!PyDict_Check(parser_config)) {
        throw std::invalid_argument("parser_config must be a dict");
    }
    
    PyObject* type_obj = PyDict_GetItemString(parser_config, "type");
    if (!type_obj || !PyUnicode_Check(type_obj)) {
        throw std::invalid_argument("parser_config must have 'type' field");
    }
    
    const char* type_str = PyUnicode_AsUTF8(type_obj);
    std::string parser_type(type_str);
    
    size_t max_size = 0;
    OversizeAction oversize_action = OversizeAction::ERROR;
    
    PyObject* max_size_obj = PyDict_GetItemString(parser_config, "max_size");
    if (max_size_obj && PyLong_Check(max_size_obj)) {
        max_size = PyLong_AsSize_t(max_size_obj);
    }
    
    PyObject* oversize_obj = PyDict_GetItemString(parser_config, "oversize_action");
    if (oversize_obj && PyUnicode_Check(oversize_obj)) {
        const char* action_str = PyUnicode_AsUTF8(oversize_obj);
        if (strcmp(action_str, "drop") == 0) {
            oversize_action = OversizeAction::DROP;
        } else if (strcmp(action_str, "truncate") == 0) {
            oversize_action = OversizeAction::TRUNCATE;
        }
    }
    
    if (parser_type == "delimiter") {
        PyObject* delimiter_obj = PyDict_GetItemString(parser_config, "delimiter");
        if (!delimiter_obj) {
            throw std::invalid_argument("delimiter parser requires 'delimiter'");
        }
        auto delimiter = py_bytes_to_vector(delimiter_obj);
        
        bool include_delimiter = false;
        bool strip_delimiter = false;
        
        PyObject* include_obj = PyDict_GetItemString(parser_config, "include_delimiter");
        if (include_obj && PyObject_IsTrue(include_obj)) {
            include_delimiter = true;
        }
        
        PyObject* strip_obj = PyDict_GetItemString(parser_config, "strip_delimiter");
        if (strip_obj && PyObject_IsTrue(strip_obj)) {
            strip_delimiter = true;
        }
        
        return std::make_unique<DelimiterParser>(
            delimiter, include_delimiter, strip_delimiter, max_size, oversize_action
        );
    }
    else if (parser_type == "delim_with_start") {
        PyObject* start_obj = PyDict_GetItemString(parser_config, "start_code");
        PyObject* end_obj = PyDict_GetItemString(parser_config, "end_delimiter");
        
        if (!start_obj || !end_obj) {
            throw std::invalid_argument("delim_with_start requires 'start_code' and 'end_delimiter'");
        }
        
        auto start_code = py_bytes_to_vector(start_obj);
        auto end_delimiter = py_bytes_to_vector(end_obj);
        
        bool include_start = true;
        bool include_end = true;
        
        PyObject* inc_start_obj = PyDict_GetItemString(parser_config, "include_start");
        if (inc_start_obj && !PyObject_IsTrue(inc_start_obj)) {
            include_start = false;
        }
        
        PyObject* inc_end_obj = PyDict_GetItemString(parser_config, "include_end");
        if (inc_end_obj && !PyObject_IsTrue(inc_end_obj)) {
            include_end = false;
        }
        
        return std::make_unique<DelimWithStartParser>(
            start_code, end_delimiter, include_start, include_end,
            GarbageAction::DROP, max_size, oversize_action
        );
    }
    else if (parser_type == "fixed_length") {
        PyObject* size_obj = PyDict_GetItemString(parser_config, "message_size");
        if (!size_obj || !PyLong_Check(size_obj)) {
            throw std::invalid_argument("fixed_length requires 'message_size'");
        }
        
        size_t message_size = PyLong_AsSize_t(size_obj);
        bool allow_partial = false;
        
        PyObject* partial_obj = PyDict_GetItemString(parser_config, "allow_partial_at_eof");
        if (partial_obj && PyObject_IsTrue(partial_obj)) {
            allow_partial = true;
        }
        
        return std::make_unique<FixedLengthParser>(message_size, allow_partial);
    }
    else if (parser_type == "length_prefixed") {
        PyObject* field_size_obj = PyDict_GetItemString(parser_config, "length_field_size");
        if (!field_size_obj || !PyLong_Check(field_size_obj)) {
            throw std::invalid_argument("length_prefixed requires 'length_field_size'");
        }
        
        size_t length_field_size = PyLong_AsSize_t(field_size_obj);
        ByteOrder byteorder = ByteOrder::BIG_ENDIAN;
        bool length_includes_header = false;
        
        PyObject* order_obj = PyDict_GetItemString(parser_config, "byteorder");
        if (order_obj && PyUnicode_Check(order_obj)) {
            const char* order_str = PyUnicode_AsUTF8(order_obj);
            if (strcmp(order_str, "little") == 0) {
                byteorder = ByteOrder::LITTLE_ENDIAN;
            }
        }
        
        PyObject* includes_obj = PyDict_GetItemString(parser_config, "length_includes_header");
        if (includes_obj && PyObject_IsTrue(includes_obj)) {
            length_includes_header = true;
        }
        
        return std::make_unique<LengthPrefixedParser>(
            length_field_size, byteorder, length_includes_header, max_size, oversize_action
        );
    }
    else if (parser_type == "header_format") {
        PyObject* format_obj = PyDict_GetItemString(parser_config, "struct_format");
        PyObject* index_obj = PyDict_GetItemString(parser_config, "length_field_index");
        
        if (!format_obj || !PyUnicode_Check(format_obj) || !index_obj || !PyLong_Check(index_obj)) {
            throw std::invalid_argument("header_format requires 'struct_format' and 'length_field_index'");
        }
        
        std::string struct_format(PyUnicode_AsUTF8(format_obj));
        size_t length_field_index = PyLong_AsSize_t(index_obj);
        
        std::vector<std::string> field_names;
        PyObject* names_obj = PyDict_GetItemString(parser_config, "field_names");
        if (names_obj && PyList_Check(names_obj)) {
            Py_ssize_t len = PyList_Size(names_obj);
            for (Py_ssize_t i = 0; i < len; ++i) {
                PyObject* name_obj = PyList_GetItem(names_obj, i);
                if (PyUnicode_Check(name_obj)) {
                    field_names.push_back(PyUnicode_AsUTF8(name_obj));
                }
            }
        }
        
        ByteOrder byteorder = ByteOrder::BIG_ENDIAN;
        bool length_includes_header = false;
        
        PyObject* order_obj = PyDict_GetItemString(parser_config, "byteorder");
        if (order_obj && PyUnicode_Check(order_obj)) {
            const char* order_str = PyUnicode_AsUTF8(order_obj);
            if (strcmp(order_str, "little") == 0) {
                byteorder = ByteOrder::LITTLE_ENDIAN;
            }
        }
        
        PyObject* includes_obj = PyDict_GetItemString(parser_config, "length_includes_header");
        if (includes_obj && PyObject_IsTrue(includes_obj)) {
            length_includes_header = true;
        }
        
        return std::make_unique<HeaderFormatParser>(
            struct_format, length_field_index, field_names, byteorder,
            length_includes_header, max_size, oversize_action
        );
    }
    
    throw std::invalid_argument("Unknown parser type: " + parser_type);
}

// create_worker
static PyObject* worker_create_worker(PyObject* self, PyObject* args, PyObject* kwargs) {
    PyObject* reader = nullptr;
    PyObject* parser_config = nullptr;
    PyObject* callback = nullptr;
    size_t read_chunk_size = 4096;
    int drain_remaining = 0;
    
    static char* kwlist[] = {
        (char*)"reader", (char*)"parser_config", (char*)"callback",
        (char*)"read_chunk_size", (char*)"drain_remaining", nullptr
    };
    
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "OOO|np", kwlist,
                                     &reader, &parser_config, &callback,
                                     &read_chunk_size, &drain_remaining)) {
        return nullptr;
    }
    
    try {
        auto parser = create_parser_from_dict(parser_config);
        auto reader_adapter = std::make_unique<ReaderAdapter>(reader);
        auto py_callback = std::make_unique<PyCallback>(callback);
        
        auto worker = std::make_unique<Worker>(
            std::move(reader_adapter),
            std::move(parser),
            std::move(py_callback),
            read_chunk_size,
            drain_remaining != 0
        );
        
        worker->start();
        
        int worker_id;
        {
            std::lock_guard<std::mutex> lock(g_workers_mutex);
            worker_id = g_next_worker_id++;
            g_workers[worker_id] = std::move(worker);
        }
        
        PyWorkerHandle* handle = (PyWorkerHandle*)PyObject_CallObject(
            (PyObject*)&PyWorkerHandleType, nullptr
        );
        if (!handle) {
            return nullptr;
        }
        handle->worker_id = worker_id;
        
        return (PyObject*)handle;
        
    } catch (const std::exception& e) {
        PyErr_SetString(PyExc_RuntimeError, e.what());
        return nullptr;
    }
}

// stop_worker
static PyObject* worker_stop_worker(PyObject* self, PyObject* args) {
    PyWorkerHandle* handle = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!", &PyWorkerHandleType, &handle)) {
        return nullptr;
    }
    
    try {
        std::unique_ptr<Worker> worker;
        
        // Extract worker from map with mutex locked
        {
            std::lock_guard<std::mutex> lock(g_workers_mutex);
            auto it = g_workers.find(handle->worker_id);
            if (it != g_workers.end()) {
                worker = std::move(it->second);
                g_workers.erase(it);
            }
        }
        
        // Stop worker outside of mutex lock
        // This prevents deadlock if worker cleanup needs to acquire locks
        if (worker) {
            worker->stop();
        }
        
        Py_RETURN_NONE;
        
    } catch (const std::exception& e) {
        PyErr_SetString(PyExc_RuntimeError, e.what());
        return nullptr;
    }
}

// stop_all_workers
static PyObject* worker_stop_all_workers(PyObject* self, PyObject* args) {
    try {
        std::lock_guard<std::mutex> lock(g_workers_mutex);
        for (auto& pair : g_workers) {
            pair.second->stop();
        }
        g_workers.clear();
        
        Py_RETURN_NONE;
        
    } catch (const std::exception& e) {
        PyErr_SetString(PyExc_RuntimeError, e.what());
        return nullptr;
    }
}

// version
static PyObject* worker_version(PyObject* self, PyObject* args) {
    return PyUnicode_FromString(Version::string);
}

/**
 * @brief Module cleanup function (automatically called on Python exit)
 */
static void worker_module_cleanup(void) {
    // Stop all workers and release resources
    // Extract all workers from map first (without holding lock during stop)
    std::vector<std::unique_ptr<Worker>> workers_to_stop;
    
    {
        std::lock_guard<std::mutex> lock(g_workers_mutex);
        for (auto& pair : g_workers) {
            workers_to_stop.push_back(std::move(pair.second));
        }
        g_workers.clear();
    }
    
    // Stop workers without holding mutex
    // Note: At this point Python is shutting down, so GIL state is undefined
    // We rely on Worker destructor to clean up properly
    workers_to_stop.clear();
}

/** @brief Module method definitions */
static PyMethodDef WorkerMethods[] = {
    {"create_worker", (PyCFunction)worker_create_worker, 
     METH_VARARGS | METH_KEYWORDS,
     "Create and start a message stream worker"},
    {"stop_worker", worker_stop_worker, METH_VARARGS,
     "Stop a specific worker"},
    {"stop_all_workers", worker_stop_all_workers, METH_NOARGS,
     "Stop all workers"},
    {"version", worker_version, METH_NOARGS,
     "Get module version"},
    {nullptr, nullptr, 0, nullptr}
};

/** @brief Module definition */
static struct PyModuleDef worker_module = {
    PyModuleDef_HEAD_INIT,
    "worker",
    "Message Stream Worker Module",
    -1,
    WorkerMethods
};

/** @brief Module initialization */
PyMODINIT_FUNC PyInit__worker(void) {
    init_worker_handle_type();
    
    if (PyType_Ready(&PyWorkerHandleType) < 0) {
        return nullptr;
    }
    
    PyObject* m = PyModule_Create(&worker_module);
    if (m == nullptr) {
        return nullptr;
    }
    
    Py_INCREF(&PyWorkerHandleType);
    if (PyModule_AddObject(m, "WorkerHandle", (PyObject*)&PyWorkerHandleType) < 0) {
        Py_DECREF(&PyWorkerHandleType);
        Py_DECREF(m);
        return nullptr;
    }
    
    PyModule_AddStringConstant(m, "__version__", PIPE_STREAM_VERSION);
    
    // Note: We don't register Py_AtExit cleanup because:
    // 1. At Python shutdown, GIL state is undefined
    // 2. Python objects (reader, callback) may already be destroyed
    // 3. OS will clean up threads and resources anyway
    // Users should call stop_worker() or stop_all_workers() before exit
    
    return m;
}
