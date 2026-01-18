#include "parser_length_prefixed.hpp"

namespace pipe_stream {

LengthPrefixedParser::LengthPrefixedParser(
    size_t length_field_size,
    ByteOrder byteorder,
    bool length_includes_header,
    size_t max_size,
    OversizeAction oversize_action
) : length_field_size_(length_field_size),
    byteorder_(byteorder),
    length_includes_header_(length_includes_header),
    max_size_(max_size),
    oversize_action_(oversize_action) {
    if (length_field_size_ != 1 && length_field_size_ != 2 && 
        length_field_size_ != 4 && length_field_size_ != 8) {
        throw std::invalid_argument("length_field_size must be 1, 2, 4, or 8");
    }
}

void LengthPrefixedParser::feed(const std::vector<uint8_t>& data) {
    buffer_.insert(buffer_.end(), data.begin(), data.end());
}

std::optional<Message> LengthPrefixedParser::try_extract() {
    if (buffer_.size() < length_field_size_) {
        return std::nullopt;
    }
    
    uint64_t payload_length = read_length();
    
    size_t total_size = length_includes_header_ ? 
        payload_length : (length_field_size_ + payload_length);
    
    if (buffer_.size() < total_size) {
        return std::nullopt;
    }
    
    if (check_oversize(payload_length, max_size_, oversize_action_)) {
        if (buffer_.size() >= total_size) {
            buffer_.erase(buffer_.begin(), buffer_.begin() + total_size);
        } else {
            buffer_.clear();
        }
        return std::nullopt;
    }
    
    size_t actual_payload_length = payload_length;
    if (max_size_ > 0 && payload_length > max_size_) {
        actual_payload_length = max_size_;
    }
    
    std::vector<uint8_t> payload(
        buffer_.begin() + length_field_size_,
        buffer_.begin() + length_field_size_ + actual_payload_length
    );
    
    buffer_.erase(buffer_.begin(), buffer_.begin() + total_size);
    
    Message msg(payload);
    msg.meta.sequence_id = next_sequence_id();
    msg.meta.header_size = length_field_size_;
    msg.meta.raw_size = total_size;
    return msg;
}

uint64_t LengthPrefixedParser::read_length() {
    uint64_t length = 0;
    
    if (byteorder_ == ByteOrder::BIG_ENDIAN) {
        for (size_t i = 0; i < length_field_size_; ++i) {
            length = (length << 8) | buffer_[i];
        }
    } else {
        for (size_t i = 0; i < length_field_size_; ++i) {
            length |= static_cast<uint64_t>(buffer_[i]) << (i * 8);
        }
    }
    
    return length;
}

} // namespace pipe_stream
