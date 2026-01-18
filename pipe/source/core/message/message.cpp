#include "message.hpp"

namespace pipe_stream {

MessageMeta::MessageMeta() 
    : raw_size(0), payload_size(0), header_size(0), 
      sequence_id(0), timestamp_ns(0) {}

uint64_t MessageMeta::get_current_timestamp_ns() {
    auto now = std::chrono::high_resolution_clock::now();
    auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
        now.time_since_epoch()
    );
    return static_cast<uint64_t>(ns.count());
}

Message::Message(const std::vector<uint8_t>& data) 
    : payload(data) {
    meta.payload_size = data.size();
    meta.raw_size = data.size();
    meta.timestamp_ns = MessageMeta::get_current_timestamp_ns();
}

Message::Message(const std::vector<uint8_t>& data, const Header& hdr, size_t hdr_size) 
    : payload(data), header(hdr) {
    meta.payload_size = data.size();
    meta.header_size = hdr_size;
    meta.raw_size = data.size() + hdr_size;
    meta.timestamp_ns = MessageMeta::get_current_timestamp_ns();
}

} // namespace pipe_stream
