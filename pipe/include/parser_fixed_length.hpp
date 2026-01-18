#ifndef PIPE_STREAM_PARSER_FIXED_LENGTH_HPP
#define PIPE_STREAM_PARSER_FIXED_LENGTH_HPP

#include "parser.hpp"

namespace pipe_stream {

class FixedLengthParser : public Parser {
public:
    FixedLengthParser(size_t message_size, bool allow_partial_at_eof = false);
    
    void feed(const std::vector<uint8_t>& data) override;
    std::optional<Message> try_extract() override;
    void clear() override;
    
    void signal_eof() { eof_signaled_ = true; }
    
private:
    size_t message_size_;
    bool allow_partial_at_eof_;
    bool eof_signaled_;
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PARSER_FIXED_LENGTH_HPP
