#ifndef PIPE_STREAM_WORKER_HPP
#define PIPE_STREAM_WORKER_HPP

#include "parser.hpp"
#include "python_interface.hpp"
#include <thread>
#include <atomic>
#include <memory>

namespace pipe_stream {

/**
 * @brief Stream parsing worker that runs in a separate thread
 * 
 * Worker manages a background thread that reads from a stream,
 * parses messages, and invokes callbacks for each extracted message.
 */
class Worker {
public:
    /**
     * @brief Construct a new Worker object
     * 
     * @param reader Stream reader adapter
     * @param parser Message parser
     * @param callback Python callback for extracted messages
     * @param read_chunk_size Number of bytes to read per iteration (default: 4096)
     * @param drain_remaining Process remaining buffer on stop (default: false)
     */
    Worker(
        std::unique_ptr<ReaderAdapter> reader,
        std::unique_ptr<Parser> parser,
        std::unique_ptr<PyCallback> callback,
        size_t read_chunk_size = 4096,
        bool drain_remaining = false
    );
    
    ~Worker();
    
    /**
     * @brief Start the worker thread
     */
    void start();
    
    /**
     * @brief Stop the worker thread and wait for completion
     */
    void stop();
    
    /**
     * @brief Check if worker is currently running
     * @return true if worker thread is active
     */
    bool is_running() const;
    
    /**
     * @brief Check if stop has been requested
     * @return true if stop flag is set
     */
    bool should_stop() const;
    
private:
    std::unique_ptr<ReaderAdapter> reader_;
    std::unique_ptr<Parser> parser_;
    std::unique_ptr<PyCallback> callback_;
    size_t read_chunk_size_;
    bool drain_remaining_;
    
    std::atomic<bool> stop_flag_;
    std::atomic<bool> running_;
    std::thread worker_thread_;
    
    /**
     * @brief Main worker loop that reads and processes stream data
     */
    void run_loop();
    
    /**
     * @brief Process remaining messages in parser buffer
     */
    void drain_buffer();
};

} // namespace pipe_stream

#endif // PIPE_STREAM_WORKER_HPP
