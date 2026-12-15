# Models

Read this when the user wants a different accuracy, speed, or language trade-off than the default.

## Default

[GigaAM v4 E2E RNN-T Q8](https://huggingface.co/handy-computer/gigaam-v4-e2e-rnnt-gguf) handles Russian and English together. Silero skips speechless files and filters words outside speech regions with a 250 ms margin. The script builds cues from token times on the original audio. The default target is 84 characters and six seconds per cue, with breaks at sentence endings and pauses. Use `--max-line-len` for shorter cues. A single word stays intact.

## Engine setup

Both engines need `ffmpeg` and `ffprobe` (Homebrew package `ffmpeg`). For GigaAM, use [transcribe.cpp with GigaAM v4 and Silero support](https://github.com/anomalyco/transcribe.cpp/tree/48a100638f108a5c65ebce08658fb05a08cdf000). From that source tree with CMake and a C++ compiler:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DTRANSCRIBE_BUILD_EXAMPLES=ON
cmake --build build --target transcribe-cli --config Release
export X9_TRANSCRIBE_CLI="$PWD/build/bin/transcribe-cli"
```

Use the actual executable path if the generator adds a configuration directory. Alternatively place `transcribe-cli` on `PATH`. For Whisper, use `whisper-cli` with `--vad` (Homebrew package `whisper-cpp`) or set `X9_WHISPER_CLI`. Verify the selected route with `check` or `check --engine whisper`. Model paths passed with `--model` must match the backend (GigaAM v4 GGUF or Whisper ggml).

## Another Whisper model

`run --model <file>` accepts any ggml Whisper model; the official files are listed in the `ggerganov/whisper.cpp` repository on Hugging Face. Download a model only after the user chooses it, into the models directory used by `check`. Larger is not automatically better: `large-v3` (tested as `q5_0`) is several times slower than turbo and, in the comparison below, also repeated a phrase and dropped speech under music.

The `~21×` speed below was measured on Apple Silicon with Metal; CPU-only machines are much slower. Multi-file `run` progress prints the measured speed (`~N.Nx`), and each `done` line shows audio length vs. wall seconds; below about `0.4×`, long recordings approach the per-file timeout (`3×` audio length) and fail in `failed`. In that case, offer `ggml-small-q8_0.bin` from the same Hugging Face repository (using the same user-chooses-then-download rule): `small` trades some accuracy on proper names for real CPU speed, whereas `medium` saves less than its name suggests because turbo's large encoder dominates CPU time.

Existing outputs stay current until their source changes, so applying a new model to already transcribed files needs `--force`.

## Historical comparison

This earlier test used GigaAM v3. It did not measure bilingual v4, the current default.

A single comparison, not a benchmark to rely on: two Russian videos (a 12-minute narrated game-lore video with many proper names and a 20-minute vlog), Apple M4 Pro, October 2026. Error rates come from 1,120 words of hand-adjudicated reference text.

| Model | Word error rate | Speed vs real time | Notes |
| --- | --- | --- | --- |
| Whisper large-v3-turbo q8_0 | 2.6% | ~21× | Most consistent across both videos |
| GigaAM-v3 e2e-ctc (CPU) | 2.8% | ~36–50× | Mixes Latin and Cyrillic in English names |
| Whisper large-v3 q5_0 | 2.9% | ~7.5× | Best proper-name spelling; repeated a phrase, dropped speech under music |
| GigaAM-v3 e2e-rnnt (CPU) | 3.8% | ~35× | |
| Parakeet-TDT-0.6b-v3 (MLX) | 5.8% | ~57× | Most precise timestamps; more grammar and name errors |

Accent, microphone and vocabulary can change the ranking.
