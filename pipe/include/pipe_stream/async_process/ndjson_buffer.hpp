#ifndef PIPE_STREAM_ASYNC_PROCESS_NDJSON_BUFFER_HPP
#define PIPE_STREAM_ASYNC_PROCESS_NDJSON_BUFFER_HPP

#include <string>
#include <optional>
#include <cstddef>

namespace pipe_stream {
namespace async_process {

/**
 * @brief Line-based buffer for NDJSON (Newline Delimited JSON) processing
 * 
 * This class provides efficient line buffering for reading NDJSON data.
 * It accumulates incoming bytes and extracts complete lines when newline
 * characters are encountered.
 */
class LineBuffer {
public:
    /**
     * @brief Default constructor with configurable initial reserve size
     * 
     * @param initial_reserve_size Initial buffer size to reserve (default: 4KB)
     * @throws std::invalid_argument if size is out of valid range
     */
    explicit LineBuffer(size_t initial_reserve_size = DEFAULT_RESERVE_SIZE);

    /**
     * @brief Destructor
     */
    ~LineBuffer();

    /**
     * @brief Read one complete line from buffer
     * 
     * @return std::optional<std::string> Complete line without newline, or nullopt if no line available
     */
    std::optional<std::string> read_line();

    /**
     * @brief Feed data into the buffer
     * 
     * @param data Pointer to data bytes
     * @param len Length of data in bytes
     */
    void feed(const char* data, size_t len);

    /**
     * @brief Clear the internal buffer
     */
    void clear();

    /**
     * @brief Get the size of pending data (not yet a complete line)
     * 
     * @return size_t Number of bytes in partial line
     */
    size_t pending_size() const;

    /**
     * @brief Check if buffer has pending data
     * 
     * @return bool True if there is data waiting for a newline
     */
    bool has_pending() const;

    /**
     * @brief Get the partial line data (mainly for debugging)
     * 
     * @return const std::string& Reference to partial line buffer
     */
    const std::string& get_partial() const;
    
    /**
     * @brief Get the initial reserve size
     * 
     * @return size_t Initial reserve size in bytes
     */
    size_t get_initial_reserve_size() const;

private:
    std::string partial_line_;
    size_t initial_reserve_size_;
    
    // Size constraints to prevent pipe blocking and memory issues
    static constexpr size_t MIN_RESERVE_SIZE = 1024;           // 1KB minimum
    static constexpr size_t MAX_RESERVE_SIZE = 64 * 1024;      // 64KB maximum (typical pipe buffer size)
    static constexpr size_t DEFAULT_RESERVE_SIZE = 4 * 1024;   // 4KB default
    static constexpr size_t MAX_LINE_SIZE = 1024 * 1024;       // 1MB max line size
};

} // namespace async_process
} // namespace pipe_stream

#endif // PIPE_STREAM_ASYNC_PROCESS_NDJSON_BUFFER_HPP
