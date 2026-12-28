# FFmpeg and editing gotchas

## Optional plan fields

```json
{
  "vertical_fit": "blur",
  "color": {"preset":"natural","temperature":6200,"tint":0.08},
  "music": {"source":"background.mp3","start":0,"event_db":0,"speech_db":-18,
            "ramp_s":0.6,"fade_in_s":0.8,"fade_out_s":1.8},
  "segments": [
    {"kind":"intro","source":"intro.mp4"},
    {"kind":"speech","source":"interview.mp4","keep":[[2.1,14.4],[16.85,29.2]],
     "cover_broll":[{"source":"demo.mp4","source_start":0.5,"at_cut":1,"duration":2.4}]},
    {"kind":"broll","source":"event.mp4","start":1,"end":6.5,"ambient_db":-24}
  ]
}
```

`at_cut` counts internal joins from 1. Alternatively set `at` in seconds from the assembled speech segment's start. `source_start` is in the cutaway's source seconds. The voice continues underneath. Vertical clips default to a blurred background. Per-clip `fit` can select `crop` or `bars`.

Global or per-clip `color` accepts `none`, `natural`, `bright_clean` or `warm`. Override individual controls with RGB `white_balance` gains, `temperature` in Kelvin, `tint`, `exposure`, `brightness`, `contrast`, `saturation`, `gamma` or `vibrance`. Check the actual filters and any `unsupported` settings in the report.

## Telegram and phone footage quirks

- **Variable frame rate (VFR) and A/V sync:** phone and Telegram exports often vary FPS, which causes A/V drift after concatenation. `render.py` locks every segment (and every `keep` chunk) to an integer frame count (`fps=30`, `trim=end_frame=...`) and an exact matching 48 kHz PCM sample count (`aresample=48000:async=1:first_pts=0`, `apad` + `atrim`, `asetnsamples=n=1600:p=0`, `asetpts=N/SR/TB`) inside intermediate `.mov` files (`-video_track_timescale 90000`) before final AAC muxing. Never combine `loudnorm` with `-shortest` (FFmpeg stops when video hits EOF before `loudnorm` flushes its ~3 s lookahead buffer), and always resample back to 48 kHz after `loudnorm` (it upsamples internally to 192 kHz) before sample-count trimming.
- **iPhone HLG/PQ HDR:** `scan.py` flags clips with `color_transfer` in `arib-std-b67` or `smpte2084`. `render.py` converts HDR to SDR `bt709` using `zscale` + `tonemap=hable` when available. Otherwise `hdr_mode` reports fast colorspace conversion or pixel format only. Neither fallback tone-maps highlights. Inspect the result and report the limitation.
- **Rotated phone clips:** `ffprobe` may report landscape coded dimensions with a `90`/`-90` side-data rotation. `scan.py` swaps dimensions for orientation checks; FFmpeg auto-rotates on decode by default, so never add manual `transpose` unless the clip lacks rotation metadata.

## Cutting speech cleanly

- **Quiet Russian word tails:** endings like `-ют`, `-ся`, `-ть` often sit at −45…−58 dBFS. If `verify.py` shows a clipped word on `speech_cut_recheck`, widen the `keep` range by `0.10–0.15 s` or raise `cut_pad_s` to `0.09`.
- **Stumbles inside a continuous phrase:** when a speaker corrects a word immediately without pausing, set `"snap_cuts": false` on that segment if automatic snapping pulls the boundary back into the mistake, and pad manually by `0.03–0.05 s`.
- **Hiding jump-cuts:** whenever cutting a mistake causes an abrupt head jump, place a `2.0–3.5 s` `cover_broll` clip using `"at_cut": N` (starts 40% of its duration before the Nth snapped join) or explicit `"at"`.

## White balance and color correction

- **Auto white balance (`"white_balance": "auto"`):** uses conservative gray-world estimation clamped to `[0.85, 1.18]`. If a clip is dominated by a single strong color (e.g., bright green wall or red curtain), gray-world can push skin tones the opposite way — switch to explicit `temperature` (Kelvin) + `tint` and check `verify.py color-preview`.
- **Clinic / office fluorescent cast:** greenish cast responds best to `"tint": 0.08` to `0.15` (adds subtle magenta) combined with `"temperature": 6200`–`6400`.
- **Warm yellow indoor lighting:** cool down with `"temperature": 7000`–`7800` rather than heavy blue `colorbalance`.
- **Keep skin tones natural:** avoid pushing `saturation > 1.15` or `contrast > 1.12` on close-up faces; prefer `vibrance` (`0.05`–`0.12`), which spares skin tones.
- **Intro and outro graphics:** global `color` skips `intro` and `outro` by default so brand colors stay untouched.

## Two-level music and loudness

- **Speech vs music separation:** default `speech_db: -18.0` puts music roughly 18–20 dB below normalized speech (`-15 LUFS`). If the user says music is too quiet under speech, try `-15.0` or `-14.0`; if it competes with a soft voice, try `-21.0` and re-run `render.py --audio-only`.
- **Intro/outro with built-in jingle:** `render.py` sets `"music": "none"` automatically for `intro`/`outro` segments that contain audio. To let background music fade in under a silent intro, keep `"music": "full"` or omit the intro's audio track (`"mute": true`).
- **True peak headroom:** For a mixed render `render.py` applies `alimiter=limit=0.85:level=false` (~−1.4 dBFS) before AAC encoding so inter-sample peaks stay at or below the −1.0 dBTP check limit in `verify.py`.
- **FFmpeg 8/9 filter scripts:** FFmpeg 8+ replaced `-filter_complex_script` with `-/filter_complex`. `_common.py` selects the right flag automatically based on `ffmpeg -version`.
