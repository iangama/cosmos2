param()
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$source=Join-Path $root 'scripts/native_clock_pair_v1'
$build=Join-Path $root 'build/native-clock-pair-v1'
$output=Join-Path $root 'output/native-clock-pair-v1'
if(Test-Path "$output/build-receipt.json"){throw 'Preserve the existing clock-pair build.'}
New-Item -ItemType Directory -Force -Path $output | Out-Null
$cmake=Join-Path $root '.tooling/python/Scripts/cmake.exe'
& $cmake -S $source -B $build -G 'Visual Studio 17 2022' -A x64 "-DCMAKE_GENERATOR_INSTANCE=$root/.tooling/vs-buildtools"
if($LASTEXITCODE -ne 0){throw 'Clock-pair configuration failed'}
& $cmake --build $build --config Release --parallel 1
if($LASTEXITCODE -ne 0){throw 'Clock-pair build failed'}
$compiler=Join-Path $root '.tooling/vs-buildtools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe'
$dll=Join-Path $build 'Release/cosmos2_clock_pair.dll'
$receipt=@{schema=1;abi=1;compiler=$compiler;compiler_sha256=(Get-FileHash $compiler -Algorithm SHA256).Hash.ToLowerInvariant();
  dll='build/native-clock-pair-v1/Release/cosmos2_clock_pair.dll';dll_sha256=(Get-FileHash $dll -Algorithm SHA256).Hash.ToLowerInvariant();
  source_sha256=@{
    'scripts/native_clock_pair_v1/clock_pair.cpp'=(Get-FileHash "$source/clock_pair.cpp" -Algorithm SHA256).Hash.ToLowerInvariant();
    'scripts/native_clock_pair_v1/CMakeLists.txt'=(Get-FileHash "$source/CMakeLists.txt" -Algorithm SHA256).Hash.ToLowerInvariant();
    'scripts/build-native-clock-pair-v1.ps1'=(Get-FileHash $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()};
  policy='Native UTC/QPC clock pairs only; no product/science or performance admission.'}
$receipt | ConvertTo-Json -Depth 4 | Set-Content "$output/build-receipt.json" -Encoding UTF8
$receipt | ConvertTo-Json -Depth 4
