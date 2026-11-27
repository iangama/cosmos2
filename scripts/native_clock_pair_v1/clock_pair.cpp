#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>

struct ClockPair {
    std::uint64_t filetime;
    std::uint64_t qpc_before;
    std::uint64_t qpc_after;
    std::uint64_t frequency;
    std::uint64_t abi;
};

extern "C" __declspec(dllexport) int __cdecl c2_clock_pair(ClockPair* output) {
    if (!output) {
        return 0;
    }
    LARGE_INTEGER frequency{}, before{}, after{};
    FILETIME utc{};
    if (!QueryPerformanceFrequency(&frequency) || !QueryPerformanceCounter(&before)) {
        return 0;
    }
    GetSystemTimePreciseAsFileTime(&utc);
    if (!QueryPerformanceCounter(&after) || frequency.QuadPart <= 0 ||
        before.QuadPart < 0 || after.QuadPart < before.QuadPart) {
        return 0;
    }
    *output = ClockPair{
        (static_cast<std::uint64_t>(utc.dwHighDateTime) << 32) | utc.dwLowDateTime,
        static_cast<std::uint64_t>(before.QuadPart),
        static_cast<std::uint64_t>(after.QuadPart),
        static_cast<std::uint64_t>(frequency.QuadPart), 1
    };
    return 1;
}
