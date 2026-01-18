#include "parser_delim_with_start.hpp"
#include <algorithm>

namespace pipe_stream {

DelimWithStartParser::DelimWithStartParser(
    const std::vector<uint8_t>& start_code,
    const std::vector<uint8_t>& end_delimiter,
    bool include_start,
    bool include_end,
    GarbageAction garbage_action,
    size_t max_size,
    OversizeAction oversize_action
) : start_code_(start_code),
    end_delimiter_(end_delimiter),
    include_start_(include_start),
    include_end_(include_end),
    garbage_action_(garbage_action),
    max_size_(max_size),
    oversize_action_(oversize_action),
    in_message_(false),
    message_start_(0) {
    if (start_code_.empty() || end_delimiter_.empty()) {
        throw std::invalid_argument("start_code and end_delimiter cannot be empty");
    }
}

void DelimWithStartParser::feed(const std::vector<uint8_t>& data) {
    buffer_.insert(buffer_.end(), data.begin(), data.end());
}

std::optional<Message> DelimWithStartParser::try_extract() {
    if (buffer_.empty()) {
        return std::nullopt;
    }
    
    if (!in_message_) {
        auto start_it = std::search(
            buffer_.begin(), buffer_.end(),
            start_code_.begin(), start_code_.end()
        );
        
        if (start_it == buffer_.end()) {
            if (garbage_action_ == GarbageAction::ERROR && !buffer_.empty()) {
                throw std::runtime_error("Garbage data before start_code");
            }
            if (buffer_.size() > start_code_.size()) {
                buffer_.erase(buffer_.begin(), buffer_.end() - (start_code_.size() - 1));
            }
            return std::nullopt;
        }
        
        if (start_it != buffer_.begin()) {
            if (garbage_action_ == GarbageAction::ERROR) {
                throw std::runtime_error("Garbage data before start_code");
            }
            buffer_.erase(buffer_.begin(), start_it);
        }
        
        in_message_ = true;
        message_start_ = 0;
    }
    
    auto end_it = std::search(
        buffer_.begin() + start_code_.size(), buffer_.end(),
        end_delimiter_.begin(), end_delimiter_.end()
    );
    
    if (end_it == buffer_.end()) {
        if (max_size_ > 0 && buffer_.size() > max_size_) {
            if (check_oversize(buffer_.size(), max_size_, oversize_action_)) {
                buffer_.clear();
                in_message_ = false;
                return std::nullopt;
            }
        }
        return std::nullopt;
    }
    
    size_t start_pos = include_start_ ? 0 : start_code_.size();
    size_t end_pos = std::distance(buffer_.begin(), end_it) + 
                    (include_end_ ? end_delimiter_.size() : 0);
    
    std::vector<uint8_t> payload(
        buffer_.begin() + start_pos,
        buffer_.begin() + end_pos
    );
    
    if (check_oversize(payload.size(), max_size_, oversize_action_)) {
        buffer_.erase(buffer_.begin(), end_it + end_delimiter_.size());
        in_message_ = false;
        return std::nullopt;
    }
    
    if (max_size_ > 0 && payload.size() > max_size_) {
        payload.resize(max_size_);
    }
    
    buffer_.erase(buffer_.begin(), end_it + end_delimiter_.size());
    in_message_ = false;
    
    Message msg(payload);
    msg.meta.sequence_id = next_sequence_id();
    return msg;
}

void DelimWithStartParser::clear() {
    Parser::clear();
    in_message_ = false;
    message_start_ = 0;
}

} // namespace pipe_stream
