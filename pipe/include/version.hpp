#ifndef PIPE_STREAM_VERSION_HPP
#define PIPE_STREAM_VERSION_HPP

#define PIPE_STREAM_VERSION_MAJOR 0
#define PIPE_STREAM_VERSION_MINOR 1
#define PIPE_STREAM_VERSION_PATCH 0

#define PIPE_STREAM_VERSION "0.1.0"

namespace pipe_stream {

struct Version {
    static constexpr int major = PIPE_STREAM_VERSION_MAJOR;
    static constexpr int minor = PIPE_STREAM_VERSION_MINOR;
    static constexpr int patch = PIPE_STREAM_VERSION_PATCH;
    static constexpr const char* string = PIPE_STREAM_VERSION;
};

} // namespace pipe_stream

#endif // PIPE_STREAM_VERSION_HPP
