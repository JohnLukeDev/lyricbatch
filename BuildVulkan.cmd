@echo off
setlocal
cd /d "%~dp0"
if not exist whisper-src\CMakeLists.txt git clone --depth 1 --branch v1.8.3 https://github.com/ggml-org/whisper.cpp.git whisper-src
if not exist whisper-src\CMakeLists.txt goto fail
cmake -S whisper-src -B build -G "Visual Studio 17 2022" -A x64 -DGGML_VULKAN=ON -DBUILD_SHARED_LIBS=OFF -DWHISPER_BUILD_TESTS=OFF || goto fail
cmake --build build --config Release --target whisper-cli --parallel 5 || goto fail
if not exist whisper-vulkan mkdir whisper-vulkan
copy /Y build\bin\Release\whisper-cli.exe whisper-vulkan\ || goto fail
echo Built whisper-vulkan\whisper-cli.exe
pause
exit /b
:fail
echo Check Git, CMake, VS 2022 C++ build tools and Vulkan SDK.
pause
exit /b 1
