#include "pipe_stream/async_process/frame_splitter.hpp"
#include <random>
#include <sstream>
#include <iomanip>
#include <chrono>
#include <stdexcept>

namespace pipe_stream {
namespace async_process {

FrameSplitter::FrameSplitter() 
    : frame_size_limit_(FRAME_SIZE_LIMIT) {
}

std::string FrameSplitter::generate_uuid() {
    // Simple UUID generation using random numbers and timestamp
    // Format: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
    
    static std::random_device rd;
    static std::mt19937_64 gen(rd());
    static std::uniform_int_distribution<uint64_t> dis;
    
    auto now = std::chrono::system_clock::now();
    auto timestamp = std::chrono::system_clock::to_time_t(now);
    
    uint64_t part1 = dis(gen);
    uint64_t part2 = dis(gen);
    uint64_t part3 = static_cast<uint64_t>(timestamp);
    
    std::ostringstream oss;
    oss << std::hex << std::setfill('0')
        << std::setw(8) << (part1 & 0xFFFFFFFF) << "-"
        << std::setw(4) << ((part1 >> 32) & 0xFFFF) << "-"
        << std::setw(4) << ((part2 >> 48) & 0xFFFF) << "-"
        << std::setw(4) << ((part2 >> 32) & 0xFFFF) << "-"
        << std::setw(8) << (part3 & 0xFFFFFFFF)
        << std::setw(4) << ((part2 >> 16) & 0xFFFF);
    
    return oss.str();
}

std::vector<Frame> FrameSplitter::split(const std::string& data) {
    std::vector<Frame> frames;
    
    if (data.empty()) {
        return frames;
    }
    
    // Check if splitting is needed
    if (data.size() <= frame_size_limit_) {
        // Single frame
        std::string message_id = generate_uuid();
        frames.emplace_back(message_id, 0, 1, data);
        return frames;
    }
    
    // Calculate number of frames needed
    size_t total_frames = (data.size() + frame_size_limit_ - 1) / frame_size_limit_;
    
    if (total_frames == 0) {
        throw std::runtime_error("FrameSplitter: Invalid total_frames calculation");
    }
    
    // Generate message ID for all frames
    std::string message_id = generate_uuid();
    
    // Split data into frames
    size_t offset = 0;
    for (size_t i = 0; i < total_frames; ++i) {
        size_t chunk_size = std::min(frame_size_limit_, data.size() - offset);
        std::string payload = data.substr(offset, chunk_size);
        
        frames.emplace_back(message_id, i, total_frames, payload);
        offset += chunk_size;
    }
    
    return frames;
}

void FrameSplitter::set_frame_size_limit(size_t limit) {
    if (limit == 0) {
        throw std::invalid_argument("Frame size limit must be greater than 0");
    }
    frame_size_limit_ = limit;
}

size_t FrameSplitter::get_frame_size_limit() const {
    return frame_size_limit_;
}

} // namespace async_process
} // namespace pipe_stream
