#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "version.hpp"

// PipeClient: 自身の stdin/stdout/stderr を使用�E�E:1通信�E�E
// sys.stdin.buffer / sys.stdout.buffer / sys.stderr.buffer
typedef struct {
    PyObject_HEAD
    PyObject* workers_dict;  // {pipe_name: WorkerHandle}
    int is_running;
} PyClientHandle;

static void PyClientHandle_dealloc(PyClientHandle* self) {
    Py_XDECREF(self->workers_dict);
    Py_TYPE(self)->tp_free((PyObject*)self);
}

static PyObject* PyClientHandle_new(PyTypeObject* type, PyObject* args, PyObject* kwds) {
    PyClientHandle* self = (PyClientHandle*)type->tp_alloc(type, 0);
    if (self != nullptr) {
        self->workers_dict = PyDict_New();
        self->is_running = 0;
    }
    return (PyObject*)self;
}

static int PyClientHandle_init(PyClientHandle* self, PyObject* args, PyObject* kwds) {
    return 0;
}

static PyTypeObject PyClientHandleType = {
    PyVarObject_HEAD_INIT(NULL, 0)
};

static void init_client_handle_type() {
    PyClientHandleType.tp_name = "pipe_stream.client.ClientHandle";
    PyClientHandleType.tp_basicsize = sizeof(PyClientHandle);
    PyClientHandleType.tp_dealloc = (destructor)PyClientHandle_dealloc;
    PyClientHandleType.tp_flags = Py_TPFLAGS_DEFAULT;
    PyClientHandleType.tp_doc = "Client Handle for communicating via sys.stdin/stdout/stderr (1:1)";
    PyClientHandleType.tp_new = PyClientHandle_new;
    PyClientHandleType.tp_init = (initproc)PyClientHandle_init;
}

// create_client: クライアントハンドルを作�E
static PyObject* client_create_client(PyObject* self, PyObject* args, PyObject* kwargs) {
    PyClientHandle* handle = (PyClientHandle*)PyObject_CallObject(
        (PyObject*)&PyClientHandleType, nullptr
    );
    if (!handle) {
        return nullptr;
    }
    
    return (PyObject*)handle;
}

// attach_worker: 自身のパイプにワーカーを割り当て
// pipe_name: "stdin", "stdout", "stderr" のぁE��れか
// worker_handle: WorkerHandle オブジェクチE
static PyObject* client_attach_worker(PyObject* self, PyObject* args) {
    PyClientHandle* handle = nullptr;
    const char* pipe_name = nullptr;
    PyObject* worker_handle = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!sO", &PyClientHandleType, &handle, 
                          &pipe_name, &worker_handle)) {
        return nullptr;
    }
    
    // pipe_name の検証
    if (strcmp(pipe_name, "stdin") != 0 && 
        strcmp(pipe_name, "stdout") != 0 && 
        strcmp(pipe_name, "stderr") != 0) {
        PyErr_SetString(PyExc_ValueError, "pipe_name must be 'stdin', 'stdout', or 'stderr'");
        return nullptr;
    }
    
    // 既に割り当てられてぁE��かチェチE��
    if (PyDict_GetItemString(handle->workers_dict, pipe_name)) {
        PyErr_Format(PyExc_ValueError, 
                     "Worker already attached to pipe '%s'", 
                     pipe_name);
        return nullptr;
    }
    
    // ワーカーを割り当て
    PyDict_SetItemString(handle->workers_dict, pipe_name, worker_handle);
    
    Py_RETURN_NONE;
}

// detach_worker: ワーカーの割り当てを解除
static PyObject* client_detach_worker(PyObject* self, PyObject* args) {
    PyClientHandle* handle = nullptr;
    const char* pipe_name = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!s", &PyClientHandleType, &handle, &pipe_name)) {
        return nullptr;
    }
    
    if (PyDict_DelItemString(handle->workers_dict, pipe_name) < 0) {
        PyErr_Clear();
        PyErr_Format(PyExc_ValueError, 
                     "No worker attached to pipe '%s'", 
                     pipe_name);
        return nullptr;
    }
    
    Py_RETURN_NONE;
}

// get_worker: 持E��したパイプに割り当てられたワーカーを取征E
static PyObject* client_get_worker(PyObject* self, PyObject* args) {
    PyClientHandle* handle = nullptr;
    const char* pipe_name = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!s", &PyClientHandleType, &handle, &pipe_name)) {
        return nullptr;
    }
    
    PyObject* worker = PyDict_GetItemString(handle->workers_dict, pipe_name);
    if (!worker) {
        PyErr_Format(PyExc_ValueError, 
                     "No worker attached to pipe '%s'", 
                     pipe_name);
        return nullptr;
    }
    
    Py_INCREF(worker);
    return worker;
}

// get_workers: 全てのワーカーの辞書を取征E
static PyObject* client_get_workers(PyObject* self, PyObject* args) {
    PyClientHandle* handle = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!", &PyClientHandleType, &handle)) {
        return nullptr;
    }
    
    Py_INCREF(handle->workers_dict);
    return handle->workers_dict;
}

// version
static PyObject* client_version(PyObject* self, PyObject* args) {
    return PyUnicode_FromString(PIPE_STREAM_VERSION);
}

// メソチE��定義
static PyMethodDef ClientMethods[] = {
    {"create_client", (PyCFunction)client_create_client, METH_VARARGS | METH_KEYWORDS,
     "Create a client handle"},
    {"attach_worker", client_attach_worker, METH_VARARGS,
     "Attach a worker to a pipe (stdin/stdout/stderr)"},
    {"detach_worker", client_detach_worker, METH_VARARGS,
     "Detach a worker from a pipe"},
    {"get_worker", client_get_worker, METH_VARARGS,
     "Get the worker attached to a pipe"},
    {"get_workers", client_get_workers, METH_VARARGS,
     "Get all workers dictionary"},
    {"version", client_version, METH_NOARGS,
     "Get module version"},
    {nullptr, nullptr, 0, nullptr}
};

// モジュール定義
static struct PyModuleDef clientmodule = {
    PyModuleDef_HEAD_INIT,
    "client",
    "PipeClient module for communicating via sys.stdin/stdout/stderr (1:1 communication)",
    -1,
    ClientMethods
};

// モジュール初期匁E
PyMODINIT_FUNC PyInit__client(void) {
    init_client_handle_type();
    
    if (PyType_Ready(&PyClientHandleType) < 0) {
        return nullptr;
    }
    
    PyObject* module = PyModule_Create(&clientmodule);
    if (module == nullptr) {
        return nullptr;
    }
    
    Py_INCREF(&PyClientHandleType);
    if (PyModule_AddObject(module, "ClientHandle", (PyObject*)&PyClientHandleType) < 0) {
        Py_DECREF(&PyClientHandleType);
        Py_DECREF(module);
        return nullptr;
    }
    
    PyModule_AddStringConstant(module, "__version__", PIPE_STREAM_VERSION);
    
    return module;
}
