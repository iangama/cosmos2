// Standalone positive-format probe of the Windows float parser used by the point loader.
// This is not the OpenSpace/Ghoul CSV loader or a renderer test.
#include <array>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>

int main(int argc, char** argv) {
    try {
        if (argc != 3 || std::filesystem::exists(argv[2])) {
            throw std::runtime_error("Require input CSV and a new binary output path");
        }
        std::ifstream input(argv[1], std::ios::binary);
        if (!input) throw std::runtime_error("Input unavailable");
        std::string line;
        if (!std::getline(input, line) || line != "x,y,z,id") {
            throw std::runtime_error("Unexpected CSV header");
        }
        std::ofstream output(argv[2], std::ios::binary);
        if (!output) throw std::runtime_error("Output unavailable");
        static_assert(sizeof(float) == 4);
        constexpr std::array<char, 8> Magic = { 'C','2','G','F','3','2','1','\n' };
        output.write(Magic.data(), static_cast<std::streamsize>(Magic.size()));
        uint64_t rows = 0;
        output.write(reinterpret_cast<const char*>(&rows), sizeof(rows));
        while (std::getline(input, line)) {
            std::array<std::string, 4> columns;
            size_t begin = 0;
            for (size_t i = 0; i < 3; ++i) {
                const size_t end = line.find(',', begin);
                if (end == std::string::npos) throw std::runtime_error("Truncated CSV row");
                columns[i] = line.substr(begin, end-begin);
                begin = end+1;
            }
            columns[3] = line.substr(begin);
            if (columns[3].find(',') != std::string::npos || columns[3].empty() || columns[3].size() > 128) {
                throw std::runtime_error("Invalid original Name string");
            }
            std::array<float, 3> position{};
            for (size_t i = 0; i < 3; ++i) {
                const std::string& value = columns[i];
                const auto result = std::from_chars(value.data(), value.data()+value.size(), position[i]);
                if (result.ec != std::errc() || result.ptr != value.data()+value.size() || !std::isfinite(position[i])) {
                    throw std::runtime_error("Nonfinite or malformed float value");
                }
            }
            // As in the native Name branch, retain the original string, without a numeric ID conversion.
            const std::string& name = columns[3];
            const uint16_t length = static_cast<uint16_t>(name.size());
            output.write(reinterpret_cast<const char*>(position.data()), 3*sizeof(float));
            output.write(reinterpret_cast<const char*>(&length), sizeof(length));
            output.write(name.data(), length);
            ++rows;
        }
        if (!input.eof() || rows != 100000) throw std::runtime_error("Wrong number of input rows");
        output.seekp(8);
        output.write(reinterpret_cast<const char*>(&rows), sizeof(rows));
        output.close();
        if (!output) throw std::runtime_error("Binary output failed");
        std::cout << "{\"completed\":true,\"rows\":" << rows << "}\n";
        return 0;
    }
    catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
