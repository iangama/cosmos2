param()
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$source=Join-Path $root 'scripts/c204_stars_parser_v1'
$build=Join-Path $root 'build/c204-stars-parser-v1'
$output=Join-Path $root 'output/c204-stars-parser-build-v1'
if(Test-Path "$output/build-receipt.json"){throw 'Preserve the existing parser build.'}
New-Item -ItemType Directory -Force -Path $output | Out-Null
$cmake=Join-Path $root '.tooling/python/Scripts/cmake.exe'
& $cmake -S $source -B $build -G 'Visual Studio 17 2022' -A x64 "-DCMAKE_GENERATOR_INSTANCE=$root/.tooling/vs-buildtools"
if($LASTEXITCODE -ne 0){throw 'Parser configuration failed'}
& $cmake --build $build --config Release --parallel 1
if($LASTEXITCODE -ne 0){throw 'Parser build failed'}
$compiler=Join-Path $root '.tooling/vs-buildtools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe'
$exe=Join-Path $build 'Release/cosmos2_gaia_float_parser.exe'
$receipt=@{schema=1;compiler=$compiler;compiler_sha256=(Get-FileHash $compiler -Algorithm SHA256).Hash.ToLowerInvariant();
  exe='build/c204-stars-parser-v1/Release/cosmos2_gaia_float_parser.exe';exe_sha256=(Get-FileHash $exe -Algorithm SHA256).Hash.ToLowerInvariant();
  source_sha256=@{
    'scripts/c204_stars_parser_v1/parser.cpp'=(Get-FileHash "$source/parser.cpp" -Algorithm SHA256).Hash.ToLowerInvariant();
    'scripts/c204_stars_parser_v1/CMakeLists.txt'=(Get-FileHash "$source/CMakeLists.txt" -Algorithm SHA256).Hash.ToLowerInvariant();
    'scripts/build-c204-stars-parser-v1.ps1'=(Get-FileHash $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()};
  policy='Standalone MSVC float32 conversion probe only; not full Ghoul CSV, OpenSpace graph/GPU or product acceptance.'}
$receipt | ConvertTo-Json -Depth 4 | Set-Content "$output/build-receipt.json" -Encoding UTF8
$receipt | ConvertTo-Json -Depth 4
