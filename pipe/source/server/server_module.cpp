#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "version.hpp"

// PipeServer: 褁E��の子�Eロセスを管琁E��る！E:多通信�E�E
// asyncio.subprocess.Process の stdin/stdout/stderr (StreamReader/StreamWriter) を使用
typedef struct {
    PyObject_HEAD
    PyObject* children_dict;  // {child_id: {'process': Process, 'workers': {pipe_name: WorkerHandle}}}
    int next_child_id;
    int is_running;
} PyServerHandle;

static void PyServerHandle_dealloc(PyServerHandle* self) {
    Py_XDECREF(self->children_dict);
    Py_TYPE(self)->tp_free((PyObject*)self);
}

static PyObject* PyServerHandle_new(PyTypeObject* type, PyObject* args, PyObject* kwds) {
    PyServerHandle* self = (PyServerHandle*)type->tp_alloc(type, 0);
    if (self != nullptr) {
        self->children_dict = PyDict_New();
        self->next_child_id = 0;
        self->is_running = 0;
    }
    return (PyObject*)self;
}

static int PyServerHandle_init(PyServerHandle* self, PyObject* args, PyObject* kwds) {
    return 0;
}

static PyTypeObject PyServerHandleType = {
    PyVarObject_HEAD_INIT(NULL, 0)
};

static void init_server_handle_type() {
    PyServerHandleType.tp_name = "pipe_stream.server.ServerHandle";
    PyServerHandleType.tp_basicsize = sizeof(PyServerHandle);
    PyServerHandleType.tp_dealloc = (destructor)PyServerHandle_dealloc;
    PyServerHandleType.tp_flags = Py_TPFLAGS_DEFAULT;
    PyServerHandleType.tp_doc = "Server Handle for managing multiple child processes (1:N)";
    PyServerHandleType.tp_new = PyServerHandle_new;
    PyServerHandleType.tp_init = (initproc)PyServerHandle_init;
}

// create_server: サーバ�Eハンドルを作�E
static PyObject* server_create_server(PyObject* self, PyObject* args, PyObject* kwargs) {
    PyServerHandle* handle = (PyServerHandle*)PyObject_CallObject(
        (PyObject*)&PyServerHandleType, nullptr
    );
    if (!handle) {
        return nullptr;
    }
    
    return (PyObject*)handle;
}

// register_child: 子�Eロセスを登録
// process: asyncio.subprocess.Process オブジェクチE
// 戻り値: child_id (int)
static PyObject* server_register_child(PyObject* self, PyObject* args) {
    PyServerHandle* handle = nullptr;
    PyObject* process = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!O", &PyServerHandleType, &handle, &process)) {
        return nullptr;
    }
    
    int child_id = handle->next_child_id++;
    
    PyObject* child_info = PyDict_New();
    PyDict_SetItemString(child_info, "process", process);
    PyDict_SetItemString(child_info, "workers", PyDict_New());
    
    PyObject* child_id_obj = PyLong_FromLong(child_id);
    PyDict_SetItem(handle->children_dict, child_id_obj, child_info);
    Py_DECREF(child_id_obj);
    Py_DECREF(child_info);
    
    return PyLong_FromLong(child_id);
}

// attach_worker: 子�Eロセスのパイプにワーカーを割り当て
// child_id: 子�EロセスID
// pipe_name: "stdin", "stdout", "stderr" のぁE��れか
// worker_handle: WorkerHandle オブジェクチE
static PyObject* server_attach_worker(PyObject* self, PyObject* args) {
    PyServerHandle* handle = nullptr;
    int child_id = -1;
    const char* pipe_name = nullptr;
    PyObject* worker_handle = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!isO", &PyServerHandleType, &handle, 
                          &child_id, &pipe_name, &worker_handle)) {
        return nullptr;
    }
    
    // child_id の検証
    PyObject* child_id_obj = PyLong_FromLong(child_id);
    PyObject* child_info = PyDict_GetItem(handle->children_dict, child_id_obj);
    Py_DECREF(child_id_obj);
    
    if (!child_info) {
        PyErr_Format(PyExc_ValueError, "Unknown child_id: %d", child_id);
        return nullptr;
    }
    
    // pipe_name の検証
    if (strcmp(pipe_name, "stdin") != 0 && 
        strcmp(pipe_name, "stdout") != 0 && 
        strcmp(pipe_name, "stderr") != 0) {
        PyErr_SetString(PyExc_ValueError, "pipe_name must be 'stdin', 'stdout', or 'stderr'");
        return nullptr;
    }
    
    // workers 辞書を取征E
    PyObject* workers_dict = PyDict_GetItemString(child_info, "workers");
    if (!workers_dict) {
        PyErr_SetString(PyExc_RuntimeError, "Invalid child_info structure");
        return nullptr;
    }
    
    // 既に割り当てられてぁE��かチェチE��
    if (PyDict_GetItemString(workers_dict, pipe_name)) {
        PyErr_Format(PyExc_ValueError, 
                     "Worker already attached to pipe '%s' for child %d", 
                     pipe_name, child_id);
        return nullptr;
    }
    
    // ワーカーを割り当て
    PyDict_SetItemString(workers_dict, pipe_name, worker_handle);
    
    Py_RETURN_NONE;
}

