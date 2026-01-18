#ifndef PIPE_STREAM_PARSER_HPP
#define PIPE_STREAM_PARSER_HPP

#include "message.hpp"
#include <vector>
#include <optional>
#include <string>
#include <cstdint>
#include <stdexcept>

namespace pipe_stream {

/**
 * @brief Oversize action for messages exceeding max_size
 */
enum class OversizeAction {
    ERROR,      /** Throw exception */
    DROP,       /** Drop the message */
    TRUNCATE    /** Truncate to max_size */
};

/**
 * @brief Abstract parser base class
 */
class Parser {
public:
    virtual ~Parser() = default;
    
    virtual void feed(const std::vector<uint8_t>& data) = 0;
    virtual std::optional<Message> try_extract() = 0;
    virtual void clear();
    
    size_t buffer_size() const { return buffer_.size(); }
    
protected:
    std::vector<uint8_t> buffer_;
    uint64_t sequence_id_ = 0;
    
    bool check_oversize(size_t size, size_t max_size, OversizeAction action);
    uint64_t next_sequence_id() { return sequence_id_++; }
};

/**
 * @brief Garbage action for data before start delimiter
 */
enum class GarbageAction {
    ERROR,      /** Throw exception */
    DROP,       /** Drop garbage data */
    CALLBACK    /** Pass garbage to callback */
};

/**
 * @brief Byte order for multi-byte integers
 */
enum class ByteOrder {
    BIG_ENDIAN,
    LITTLE_ENDIAN
};

} // namespace pipe_stream

#endif // PIPE_STREAM_PARSER_HPP