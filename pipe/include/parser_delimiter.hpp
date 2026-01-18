#ifndef PIPE_STREAM_PARSER_DELIMITER_HPP
#define PIPE_STREAM_PARSER_DELIMITER_HPP

#include "parser.hpp"

namespace pipe_stream {

class DelimiterParser : public Parser {
public:
    DelimiterParser(
        const std::vector<uint8_t>& delimiter,
        bool include_delimiter = false,
        bool strip_delimiter = false,
        size_t max_size = 0,
        OversizeAction oversize_action = OversizeAction::ERROR
    );
    
    void feed(const std::vector<uint8_t>& data) override;
    std::optional<Message> try_extract() override;
    
private:
    std::vector<uint8_t> delimiter_;
    bool include_delimiter_;
    bool strip_delimiter_;
    size_t max_size_;
    OversizeAction oversize_action_;
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PARSER_DELIMITER_HPP
