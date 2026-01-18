#include "pipe_stream/async_process/process_monitor.hpp"
#include <stdexcept>
#include <sstream>
#include <cstring>

#ifdef _WIN32
#include <windows.h>
#include <psapi.h>
#include <tlhelp32.h>
#pragma comment(lib, "psapi.lib")
#else
#include <unistd.h>
#include <fstream>
#include <sstream>
#include <sys/types.h>
#include <sys/wait.h>
#include <dirent.h>
#endif

namespace pipe_stream {
namespace async_process {

// ============================================================================
// ProcessStats implementation
// ============================================================================

ProcessStats::ProcessStats()
    : cpu_percent(0.0)
    , user_time_ms(0)
    , system_time_ms(0)
    , memory_rss_bytes(0)
    , memory_vms_bytes(0)
    , memory_peak_bytes(0)
    , thread_count(0)
    , io_read_bytes(0)
    , io_write_bytes(0)
    , io_read_count(0)
    , io_write_count(0)
    , timestamp(std::chrono::system_clock::now())
{
}

double ProcessStats::calculate_cpu_usage(const ProcessStats& previous) const {
    // Calculate time delta in milliseconds
    auto time_delta_ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        timestamp - previous.timestamp
    ).count();
    
    if (time_delta_ms <= 0) {
        return 0.0;
    }
    
    // Calculate CPU time delta
    uint64_t cpu_time_delta = (user_time_ms + system_time_ms) - 
                              (previous.user_time_ms + previous.system_time_ms);
    
