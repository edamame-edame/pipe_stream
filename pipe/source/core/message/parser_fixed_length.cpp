#include "parser_fixed_length.hpp"

namespace pipe_stream {

FixedLengthParser::FixedLengthParser(
    size_t message_size,
    bool allow_partial_at_eof
) : message_size_(message_size),
    allow_partial_at_eof_(allow_partial_at_eof),
    eof_signaled_(false) {
    if (message_size_ == 0) {
        throw std::invalid_argument("message_size must be > 0");
    }
}

void FixedLengthParser::feed(const std::vector<uint8_t>& data) {
    if (data.empty() && !eof_signaled_) {
        eof_signaled_ = true;
        return;
    }
    buffer_.insert(buffer_.end(), data.begin(), data.end());
}

std::optional<Message> FixedLengthParser::try_extract() {
    if (buffer_.size() >= message_size_) {
        std::vector<uint8_t> payload(
            buffer_.begin(),
            buffer_.begin() + message_size_
        );
        buffer_.erase(buffer_.begin(), buffer_.begin() + message_size_);
        
        Message msg(payload);
        msg.meta.sequence_id = next_sequence_id();
        return msg;
    }
    
    if (eof_signaled_ && allow_partial_at_eof_ && !buffer_.empty()) {
        std::vector<uint8_t> payload(buffer_.begin(), buffer_.end());
        buffer_.clear();
        
        Message msg(payload);
        msg.meta.sequence_id = next_sequence_id();
        return msg;
    }
    
    return std::nullopt;
}

void FixedLengthParser::clear() {
    Parser::clear();
    eof_signaled_ = false;
}

} // namespace pipe_stream
