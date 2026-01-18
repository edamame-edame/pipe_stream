#include "parser_header_format.hpp"

namespace pipe_stream {

size_t StructFormat::get_size(char c) {
    switch (c) {
        case 'B': return 1;  // unsigned char
        case 'H': return 2;  // unsigned short
        case 'I': return 4;  // unsigned int
        case 'Q': return 8;  // unsigned long long
        case 'b': return 1;  // signed char
        case 'h': return 2;  // signed short
        case 'i': return 4;  // signed int
        case 'q': return 8;  // signed long long
        default: throw std::invalid_argument("Unsupported format character");
    }
}

HeaderFormatParser::HeaderFormatParser(
    const std::string& struct_format,
    size_t length_field_index,
    const std::vector<std::string>& field_names,
    ByteOrder byteorder,
    bool length_includes_header,
    size_t max_size,
    OversizeAction oversize_action
) : struct_format_(struct_format),
    length_field_index_(length_field_index),
    field_names_(field_names),
    byteorder_(byteorder),
    length_includes_header_(length_includes_header),
    max_size_(max_size),
    oversize_action_(oversize_action),
    header_size_(0) {
    
    parse_format();
    
    if (length_field_index_ >= format_items_.size()) {
        throw std::invalid_argument("length_field_index out of range");
    }
}

void HeaderFormatParser::feed(const std::vector<uint8_t>& data) {
    buffer_.insert(buffer_.end(), data.begin(), data.end());
}

std::optional<Message> HeaderFormatParser::try_extract() {
    if (buffer_.size() < header_size_) {
        return std::nullopt;
    }
    
    Header header;
    size_t offset = 0;
    uint64_t payload_length = 0;
    
    for (size_t i = 0; i < format_items_.size(); ++i) {
        uint64_t value = read_value(offset, format_items_[i].size);
        
        if (i == length_field_index_) {
            payload_length = value;
        }
        
        std::string field_name = (i < field_names_.size()) ? 
            field_names_[i] : ("field_" + std::to_string(i));
        header.add_field(field_name, value);
        
        offset += format_items_[i].size;
    }
    
    size_t total_size = length_includes_header_ ? 
        payload_length : (header_size_ + payload_length);
    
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
        buffer_.begin() + header_size_,
        buffer_.begin() + header_size_ + actual_payload_length
    );
    
    buffer_.erase(buffer_.begin(), buffer_.begin() + total_size);
    
    Message msg(payload, header, header_size_);
    msg.meta.sequence_id = next_sequence_id();
    return msg;
}

void HeaderFormatParser::parse_format() {
    header_size_ = 0;
    for (char c : struct_format_) {
        if (c == '<' || c == '>' || c == '!' || c == '=' || c == '@') {
            continue;
        }
        try {
            size_t size = StructFormat::get_size(c);
            format_items_.push_back({c, size});
            header_size_ += size;
        } catch (...) {
        }
    }
}

uint64_t HeaderFormatParser::read_value(size_t offset, size_t size) {
    uint64_t value = 0;
    
    if (byteorder_ == ByteOrder::BIG_ENDIAN) {
        for (size_t i = 0; i < size; ++i) {
            value = (value << 8) | buffer_[offset + i];
        }
    } else {
        for (size_t i = 0; i < size; ++i) {
            value |= static_cast<uint64_t>(buffer_[offset + i]) << (i * 8);
        }
    }
    
    return value;
}

} // namespace pipe_stream
