#include "pipe_stream/async_process/stream_merger.hpp"
#include <algorithm>

namespace pipe_stream {
namespace async_process {

StreamMerger::StreamMerger() = default;

StreamMerger::~StreamMerger() = default;

double StreamMerger::get_timestamp() {
    auto now = std::chrono::system_clock::now();
    auto duration = now.time_since_epoch();
    return std::chrono::duration<double>(duration).count();
}

void StreamMerger::push(const StreamEvent& event) {
    std::lock_guard<std::mutex> lock(mutex_);
    queue_.push(event);
}

std::optional<StreamEvent> StreamMerger::pop() {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (queue_.empty()) {
        return std::nullopt;
    }
    
    StreamEvent event = queue_.top();
    queue_.pop();
    
    return event;
}

size_t StreamMerger::size() const {
    std::lock_guard<std::mutex> lock(mutex_);
    return queue_.size();
}

bool StreamMerger::empty() const {
    std::lock_guard<std::mutex> lock(mutex_);
    return queue_.empty();
}

void StreamMerger::clear() {
    std::lock_guard<std::mutex> lock(mutex_);
    
    // Clear by creating a new empty queue
    std::priority_queue<StreamEvent> empty_queue;
    std::swap(queue_, empty_queue);
}

} // namespace async_process
} // namespace pipe_stream
