#include "pipe_stream/async_process/frame_assembler.hpp"
#include <algorithm>
#include <stdexcept>

namespace pipe_stream {
namespace async_process {

FrameAssembler::FrameAssembler() = default;

FrameAssembler::~FrameAssembler() = default;

double FrameAssembler::get_current_time() const {
    auto now = std::chrono::steady_clock::now();
    auto duration = now.time_since_epoch();
    return std::chrono::duration<double>(duration).count();
}

std::string FrameAssembler::FrameBuffer::assemble() const {
    if (!is_complete()) {
        throw std::runtime_error("FrameBuffer: Cannot assemble incomplete message");
    }
    
    std::string result;
    size_t total_size = 0;
    
    // Calculate total size
    for (const auto& pair : frames) {
        total_size += pair.second.size();
    }
    
    result.reserve(total_size);
    
    // Assemble in order
    for (size_t i = 0; i < total; ++i) {
        auto it = frames.find(i);
        if (it == frames.end()) {
            throw std::runtime_error("FrameBuffer: Missing frame in assembly");
        }
        result.append(it->second);
    }
    
    return result;
}

bool FrameAssembler::add_frame(const Frame& frame) {
    if (frame.message_id.empty()) {
        return false;
    }
    
    if (frame.total == 0) {
        return false;
    }
    
    if (frame.index >= frame.total) {
        return false;
    }
    
    // Get or create frame buffer
    auto& buffer = pending_messages_[frame.message_id];
    
    // Initialize if first frame
    if (buffer.total == 0) {
        buffer.total = frame.total;
        buffer.first_received = get_current_time();
    }
    else {
        // Validate consistency
        if (buffer.total != frame.total) {
            // Total mismatch - invalid frame
            return false;
        }
    }
    
    // Check for duplicate
    if (buffer.frames.count(frame.index) > 0) {
        // Duplicate frame - ignore but return true
        return true;
    }
    
    // Store frame payload
    buffer.frames[frame.index] = frame.payload;
    
    return true;
}

std::optional<std::string> FrameAssembler::try_assemble(const std::string& message_id) {
    auto it = pending_messages_.find(message_id);
    
    if (it == pending_messages_.end()) {
        return std::nullopt;
    }
    
    if (!it->second.is_complete()) {
        return std::nullopt;
    }
    
    try {
        std::string result = it->second.assemble();
        pending_messages_.erase(it);
        return result;
    }
    catch (const std::exception&) {
        // Assembly failed - remove corrupted entry
        pending_messages_.erase(it);
        return std::nullopt;
    }
}

bool FrameAssembler::is_complete(const std::string& message_id) const {
    auto it = pending_messages_.find(message_id);
    
    if (it == pending_messages_.end()) {
        return false;
    }
    
    return it->second.is_complete();
}

size_t FrameAssembler::cleanup_timeout(double timeout_seconds) {
    double current_time = get_current_time();
    size_t cleaned = 0;
    
    auto it = pending_messages_.begin();
    while (it != pending_messages_.end()) {
        double elapsed = current_time - it->second.first_received;
        
        if (elapsed > timeout_seconds) {
            it = pending_messages_.erase(it);
            ++cleaned;
        }
        else {
            ++it;
        }
    }
    
    return cleaned;
}

size_t FrameAssembler::pending_count() const {
    return pending_messages_.size();
}

void FrameAssembler::clear() {
    pending_messages_.clear();
}

} // namespace async_process
} // namespace pipe_stream
