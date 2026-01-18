#include "worker.hpp"

namespace pipe_stream {

Worker::Worker(
    std::unique_ptr<ReaderAdapter> reader,
    std::unique_ptr<Parser> parser,
    std::unique_ptr<PyCallback> callback,
    size_t read_chunk_size,
    bool drain_remaining
) : reader_(std::move(reader)),
    parser_(std::move(parser)),
    callback_(std::move(callback)),
    read_chunk_size_(read_chunk_size),
    drain_remaining_(drain_remaining),
    stop_flag_(false),
    running_(false) {}

Worker::~Worker() {
    // If worker is still running, issue a warning and try to stop it
    if (running_.load() && worker_thread_.joinable()) {
        // Issue ResourceWarning using Python C API warnings
        PyErr_WarnEx(
            PyExc_ResourceWarning,
            "Worker destroyed without calling stop_worker(). "
            "Auto-stopping to prevent resource leak.",
            1  // stack level
        );
        
        // Try to stop gracefully
        try {
            stop();
        } catch (...) {
            // If stop fails, detach the thread
            if (worker_thread_.joinable()) {
                worker_thread_.detach();
            }
        }
    } else if (worker_thread_.joinable()) {
        // Thread exists but not running, just detach
        worker_thread_.detach();
    }
}

void Worker::start() {
    if (running_.load()) {
        return;
    }
    
    stop_flag_.store(false);
    running_.store(true);
    
    worker_thread_ = std::thread(&Worker::run_loop, this);
}

void Worker::stop() {
    if (!running_.load()) {
        return;
    }
    
    stop_flag_.store(true);
    
    if (worker_thread_.joinable()) {
        // Simply join the thread
        // The worker thread manages its own GIL via GILGuard
        worker_thread_.join();
    }
    
    running_.store(false);
}

bool Worker::is_running() const {
    return running_.load();
}

bool Worker::should_stop() const {
    return stop_flag_.load();
}

void Worker::run_loop() {
    GILGuard gil;  // Manage GIL for entire thread
    
    // Read 1 byte at a time except for fixed-length parser
    // For FixedLengthParser, read_chunk_size equals message_size
    size_t effective_chunk_size = (read_chunk_size_ > 1 && read_chunk_size_ < 4096) ? read_chunk_size_ : 1;
    
    try {
        while (!should_stop()) {
            std::vector<uint8_t> data;
            try {
                data = reader_->read(effective_chunk_size);
            } catch (const std::exception& e) {
                break;
            }
            
            if (data.empty()) {
                if (drain_remaining_) {
                    drain_buffer();
                }
                break;
            }
            
            if (should_stop()) {
                break;
            }
            
            parser_->feed(data);
            
            while (!should_stop()) {
                std::optional<Message> msg = parser_->try_extract();
                
                if (!msg.has_value()) {
                    break;
                }
                
                if (should_stop()) {
                    break;
                }
                
                try {
                    callback_->call(msg.value());
                } catch (const std::exception& e) {
                }
            }
        }
    } catch (const std::exception& e) {
    }
    
    running_.store(false);
}

void Worker::drain_buffer() {
    // GIL already acquired by caller (run_loop)
    while (true) {
        std::optional<Message> msg = parser_->try_extract();
        
        if (!msg.has_value()) {
            break;
        }
        
        try {
            callback_->call(msg.value());
        } catch (const std::exception& e) {
        }
    }
}

} // namespace pipe_stream
