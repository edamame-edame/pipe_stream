#ifndef PIPE_STREAM_MESSAGE_HPP
#define PIPE_STREAM_MESSAGE_HPP

#include <vector>
#include <string>
#include <optional>
#include <cstdint>
#include <chrono>

namespace pipe_stream {

struct HeaderField {
    std::string name;
    uint64_t value;
    
    HeaderField(const std::string& n, uint64_t v) : name(n), value(v) {}
};

struct Header {
    std::vector<HeaderField> fields;
    
    void add_field(const std::string& name, uint64_t value) {
        fields.emplace_back(name, value);
    }
    
    std::optional<uint64_t> get_field(const std::string& name) const {
        for (const auto& field : fields) {
            if (field.name == name) {
                return field.value;
            }
        }
        return std::nullopt;
    }
};

struct MessageMeta {
    size_t raw_size;
    size_t payload_size;
    size_t header_size;
    uint64_t sequence_id;
    uint64_t timestamp_ns;
    
    MessageMeta();
    static uint64_t get_current_timestamp_ns();
};

struct Message {
    std::vector<uint8_t> payload;
    std::optional<Header> header;
    MessageMeta meta;
    
    Message() = default;
    explicit Message(const std::vector<uint8_t>& data);
    Message(const std::vector<uint8_t>& data, const Header& hdr, size_t hdr_size);
};

} // namespace pipe_stream

#endif // PIPE_STREAM_MESSAGE_HPP