    // Calculate percentage (cpu_time is already in ms)
    return (static_cast<double>(cpu_time_delta) / time_delta_ms) * 100.0;
}

// ============================================================================
// ProcessMonitor implementation
// ============================================================================

ProcessMonitor::ProcessMonitor(uint64_t pid)
    : pid_(pid)
#ifdef _WIN32
    , process_handle_(nullptr)
    , last_system_time_(0)
    , last_process_time_(0)
#endif
    , has_previous_stats_(false)
{
    if (pid_ == 0) {
#ifdef _WIN32
        pid_ = static_cast<uint64_t>(GetCurrentProcessId());
#else
        pid_ = static_cast<uint64_t>(getpid());
#endif
    }
    
    initialize();
}

ProcessMonitor::~ProcessMonitor() {
    cleanup();
}

ProcessMonitor::ProcessMonitor(ProcessMonitor&& other) noexcept
    : pid_(other.pid_)
#ifdef _WIN32
    , process_handle_(other.process_handle_)
    , last_system_time_(other.last_system_time_)
    , last_process_time_(other.last_process_time_)
#endif
    , last_stats_(std::move(other.last_stats_))
    , has_previous_stats_(other.has_previous_stats_)
{
#ifdef _WIN32
    other.process_handle_ = nullptr;
#endif
    other.pid_ = 0;
}

ProcessMonitor& ProcessMonitor::operator=(ProcessMonitor&& other) noexcept {
    if (this != &other) {
        cleanup();
        
        pid_ = other.pid_;
#ifdef _WIN32
        process_handle_ = other.process_handle_;
        last_system_time_ = other.last_system_time_;
        last_process_time_ = other.last_process_time_;
        other.process_handle_ = nullptr;
#endif
        last_stats_ = std::move(other.last_stats_);
        has_previous_stats_ = other.has_previous_stats_;
        other.pid_ = 0;
    }
    return *this;
}

void ProcessMonitor::initialize() {
#ifdef _WIN32
    // Open process with required permissions
    process_handle_ = OpenProcess(
        PROCESS_QUERY_INFORMATION | PROCESS_VM_READ,
        FALSE,
        static_cast<DWORD>(pid_)
    );
    
    if (process_handle_ == nullptr) {
        DWORD error = GetLastError();
        std::ostringstream oss;
        oss << "Failed to open process " << pid_ << " (error code: " << error << ")";
        throw std::invalid_argument(oss.str());
    }
#else
    // Check if process exists
    std::ostringstream proc_path;
    proc_path << "/proc/" << pid_;
    
    std::ifstream proc_file(proc_path.str() + "/stat");
    if (!proc_file.good()) {
        std::ostringstream oss;
        oss << "Process " << pid_ << " does not exist";
        throw std::invalid_argument(oss.str());
    }
#endif
}

void ProcessMonitor::cleanup() noexcept {
#ifdef _WIN32
    if (process_handle_ != nullptr) {
        CloseHandle(process_handle_);
        process_handle_ = nullptr;
    }
#endif
}

uint64_t ProcessMonitor::get_pid() const noexcept {
    return pid_;
}

bool ProcessMonitor::is_running() const {
#ifdef _WIN32
    if (process_handle_ == nullptr) {
        return false;
    }
    
    DWORD exit_code;
    if (GetExitCodeProcess(process_handle_, &exit_code)) {
        return exit_code == STILL_ACTIVE;
    }
    return false;
#else
    // Check if /proc/[pid] exists
    std::ostringstream proc_path;
    proc_path << "/proc/" << pid_;
    
    std::ifstream proc_file(proc_path.str() + "/stat");
    return proc_file.good();
#endif
}

bool ProcessMonitor::get_exit_code(int& exit_code) const {
#ifdef _WIN32
    if (process_handle_ == nullptr) {
        return false;
    }
    
    DWORD code;
    if (GetExitCodeProcess(process_handle_, &code)) {
        if (code != STILL_ACTIVE) {
            exit_code = static_cast<int>(code);
            return true;
        }
    }
    return false;
#else
    // On Linux, we can't retrieve exit code without waitpid
    // which consumes the exit status. Return false.
    return false;
#endif
}

ProcessStats ProcessMonitor::get_stats() {
    ProcessStats stats;
    stats.timestamp = std::chrono::system_clock::now();
    
    get_cpu_stats(stats);
    get_memory_stats(stats);
    get_thread_stats(stats);
    get_io_stats(stats);
    
    // Calculate CPU percentage if we have previous stats
    if (has_previous_stats_) {
        stats.cpu_percent = stats.calculate_cpu_usage(last_stats_);
    }
    
    // Save for next calculation
    last_stats_ = stats;
    has_previous_stats_ = true;
    
    return stats;
}

void ProcessMonitor::get_cpu_stats(ProcessStats& stats) {
#ifdef _WIN32
    FILETIME creation_time, exit_time, kernel_time, user_time;
    
    if (GetProcessTimes(process_handle_, &creation_time, &exit_time, 
                        &kernel_time, &user_time)) {
        // Convert FILETIME to milliseconds (FILETIME is in 100-nanosecond intervals)
        uint64_t user_ms = (static_cast<uint64_t>(user_time.dwHighDateTime) << 32 | 
                           user_time.dwLowDateTime) / 10000;
        uint64_t kernel_ms = (static_cast<uint64_t>(kernel_time.dwHighDateTime) << 32 | 
                             kernel_time.dwLowDateTime) / 10000;
        
        stats.user_time_ms = user_ms;
        stats.system_time_ms = kernel_ms;
    }
#else
    // Read from /proc/[pid]/stat
    std::ostringstream proc_path;
    proc_path << "/proc/" << pid_ << "/stat";
    
    std::ifstream stat_file(proc_path.str());
    if (stat_file.good()) {
        std::string line;
        std::getline(stat_file, line);
        
        // Parse stat file (fields 14 and 15 are utime and stime in clock ticks)
        std::istringstream iss(line);
        std::string token;
        int field = 0;
        uint64_t utime = 0, stime = 0;
        
        while (iss >> token && field < 15) {
            field++;
            if (field == 14) {
                utime = std::stoull(token);
            } else if (field == 15) {
                stime = std::stoull(token);
            }
        }
        
        // Convert clock ticks to milliseconds
        long clock_ticks = sysconf(_SC_CLK_TCK);
        stats.user_time_ms = (utime * 1000) / clock_ticks;
        stats.system_time_ms = (stime * 1000) / clock_ticks;
    }
#endif
}

void ProcessMonitor::get_memory_stats(ProcessStats& stats) {
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS_EX pmc;
    if (GetProcessMemoryInfo(process_handle_, 
                            reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&pmc), 
                            sizeof(pmc))) {
        stats.memory_rss_bytes = pmc.WorkingSetSize;
        stats.memory_vms_bytes = pmc.PrivateUsage;
        stats.memory_peak_bytes = pmc.PeakWorkingSetSize;
    }
#else
    // Read from /proc/[pid]/status
    std::ostringstream proc_path;
    proc_path << "/proc/" << pid_ << "/status";
    
