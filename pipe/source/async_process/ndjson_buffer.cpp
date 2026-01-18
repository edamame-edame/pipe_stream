#include "pipe_stream/async_process/ndjson_buffer.hpp"
#include <algorithm>
#include <stdexcept>

namespace pipe_stream {
namespace async_process {

LineBuffer::LineBuffer(size_t initial_reserve_size) 
    : partial_line_(), initial_reserve_size_(initial_reserve_size) {
    
    // Validate reserve size to prevent pipe blocking and memory issues
    if (initial_reserve_size_ < MIN_RESERVE_SIZE) {
        throw std::invalid_argument(
            "LineBuffer: Initial reserve size must be at least " + 
            std::to_string(MIN_RESERVE_SIZE) + " bytes (1KB)"
        );
    }
    
    if (initial_reserve_size_ > MAX_RESERVE_SIZE) {
        throw std::invalid_argument(
            "LineBuffer: Initial reserve size must not exceed " + 
            std::to_string(MAX_RESERVE_SIZE) + " bytes (64KB) to prevent pipe blocking"
        );
    }
    
    // Reserve the validated size
    partial_line_.reserve(initial_reserve_size_);
}

LineBuffer::~LineBuffer() = default;

std::optional<std::string> LineBuffer::read_line() {
    // Find newline character
    size_t pos = partial_line_.find('\n');
    
    if (pos == std::string::npos) {
        // No complete line available
        return std::nullopt;
    }
    
    // Extract line (excluding newline)
    std::string line = partial_line_.substr(0, pos);
    
    // Remove trailing \r if present (handle CRLF)
    if (!line.empty() && line.back() == '\r') {
        line.pop_back();
    }
    
    // Remove the processed line from buffer
    partial_line_.erase(0, pos + 1);
    
    return line;
}

void LineBuffer::feed(const char* data, size_t len) {
    if (data == nullptr || len == 0) {
        return;
    }
    
    // Check size limit before appending
    if (partial_line_.size() + len > MAX_LINE_SIZE) {
        throw std::runtime_error("LineBuffer: Line size exceeds maximum limit");
    }
    
    // Append data to buffer
    partial_line_.append(data, len);
}

void LineBuffer::clear() {
    partial_line_.clear();
}

size_t LineBuffer::pending_size() const {
    return partial_line_.size();
}

bool LineBuffer::has_pending() const {
    return !partial_line_.empty();
}

const std::string& LineBuffer::get_partial() const {
    return partial_line_;
}

size_t LineBuffer::get_initial_reserve_size() const {
    return initial_reserve_size_;
}

} // namespace async_process
} // namespace pipe_stream
