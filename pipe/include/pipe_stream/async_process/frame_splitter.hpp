#ifndef PIPE_STREAM_ASYNC_PROCESS_FRAME_SPLITTER_HPP
#define PIPE_STREAM_ASYNC_PROCESS_FRAME_SPLITTER_HPP

#include <string>
#include <vector>
#include <cstddef>

namespace pipe_stream {
namespace async_process {

/**
 * @brief Frame structure for fragmented data transmission
 */
struct Frame {
    std::string message_id;  // UUID for message identification
    size_t index;            // Frame index (0-based)
    size_t total;            // Total number of frames
    std::string payload;     // Frame data
    
    Frame() : index(0), total(0) {}
    
    Frame(const std::string& id, size_t idx, size_t tot, const std::string& data)
        : message_id(id), index(idx), total(tot), payload(data) {}
};

/**
 * @brief Splits large data into fixed-size frames
 * 
 * This class handles automatic fragmentation of large messages into
 * multiple frames for transmission over pipes.
 */
class FrameSplitter {
public:
    static constexpr size_t FRAME_SIZE_LIMIT = 64 * 1024;  // 64KB per frame
    
    /**
     * @brief Default constructor
     */
    FrameSplitter();
    
    /**
     * @brief Split data into frames
     * 
     * @param data Data to split
     * @return std::vector<Frame> Vector of frames
     */
    std::vector<Frame> split(const std::string& data);
    
    /**
     * @brief Set custom frame size limit
     * 
     * @param limit New frame size limit in bytes
     */
    void set_frame_size_limit(size_t limit);
    
    /**
     * @brief Get current frame size limit
     * 
     * @return size_t Current frame size limit
     */
    size_t get_frame_size_limit() const;

private:
    /**
     * @brief Generate UUID for message identification
     * 
     * @return std::string UUID string
     */
    std::string generate_uuid();
    
    size_t frame_size_limit_;
};

} // namespace async_process
} // namespace pipe_stream

#endif // PIPE_STREAM_ASYNC_PROCESS_FRAME_SPLITTER_HPP
