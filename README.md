# LyricBatch

**Fill in missing synced lyrics across your MP3 library, right on your Windows PC.**

LyricBatch scans folders for English-language tracks that lack a matching `.lrc` file. It isolates vocals with Demucs, transcribes them with [whisper.cpp](https://github.com/ggml-org/whisper.cpp), and saves timed lyrics alongside each song. Open `song.mp3` in an LRC-compatible player such as AIMP to follow along with `song.lrc`.

Existing lyrics are skipped and MP3s stay untouched. Each result is saved as it finishes, so you can stop and resume a large collection. Review mode writes a separate `.review.lrc` file for checking timing and wording.

## Why Vulkan matters for AMD users

LyricBatch uses **Vulkan to run Whisper on the GPU**. That makes it a good fit for AMD Radeon owners who want local transcription without NVIDIA CUDA. The tested configuration pairs CPU vocal separation with GPU transcription. Your music stays on your machine.

## Performance on a Radeon RX 5700 XT

**Windows 10** · Ryzen 5 5600X3D · Radeon RX 5700 XT (8 GB VRAM) · 32 GB DDR4-3200

The original LyricBatch v1 batch test processed **18 of 18 tracks in 16 minutes 48 seconds** using CPU Demucs and Whisper Large v3 Turbo Q5 on Vulkan.

| Metric | Result |
| --- | ---: |
| Average vocal separation time | 54.66 s/track |
| Average Whisper transcription time | 19.21 s/track |
| Elapsed batch time per track | 56.0 s |
| Effective throughput | 64.3 tracks/hour |

The CPU separated vocals for the next song while the GPU transcribed the previous one. That overlap explains why the elapsed time per track is lower than the sum of the two stages.

In a separate single-track test on *Breathin*, CPU Demucs took 61.5 seconds and Vulkan Whisper took 13.1 seconds, for **74.6 seconds total**. Experimental v3.2 Vulkan separation produced unusable vocals on this track, so CPU separation remains the recommended setting on this PC.

These figures come from earlier test summaries. The 18-track result measures throughput, not transcription accuracy or v3.2 performance. Song length, vocal clarity and retries affect processing time. No other GPUs were compared.

## Project status

Development preview. This repository currently documents the project and its benchmarks. Source and installers have not yet been published here.
