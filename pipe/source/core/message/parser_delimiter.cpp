#include "parser_delimiter.hpp"
#include <algorithm>

namespace pipe_stream {

DelimiterParser::DelimiterParser(
    const std::vector<uint8_t>& delimiter,
    bool include_delimiter,
    bool strip_delimiter,
    size_t max_size,
    OversizeAction oversize_action
) : delimiter_(delimiter),
    include_delimiter_(include_delimiter),
    strip_delimiter_(strip_delimiter),
    max_size_(max_size),
    oversize_action_(oversize_action) {
    if (delimiter_.empty()) {
        throw std::invalid_argument("delimiter cannot be empty");
    }
}

void DelimiterParser::feed(const std::vector<uint8_t>& data) {
    buffer_.insert(buffer_.end(), data.begin(), data.end());
}

std::optional<Message> DelimiterParser::try_extract() {
    if (buffer_.empty()) {
        return std::nullopt;
    }
    
    auto it = std::search(
        buffer_.begin(), buffer_.end(),
        delimiter_.begin(), delimiter_.end()
    );
    
    if (it == buffer_.end()) {
        if (max_size_ > 0 && buffer_.size() > max_size_) {
            if (check_oversize(buffer_.size(), max_size_, oversize_action_)) {
                buffer_.clear();
                return std::nullopt;
            }
        }
        return std::nullopt;
    }
    
    size_t msg_end = std::distance(buffer_.begin(), it);
    
    std::vector<uint8_t> payload;
    if (include_delimiter_) {
        payload.assign(buffer_.begin(), it + delimiter_.size());
    } else if (strip_delimiter_) {
        payload.assign(buffer_.begin(), it);
    } else {
        payload.assign(buffer_.begin(), it);
    }
    
    if (check_oversize(payload.size(), max_size_, oversize_action_)) {
        buffer_.erase(buffer_.begin(), it + delimiter_.size());
        return std::nullopt;
    }
    
    if (max_size_ > 0 && payload.size() > max_size_) {
        payload.resize(max_size_);
    }
    
    buffer_.erase(buffer_.begin(), it + delimiter_.size());
    
    Message msg(payload);
    msg.meta.sequence_id = next_sequence_id();
    return msg;
}

} // namespace pipe_stream
