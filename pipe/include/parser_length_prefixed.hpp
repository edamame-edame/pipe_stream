#ifndef PIPE_STREAM_PARSER_LENGTH_PREFIXED_HPP
#define PIPE_STREAM_PARSER_LENGTH_PREFIXED_HPP

#include "parser.hpp"

namespace pipe_stream {

class LengthPrefixedParser : public Parser {
public:
    LengthPrefixedParser(
        size_t length_field_size,
        ByteOrder byteorder = ByteOrder::BIG_ENDIAN,
        bool length_includes_header = false,
        size_t max_size = 0,
        OversizeAction oversize_action = OversizeAction::ERROR
    );
    
    void feed(const std::vector<uint8_t>& data) override;
    std::optional<Message> try_extract() override;
    
private:
    size_t length_field_size_;
    ByteOrder byteorder_;
    bool length_includes_header_;
    size_t max_size_;
    OversizeAction oversize_action_;
    
    uint64_t read_length();
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PARSER_LENGTH_PREFIXED_HPP
