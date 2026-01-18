#ifndef PIPE_STREAM_ASYNC_PROCESS_PROCESS_MONITOR_HPP
#define PIPE_STREAM_ASYNC_PROCESS_PROCESS_MONITOR_HPP

#include <cstdint>
#include <string>
#include <chrono>

#ifdef _WIN32
#include <windows.h>
#include <psapi.h>
#else
#include <sys/types.h>
#include <sys/resource.h>
#endif

namespace pipe_stream {
namespace async_process {

/**
 * @brief Process statistics structure
 * 
 * Contains CPU, memory, thread, and I/O statistics for a process
 */
struct ProcessStats {
    // CPU statistics
    double cpu_percent;           // CPU usage percentage (0-100 per core)
    uint64_t user_time_ms;        // User mode CPU time in milliseconds
    uint64_t system_time_ms;      // System mode CPU time in milliseconds
    
    // Memory statistics
    uint64_t memory_rss_bytes;    // Resident Set Size in bytes
    uint64_t memory_vms_bytes;    // Virtual Memory Size in bytes
    uint64_t memory_peak_bytes;   // Peak memory usage in bytes
    
    // Thread statistics
    uint32_t thread_count;        // Number of threads
    
    // I/O statistics
    uint64_t io_read_bytes;       // Bytes read from I/O
    uint64_t io_write_bytes;      // Bytes written to I/O
    uint64_t io_read_count;       // Number of read operations
    uint64_t io_write_count;      // Number of write operations
    
    // Timestamp
    std::chrono::system_clock::time_point timestamp;
    
    /**
     * @brief Default constructor - initializes all fields to zero
     */
    ProcessStats();
    
    /**
     * @brief Calculate CPU usage between two snapshots
     * 
     * @param previous Previous statistics snapshot
     * @return CPU usage percentage (0-100 per core)
     */
    double calculate_cpu_usage(const ProcessStats& previous) const;
};

/**
 * @brief Cross-platform process monitoring class
 * 
 * Provides methods to retrieve process statistics including CPU usage,
 * memory consumption, thread count, and I/O statistics.
 * 
 * Thread-safe: Yes
 * Platform support: Windows, Linux, macOS
 */
class ProcessMonitor {
public:
    /**
     * @brief Construct a process monitor
     * 
     * @param pid Process ID to monitor (0 = current process)
     * @throws std::invalid_argument if process does not exist
     */
    explicit ProcessMonitor(uint64_t pid = 0);
    
    /**
     * @brief Destructor
     */
    ~ProcessMonitor();
    
    // Non-copyable
    ProcessMonitor(const ProcessMonitor&) = delete;
    ProcessMonitor& operator=(const ProcessMonitor&) = delete;
    
    // Movable
    ProcessMonitor(ProcessMonitor&&) noexcept;
    ProcessMonitor& operator=(ProcessMonitor&&) noexcept;
    
    /**
     * @brief Get current process statistics
     * 
     * Retrieves CPU, memory, thread, and I/O statistics for the monitored process.
     * 
     * @return ProcessStats structure with current statistics
     * @throws std::runtime_error if unable to retrieve statistics
     */
    ProcessStats get_stats();
    
    /**
     * @brief Get process ID being monitored
     * 
     * @return Process ID (PID)
     */
    uint64_t get_pid() const noexcept;
    
    /**
     * @brief Check if process is still running
     * 
     * @return true if process exists and is running
     */
    bool is_running() const;
    
    /**
     * @brief Get process exit code
     * 
     * @param exit_code Output parameter for exit code
     * @return true if process has exited and exit code is available
     */
    bool get_exit_code(int& exit_code) const;

private:
    uint64_t pid_;
    
#ifdef _WIN32
    HANDLE process_handle_;
    uint64_t last_system_time_;
    uint64_t last_process_time_;
#else
    // Linux/macOS: PID is sufficient, no handle needed
#endif
    
    ProcessStats last_stats_;
    bool has_previous_stats_;
    
    /**
     * @brief Initialize platform-specific resources
     * 
     * @throws std::runtime_error if initialization fails
     */
    void initialize();
    
    /**
     * @brief Cleanup platform-specific resources
     */
    void cleanup() noexcept;
    
    /**
     * @brief Get CPU statistics
     * 
     * @param stats Output structure for CPU statistics
     */
    void get_cpu_stats(ProcessStats& stats);
    
    /**
     * @brief Get memory statistics
     * 
     * @param stats Output structure for memory statistics
     */
    void get_memory_stats(ProcessStats& stats);
    
    /**
     * @brief Get thread statistics
     * 
     * @param stats Output structure for thread statistics
     */
    void get_thread_stats(ProcessStats& stats);
    
    /**
     * @brief Get I/O statistics
     * 
     * @param stats Output structure for I/O statistics
     */
    void get_io_stats(ProcessStats& stats);
};

} // namespace async_process
} // namespace pipe_stream

#endif // PIPE_STREAM_ASYNC_PROCESS_PROCESS_MONITOR_HPP
