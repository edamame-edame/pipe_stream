#include "parser.hpp"

namespace pipe_stream {

void Parser::clear() {
    buffer_.clear();
    sequence_id_ = 0;
}

bool Parser::check_oversize(size_t size, size_t max_size, OversizeAction action) {
    if (max_size > 0 && size > max_size) {
        switch (action) {
            case OversizeAction::ERROR:
                throw std::runtime_error(
                    "Message size " + std::to_string(size) + 
                    " exceeds max_size " + std::to_string(max_size)
                );
            case OversizeAction::DROP:
                return true;
            case OversizeAction::TRUNCATE:
                return false;
        }
    }
    return false;
}

} // namespace pipe_stream