    std::ifstream status_file(proc_path.str());
    if (status_file.good()) {
        std::string line;
        while (std::getline(status_file, line)) {
            if (line.find("VmRSS:") == 0) {
                // Format: "VmRSS:    1234 kB"
                std::istringstream iss(line.substr(6));
                uint64_t kb;
                iss >> kb;
                stats.memory_rss_bytes = kb * 1024;
            } else if (line.find("VmSize:") == 0) {
                std::istringstream iss(line.substr(7));
                uint64_t kb;
                iss >> kb;
                stats.memory_vms_bytes = kb * 1024;
            } else if (line.find("VmPeak:") == 0) {
                std::istringstream iss(line.substr(7));
                uint64_t kb;
                iss >> kb;
                stats.memory_peak_bytes = kb * 1024;
            }
        }
    }
#endif
}

void ProcessMonitor::get_thread_stats(ProcessStats& stats) {
#ifdef _WIN32
    // Use Thread32First/Thread32Next to count threads
    HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (snapshot != INVALID_HANDLE_VALUE) {
        THREADENTRY32 te;
        te.dwSize = sizeof(THREADENTRY32);
        
        uint32_t count = 0;
        if (Thread32First(snapshot, &te)) {
            do {
                if (te.th32OwnerProcessID == static_cast<DWORD>(pid_)) {
                    count++;
                }
            } while (Thread32Next(snapshot, &te));
        }
        
        stats.thread_count = count;
        CloseHandle(snapshot);
    }
#else
    // Count threads in /proc/[pid]/task/
    std::ostringstream task_path;
    task_path << "/proc/" << pid_ << "/task";
    
    DIR* dir = opendir(task_path.str().c_str());
    if (dir != nullptr) {
        uint32_t count = 0;
        struct dirent* entry;
        
        while ((entry = readdir(dir)) != nullptr) {
            // Skip . and ..
            if (entry->d_name[0] != '.') {
                count++;
            }
        }
        
        stats.thread_count = count;
        closedir(dir);
    }
#endif
}

void ProcessMonitor::get_io_stats(ProcessStats& stats) {
#ifdef _WIN32
    IO_COUNTERS io;
    if (GetProcessIoCounters(process_handle_, &io)) {
        stats.io_read_bytes = io.ReadTransferCount;
        stats.io_write_bytes = io.WriteTransferCount;
        stats.io_read_count = io.ReadOperationCount;
        stats.io_write_count = io.WriteOperationCount;
    }
#else
    // Read from /proc/[pid]/io
    std::ostringstream proc_path;
    proc_path << "/proc/" << pid_ << "/io";
    
    std::ifstream io_file(proc_path.str());
    if (io_file.good()) {
        std::string line;
        while (std::getline(io_file, line)) {
            if (line.find("read_bytes:") == 0) {
                std::istringstream iss(line.substr(11));
                iss >> stats.io_read_bytes;
            } else if (line.find("write_bytes:") == 0) {
                std::istringstream iss(line.substr(12));
                iss >> stats.io_write_bytes;
            } else if (line.find("syscr:") == 0) {
                std::istringstream iss(line.substr(6));
                iss >> stats.io_read_count;
            } else if (line.find("syscw:") == 0) {
                std::istringstream iss(line.substr(6));
                iss >> stats.io_write_count;
            }
        }
    }
#endif
}

} // namespace async_process
} // namespace pipe_stream