// detach_worker: ワーカーの割り当てを解除
static PyObject* server_detach_worker(PyObject* self, PyObject* args) {
    PyServerHandle* handle = nullptr;
    int child_id = -1;
    const char* pipe_name = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!is", &PyServerHandleType, &handle, 
                          &child_id, &pipe_name)) {
        return nullptr;
    }
    
    PyObject* child_id_obj = PyLong_FromLong(child_id);
    PyObject* child_info = PyDict_GetItem(handle->children_dict, child_id_obj);
    Py_DECREF(child_id_obj);
    
    if (!child_info) {
        PyErr_Format(PyExc_ValueError, "Unknown child_id: %d", child_id);
        return nullptr;
    }
    
    PyObject* workers_dict = PyDict_GetItemString(child_info, "workers");
    if (!workers_dict) {
        PyErr_SetString(PyExc_RuntimeError, "Invalid child_info structure");
        return nullptr;
    }
    
    if (PyDict_DelItemString(workers_dict, pipe_name) < 0) {
        PyErr_Clear();
        PyErr_Format(PyExc_ValueError, 
                     "No worker attached to pipe '%s' for child %d", 
                     pipe_name, child_id);
        return nullptr;
    }
    
    Py_RETURN_NONE;
}

// unregister_child: 子�Eロセスの登録を解除
static PyObject* server_unregister_child(PyObject* self, PyObject* args) {
    PyServerHandle* handle = nullptr;
    int child_id = -1;
    
    if (!PyArg_ParseTuple(args, "O!i", &PyServerHandleType, &handle, &child_id)) {
        return nullptr;
    }
    
    PyObject* child_id_obj = PyLong_FromLong(child_id);
    if (PyDict_DelItem(handle->children_dict, child_id_obj) < 0) {
        Py_DECREF(child_id_obj);
        PyErr_Format(PyExc_ValueError, "Unknown child_id: %d", child_id);
        return nullptr;
    }
    Py_DECREF(child_id_obj);
    
    Py_RETURN_NONE;
}

// get_children: 登録されてぁE��子�EロセスIDのリストを取征E
static PyObject* server_get_children(PyObject* self, PyObject* args) {
    PyServerHandle* handle = nullptr;
    
    if (!PyArg_ParseTuple(args, "O!", &PyServerHandleType, &handle)) {
        return nullptr;
    }
    
    return PyDict_Keys(handle->children_dict);
}

// get_process: 子�Eロセスの Process オブジェクトを取征E
static PyObject* server_get_process(PyObject* self, PyObject* args) {
    PyServerHandle* handle = nullptr;
    int child_id = -1;
    
    if (!PyArg_ParseTuple(args, "O!i", &PyServerHandleType, &handle, &child_id)) {
        return nullptr;
    }
    
    PyObject* child_id_obj = PyLong_FromLong(child_id);
    PyObject* child_info = PyDict_GetItem(handle->children_dict, child_id_obj);
    Py_DECREF(child_id_obj);
    
    if (!child_info) {
        PyErr_Format(PyExc_ValueError, "Unknown child_id: %d", child_id);
        return nullptr;
    }
    
    PyObject* process = PyDict_GetItemString(child_info, "process");
    if (!process) {
        PyErr_SetString(PyExc_RuntimeError, "Invalid child_info structure");
        return nullptr;
    }
    
    Py_INCREF(process);
    return process;
}

// version
static PyObject* server_version(PyObject* self, PyObject* args) {
    return PyUnicode_FromString(PIPE_STREAM_VERSION);
}

// メソチE��定義
static PyMethodDef ServerMethods[] = {
    {"create_server", (PyCFunction)server_create_server, METH_VARARGS | METH_KEYWORDS,
     "Create a server handle"},
    {"register_child", server_register_child, METH_VARARGS,
     "Register a child process. Returns child_id."},
    {"attach_worker", server_attach_worker, METH_VARARGS,
     "Attach a worker to a child's pipe (stdin/stdout/stderr)"},
    {"detach_worker", server_detach_worker, METH_VARARGS,
     "Detach a worker from a child's pipe"},
    {"unregister_child", server_unregister_child, METH_VARARGS,
     "Unregister a child process"},
    {"get_children", server_get_children, METH_VARARGS,
     "Get list of registered child IDs"},
    {"get_process", server_get_process, METH_VARARGS,
     "Get the Process object for a child"},
    {"version", server_version, METH_NOARGS,
     "Get module version"},
    {nullptr, nullptr, 0, nullptr}
};

// モジュール定義
static struct PyModuleDef servermodule = {
    PyModuleDef_HEAD_INIT,
    "server",
    "PipeServer module for managing child processes (1:N communication)",
    -1,
    ServerMethods
};

// モジュール初期匁E
PyMODINIT_FUNC PyInit__server(void) {
    init_server_handle_type();
    
    if (PyType_Ready(&PyServerHandleType) < 0) {
        return nullptr;
    }
    
    PyObject* module = PyModule_Create(&servermodule);
    if (module == nullptr) {
        return nullptr;
    }
    
    Py_INCREF(&PyServerHandleType);
    if (PyModule_AddObject(module, "ServerHandle", (PyObject*)&PyServerHandleType) < 0) {
        Py_DECREF(&PyServerHandleType);
        Py_DECREF(module);
        return nullptr;
    }
    
    PyModule_AddStringConstant(module, "__version__", PIPE_STREAM_VERSION);
    
    return module;
}
