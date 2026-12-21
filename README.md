# LyricBatch 3.1.2

Generate synced lyrics for English MP3s on Windows. LyricBatch isolates vocals with CPU Demucs and runs Whisper through Vulkan, so AMD Radeon users can transcribe locally without CUDA. Your music stays on your PC.

## Portable Windows x64 build

1. Download [LyricBatch 3.1.2 for Windows x64](https://github.com/johnluke411/lyricbatch/releases/download/v3.1.2/LyricBatch-3.1.2-Windows-x64.zip). Extract the entire folder to a writable location.
2. Run `Check.cmd` to test both models, then open `Start.cmd`.
3. Add a music folder and select **Generate lyrics**. The default **Missing only** mode skips existing lyrics and saves `song.lrc` beside `song.mp3`.

Use **Review mode** to check timing in a separate `.review.lrc` file. The app leaves MP3s unchanged. Requires a Vulkan-capable GPU, current drivers and the Visual C++ x64 runtime.

## Benchmarks

Windows 10 · Ryzen 5 5600X3D · Radeon RX 5700 XT (8 GB) · 32 GB DDR4-3200 · Whisper Large v3 Turbo Q5

| Test | Result |
| --- | --- |
| 3.1.2 portable, one MP3 | 87.2 s total, including 34.7 s for Whisper and retries · 44 lines saved |
| v1, 18 MP3s | 16 min 48 s total · 56 s per track |

The earlier v1 batch overlapped processing stages. Track length and retries affect timing. The tests measure speed, not lyric accuracy.
