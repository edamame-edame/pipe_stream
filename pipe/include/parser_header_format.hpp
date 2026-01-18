#ifndef PIPE_STREAM_PARSER_HEADER_FORMAT_HPP
#define PIPE_STREAM_PARSER_HEADER_FORMAT_HPP

#include "parser.hpp"
#include <map>

namespace pipe_stream {

struct StructFormat {
    char type;
    size_t size;
    
    static size_t get_size(char c);
};

class HeaderFormatParser : public Parser {
public:
    HeaderFormatParser(
        const std::string& struct_format,
        size_t length_field_index,
        const std::vector<std::string>& field_names = {},
        ByteOrder byteorder = ByteOrder::BIG_ENDIAN,
        bool length_includes_header = false,
        size_t max_size = 0,
        OversizeAction oversize_action = OversizeAction::ERROR
    );
    
    void feed(const std::vector<uint8_t>& data) override;
    std::optional<Message> try_extract() override;
    
private:
    std::string struct_format_;
    size_t length_field_index_;
    std::vector<std::string> field_names_;
    ByteOrder byteorder_;
    bool length_includes_header_;
    size_t max_size_;
    OversizeAction oversize_action_;
    
    std::vector<StructFormat> format_items_;
    size_t header_size_;
    
    void parse_format();
    uint64_t read_value(size_t offset, size_t size);
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PARSER_HEADER_FORMAT_HPP
