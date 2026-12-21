LyricBatch 3.1.2 | Windows x64 portable folder builder

BUILD ON YOUR CURRENT PC
1. Extract the entire ZIP to a short, writable path such as D:\LB312.
   Leave the original installation intact. Allow several GB free.
2. Double-click MakePortable.cmd. It looks for D:\LyricBatch and D:\LyricSync
   to reuse your existing 64-bit Python environment, whisper-cli.exe, DLLs
   and model weights. You can drag a different LyricBatch installation folder
   onto MakePortable.cmd. Missing weights download during setup.
3. Wait for the Ready message. The builder checks nine tests, opens and closes
   the GUI, then runs actual CPU HTDemucs and Vulkan Whisper on a synthetic
   tone. This tests execution, not the accuracy of sung words. If a check
   fails, the builder discards its partial output and shows the error.
4. Open LyricBatch-3.1.2 and double-click Start.cmd inside that folder.
   Try one song with Review mode first. Listen in AIMP to check the timing.

MOVE TO ANOTHER PC
Copy the entire completed LyricBatch-3.1.2 folder, including runtime,
torch-cache, models and whisper-vulkan. The output needs no original D drive,
external Python installation or model downloads when caches are intact.
Use a writable local folder. Run Check.cmd on the destination to verify
the CPU and GPU. Windows x64, compatible CPU, Microsoft VC++ x64 runtime
and a working Vulkan GPU driver are required. Keep folder paths short.
The builder copies installed packages from your dedicated LyricBatch venv.
Keep your copy private. Do not redistribute it without reviewing contents,
licenses and logs. Reports and run.log may contain local song paths.

FRESH SETUP OR MISSING COMPONENTS
If the original venv is unavailable or fails the preflight, the builder tries
standard Python 3.11 or 3.12 x64 with py and Tk. Existing environments use
their own interpreter and packages. A clean fallback installs pinned packages.
The builder creates a private build environment and installs dependencies.
Put a trusted Vulkan whisper.cpp CLI with its DLLs in whisper-vulkan next to
MakePortable.cmd. Alternatively run BuildVulkan.cmd there first. This optional
source build requires Git, VS 2022 C++ tools, Windows SDK, Vulkan SDK and CMake.
If a previous build exists, move it elsewhere before rebuilding.
Use one instance at a time. No music or existing lyrics are needed for setup.

PROCESSING
English MP3s. CPU HTDemucs (5 threads), Vulkan Whisper large-v3-turbo-q5_0.
Missing only skips existing LRC files. Replace selected and Replace all
target existing files in the loaded list, with confirmation and backups
under LyricBatch Backups. Review writes separate .review.lrc files and
skips existing review files. Stop waits for the active stage to finish.
