#ifndef PIPE_STREAM_ASYNC_PROCESS_FRAME_ASSEMBLER_HPP
#define PIPE_STREAM_ASYNC_PROCESS_FRAME_ASSEMBLER_HPP

#include "pipe_stream/async_process/frame_splitter.hpp"
#include <unordered_map>
#include <map>
#include <optional>
#include <chrono>

namespace pipe_stream {
namespace async_process {

/**
 * @brief Assembles fragmented frames back into complete messages
 * 
 * This class manages the reconstruction of messages from multiple frames,
 * handling out-of-order arrival and detecting missing frames.
 */
class FrameAssembler {
public:
    /**
     * @brief Default constructor
     */
    FrameAssembler();
    
    /**
     * @brief Destructor
     */
    ~FrameAssembler();
    
    /**
     * @brief Add a frame to the assembler
     * 
     * @param frame Frame to add
     * @return bool True if frame was added successfully
     */
    bool add_frame(const Frame& frame);
    
    /**
     * @brief Try to assemble complete message
     * 
     * @param message_id Message ID to assemble
     * @return std::optional<std::string> Complete message if available, nullopt otherwise
     */
    std::optional<std::string> try_assemble(const std::string& message_id);
    
    /**
     * @brief Check if message is complete
     * 
     * @param message_id Message ID to check
     * @return bool True if all frames received
     */
    bool is_complete(const std::string& message_id) const;
    
    /**
     * @brief Clean up timed-out incomplete messages
     * 
     * @param timeout_seconds Timeout in seconds
     * @return size_t Number of messages cleaned up
     */
    size_t cleanup_timeout(double timeout_seconds);
    
    /**
     * @brief Get number of pending messages
     * 
     * @return size_t Number of incomplete messages
     */
    size_t pending_count() const;
    
    /**
     * @brief Clear all pending messages
     */
    void clear();

private:
    /**
     * @brief Internal buffer for storing frames of a message
     */
    struct FrameBuffer {
        std::map<size_t, std::string> frames;  // index -> payload
        size_t total;
        double first_received;  // timestamp of first frame
        
        FrameBuffer() : total(0), first_received(0.0) {}
        
        bool is_complete() const {
            return frames.size() == total && total > 0;
        }
        
        std::string assemble() const;
    };
    
    std::unordered_map<std::string, FrameBuffer> pending_messages_;
    
    /**
     * @brief Get current timestamp
     * 
     * @return double Timestamp in seconds
     */
    double get_current_time() const;
};

} // namespace async_process
} // namespace pipe_stream

#endif // PIPE_STREAM_ASYNC_PROCESS_FRAME_ASSEMBLER_HPP
