#ifndef PIPE_STREAM_ASYNC_PROCESS_STREAM_MERGER_HPP
#define PIPE_STREAM_ASYNC_PROCESS_STREAM_MERGER_HPP

#include <string>
#include <queue>
#include <optional>
#include <mutex>
#include <chrono>

namespace pipe_stream {
namespace async_process {

/**
 * @brief Stream event with channel identification and timestamp
 */
struct StreamEvent {
    enum Channel {
        STDOUT = 0,
        STDERR = 1
    };
    
    Channel channel;
    double timestamp;
    std::string data;
    
    StreamEvent() : channel(STDOUT), timestamp(0.0) {}
    
    StreamEvent(Channel ch, double ts, const std::string& d)
        : channel(ch), timestamp(ts), data(d) {}
    
    /**
     * @brief Compare events by timestamp for priority queue
     */
    bool operator<(const StreamEvent& other) const {
        // Reverse comparison for min-heap (earliest timestamp first)
        return timestamp > other.timestamp;
    }
    
    /**
     * @brief Get channel name as string
     */
    const char* channel_name() const {
        return channel == STDOUT ? "stdout" : "stderr";
    }
};

/**
 * @brief Merges stdout and stderr streams with timestamp ordering
 * 
 * This class provides thread-safe event queuing and retrieval,
 * ensuring events are returned in timestamp order.
 */
class StreamMerger {
public:
    /**
     * @brief Default constructor
     */
    StreamMerger();
    
    /**
     * @brief Destructor
     */
    ~StreamMerger();
    
    /**
     * @brief Push an event into the merger (thread-safe)
     * 
     * @param event Event to add
     */
    void push(const StreamEvent& event);
    
    /**
     * @brief Pop the earliest event (thread-safe)
     * 
     * @return std::optional<StreamEvent> Earliest event if available
     */
    std::optional<StreamEvent> pop();
    
    /**
     * @brief Get number of pending events (thread-safe)
     * 
     * @return size_t Number of events in queue
     */
    size_t size() const;
    
    /**
     * @brief Check if queue is empty (thread-safe)
     * 
     * @return bool True if no events pending
     */
    bool empty() const;
    
    /**
     * @brief Clear all pending events (thread-safe)
     */
    void clear();
    
    /**
     * @brief Get current high-precision timestamp
     * 
     * @return double Timestamp in seconds since epoch
     */
    static double get_timestamp();

private:
    std::priority_queue<StreamEvent> queue_;
    mutable std::mutex mutex_;
};

} // namespace async_process
} // namespace pipe_stream

#endif // PIPE_STREAM_ASYNC_PROCESS_STREAM_MERGER_HPP
