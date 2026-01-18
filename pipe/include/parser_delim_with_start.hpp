#ifndef PIPE_STREAM_PARSER_DELIM_WITH_START_HPP
#define PIPE_STREAM_PARSER_DELIM_WITH_START_HPP

#include "parser.hpp"

namespace pipe_stream {

class DelimWithStartParser : public Parser {
public:
    DelimWithStartParser(
        const std::vector<uint8_t>& start_code,
        const std::vector<uint8_t>& end_delimiter,
        bool include_start = true,
        bool include_end = true,
        GarbageAction garbage_action = GarbageAction::DROP,
        size_t max_size = 0,
        OversizeAction oversize_action = OversizeAction::ERROR
    );
    
    void feed(const std::vector<uint8_t>& data) override;
    std::optional<Message> try_extract() override;
    void clear() override;
    
private:
    std::vector<uint8_t> start_code_;
    std::vector<uint8_t> end_delimiter_;
    bool include_start_;
    bool include_end_;
    GarbageAction garbage_action_;
    size_t max_size_;
    OversizeAction oversize_action_;
    bool in_message_;
    size_t message_start_;
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PARSER_DELIM_WITH_START_HPP
