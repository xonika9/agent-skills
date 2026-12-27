#!/usr/bin/env python3
"""Regression and integration tests for x9-video-edit. Run: python3 test_video_edit.py"""
from __future__ import annotations

import json
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import wave
import array
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402
import render as rmod  # noqa: E402
import scan as smod  # noqa: E402
import verify as vmod  # noqa: E402


HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _write_test_wav(path: Path, segments_db: list[tuple[float, float]], sr: int = 16000) -> None:
    """Create a 16-bit mono WAV with sine segments at specified (duration_s, dbfs)."""
    samples = array.array("h")
    t_idx = 0
    for dur, db in segments_db:
        n = int(dur * sr)
        amp = 0.0 if db <= -90 else (10.0 ** (db / 20.0)) * 32767.0 * math.sqrt(2.0)
        amp = min(32767.0, amp)
        for _ in range(n):
            v = int(amp * math.sin(2.0 * math.pi * 440.0 * t_idx / sr))
            samples.append(max(-32768, min(32767, v)))
            t_idx += 1
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(samples.tobytes())


class UnitTests(unittest.TestCase):
    def test_parse_gigaam_tokens_and_vad_filter(self) -> None:
        report = "\n".join([
            "run: ok",
            "tokens: 5",
            "  [   0.10 ->    0.30] p=0.90 ▁Спа",
            "  [   0.30 ->    0.60] p=0.95 сибо",
            "  [   0.70 ->    1.10] p=0.92 ▁врачу.",
            "  [   2.50 ->    3.00] p=0.91 ▁Очень",
            "  [   9.00 ->    9.40] p=0.80 ▁шум",
        ])
        words = c.parse_gigaam_tokens(report, speech_regions=[(0.0, 4.0)])
        self.assertEqual([w["text"] for w in words], ["Спасибо", "врачу.", "Очень"])
        self.assertEqual(words[0]["start"], 0.1)
        self.assertEqual(words[0]["end"], 0.6)

        phrases = c.pack_words_to_phrases(words, gap_s=0.5)
        self.assertEqual(len(phrases), 2)
        self.assertEqual(phrases[0]["text"], "Спасибо врачу.")
        self.assertEqual(phrases[1]["text"], "Очень")

    def test_parse_whisper_json_spreads_stacked_timestamps(self) -> None:
        data = {
            "transcription": [
                {
                    "text": " Мы очень рады",
                    "offsets": {"from": 1000, "to": 2200},
                    "tokens": [
                        {"text": " Мы", "offsets": {"from": 1000, "to": 1000}},
                        {"text": " очень", "offsets": {"from": 1000, "to": 1000}},
                        {"text": " рады", "offsets": {"from": 1600, "to": 2200}},
                    ],
                }
            ]
        }
        words = c.parse_whisper_json(data)
        self.assertEqual([w["text"] for w in words], ["Мы", "очень", "рады"])
        self.assertLess(words[0]["start"], words[1]["start"])
        self.assertLess(words[1]["start"], words[2]["start"])

    def test_classify_role(self) -> None:
        vid = {"has_video": True, "has_audio": True}
        aud = {"has_video": False, "has_audio": True}
        self.assertEqual(c.classify_role(Path("bg_music.mp3"), aud), "music")
        self.assertEqual(c.classify_role(Path("Заставка_начало.mp4"), vid), "intro")
        self.assertEqual(c.classify_role(Path("clinic_outro.mov"), vid), "outro")
        self.assertEqual(c.classify_role(Path("patient_feedback.mp4"), vid, has_speech=True), "speech")
        self.assertEqual(c.classify_role(Path("discharge_flowers.mp4"), vid, has_speech=False), "broll")

    def test_snap_cut_boundary_preserves_word_tail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "speech.wav"
            # 0.5s silence, 1.0s loud speech (-16 dB), 0.14s quiet tail (-40 dB), 0.8s silence (-75 dB)
            _write_test_wav(wav, [(0.5, -75), (1.0, -16), (0.14, -40), (0.8, -75)])
            frame_s, env = c.wav_rms_envelope(wav, frame_ms=20)
            # ASR thinks word ended at 1.48s (inside the tail); snapping should extend past 1.64s.
            snapped_end = c.snap_cut_boundary(env, frame_s, 1.48, side="end", pad_s=0.06, silence_db=-45.0)
            self.assertGreaterEqual(snapped_end, 1.64)
            self.assertLessEqual(snapped_end, 1.85)

            # ASR thinks word started slightly late at 0.56s; snapping should pull back near 0.50s.
            snapped_start = c.snap_cut_boundary(env, frame_s, 0.56, side="start", pad_s=0.06, silence_db=-45.0)
            self.assertLessEqual(snapped_start, 0.52)
            self.assertGreaterEqual(snapped_start, 0.38)

    def test_estimate_white_balance_gains_corrects_yellow_cast_and_clamps(self) -> None:
        # Warm yellow frame: R=210, G=175, B=110
        yellow = bytes([210, 175, 110] * 400)
        rr, gg, bb = c.estimate_white_balance_gains(yellow)
        self.assertLess(rr, 1.0)
        self.assertGreater(bb, 1.0)
        self.assertGreaterEqual(rr, 0.85)
        self.assertLessEqual(bb, 1.18)

        # Extreme pure green frame must stay conservatively clamped.
        extreme = bytes([20, 200, 20] * 400)
        rr2, gg2, bb2 = c.estimate_white_balance_gains(extreme)
        self.assertEqual(rr2, 1.18)
        self.assertEqual(gg2, 0.85)
        self.assertEqual(bb2, 1.18)

    def test_build_music_volume_expr(self) -> None:
        timeline = [
            {"start": 0.0, "end": 2.0, "music_mode": "none"},
            {"start": 2.0, "end": 8.0, "music_mode": "full"},
            {"start": 8.0, "end": 20.0, "music_mode": "duck"},
            {"start": 20.0, "end": 25.0, "music_mode": "full"},
            {"start": 25.0, "end": 28.0, "music_mode": "none"},
        ]
        expr = rmod.build_music_volume_expr(timeline, event_db=0.0, speech_db=-18.0, ramp_s=0.6)
        self.assertIn("between(t,", expr)
        self.assertIn("1.00000", expr)
        self.assertIn("0.12589", expr)  # 10^(-18/20)
        self.assertIn("0.00000", expr)
        # Ensure music never bleeds into the 0..2.0 intro or 25.0..28.0 outro 'none' spans.
        self.assertIn("if(between(t,0.000,2.000),0.00000,", expr)
        self.assertIn("if(between(t,25.000,28.000),0.00000,", expr)

    def test_stable_media_id_ignores_folder_order(self) -> None:
        used: set[str] = set()
        id1 = smod.stable_media_id(Path("interview.mp4"), used)
        id2 = smod.stable_media_id(Path("interview.mov"), used)
        self.assertEqual(id1, "interview")
        self.assertTrue(id2.startswith("interview_"))

    def test_validate_plan_reports_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            clip = folder / "a.mp4"
            clip.write_bytes(b"x")
            errs = rmod.validate_plan({
                "color": {"preset": "bad_preset"},
                "segments": [
                    {"kind": "unknown", "source": "missing.mp4"},
                    {"kind": "speech", "source": "a.mp4", "cover_broll": [{"source": "a.mp4", "duration": 1.0}]},
                ],
            }, folder)
            self.assertTrue(any("kind" in e for e in errs))
            self.assertTrue(any("does not exist" in e for e in errs))
            self.assertTrue(any("unknown color preset" in e for e in errs))
            self.assertTrue(any("requires 'at' or 'at_cut'" in e for e in errs))


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe not installed")
class IntegrationTests(unittest.TestCase):
    def _mk_clip(self, path: Path, args: list[str]) -> None:
        c.run_cmd(["ffmpeg", "-hide_banner", "-v", "error", "-y", *args, str(path)], timeout=60)

    def test_end_to_end_scan_color_preview_render_verify(self) -> None:
        with tempfile.TemporaryDirectory(prefix="x9-vedit-e2e-") as tmp_s:
            folder = Path(tmp_s)

            # 1. Intro (1.5s, 1280x720, silent)
            self._mk_clip(folder / "00_заставка_intro.mp4", [
                "-f", "lavfi", "-i", "color=c=0x1e3a5f:s=1280x720:d=1.5:r=30",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
            ])

            # 2. Vertical 9:16 B-roll clip with strong warm/yellow cast (3.0s)
            self._mk_clip(folder / "01_выписка_event.mp4", [
                "-f", "lavfi", "-i", "color=c=0xe6be6e:s=720x1280:d=3.0:r=30",
                "-f", "lavfi", "-i", "sine=frequency=220:duration=3.0",
                "-af", "volume=-25dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])

            # 3. Horizontal speech clip (5.0s) with two "phrases" and a pause between them
            speech_wav = folder / "_tmp_sp.wav"
            _write_test_wav(speech_wav, [(0.3, -70), (1.5, -16), (1.2, -70), (1.6, -16), (0.4, -70)])
            self._mk_clip(folder / "02_отзыв_речь.mp4", [
                "-f", "lavfi", "-i", "testsrc2=s=1280x720:d=5.0:r=30",
                "-i", str(speech_wav),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
            ])
            speech_wav.unlink()

            # 4. Outro (1.5s, with its own chime audio)
            self._mk_clip(folder / "99_финал_outro.mp4", [
                "-f", "lavfi", "-i", "color=c=0x223344:s=1280x720:d=1.5:r=30",
                "-f", "lavfi", "-i", "sine=frequency=523:duration=1.5",
                "-af", "volume=-16dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])

            # 5. Background music (3.5s, shorter than final video -> tests looping)
            self._mk_clip(folder / "music_bg.mp3", [
                "-f", "lavfi", "-i", "sine=frequency=330:duration=3.5",
                "-af", "volume=-14dB",
                "-c:a", "libmp3lame", "-q:a", "4",
            ])

            # Stub transcribe-cli so scan.py tests the full ASR + caching path offline
            stub_dir = folder / "_stub"
            stub_dir.mkdir()
            stub_cli = stub_dir / "transcribe-cli"
            stub_cli.write_text(
                "#!/bin/sh\n"
                "echo 'run: ok'\n"
                "case \"$2\" in\n"
                "  *silero*) echo 'speech segments: 2'; echo '  segment: 0 t0=0.25 t1=1.85'; echo '  segment: 1 t0=2.95 t1=4.65'; exit 0;;\n"
                "esac\n"
                "echo 'tokens: 4'\n"
                "echo '  [   0.30 ->    0.90] p=0.95 ▁Большое'\n"
                "echo '  [   0.92 ->    1.70] p=0.95 ▁спасибо.'\n"
                "echo '  [   3.05 ->    3.80] p=0.95 ▁Всё'\n"
                "echo '  [   3.82 ->    4.55] p=0.95 ▁отлично.'\n",
                encoding="utf-8",
            )
            stub_cli.chmod(stub_cli.stat().st_mode | stat.S_IEXEC)
            models = stub_dir / "models"
            models.mkdir()
            (models / c.MODELS["gigaam"]).write_bytes(b"stub")
            (models / c.MODELS["vad"]).write_bytes(b"stub")

            orig_names = sorted(p.name for p in folder.iterdir() if p.is_file())
            with patch.dict(os.environ, {"X9_TRANSCRIBE_CLI": str(stub_cli), "X9_TRANSCRIPTS_MODELS": str(models)}):
                inv = smod.scan_folder(folder, engine="gigaam")

            roles = {f["file"]: f["role_guess"] for f in inv["files"]}
            self.assertEqual(roles["00_заставка_intro.mp4"], "intro")
            self.assertEqual(roles["99_финал_outro.mp4"], "outro")
            self.assertEqual(roles["music_bg.mp3"], "music")
            self.assertEqual(roles["02_отзыв_речь.mp4"], "speech")
            # Contact sheets created for all video files
            for f in inv["files"]:
                if f["has_video"]:
                    self.assertTrue((folder / f["contact_sheet"]).is_file())
            packed = (folder / inv["takes_packed"]).read_text(encoding="utf-8")
            self.assertIn("Большое спасибо.", packed)
            self.assertIn("Всё отлично.", packed)

            # Write plan.json using vertical blur-pillarbox, color correction + auto WB, B-roll cover, ducked music
            plan = {
                "width": 1280,
                "height": 720,
                "fps": 30,
                "vertical_fit": "blur",
                "color": {"white_balance": "auto", "tint": 0.04, "contrast": 1.04, "vibrance": 0.06},
                "music": {
                    "source": "music_bg.mp3",
                    "event_db": 0.0,
                    "speech_db": -18.0,
                    "ramp_s": 0.5,
                },
                "segments": [
                    {"kind": "intro", "source": "00_заставка_intro.mp4"},
                    {"kind": "broll", "source": "01_выписка_event.mp4", "start": 0.2, "end": 2.4},
                    {
                        "kind": "speech",
                        "source": "02_отзыв_речь.mp4",
                        "keep": [[0.30, 1.75], [3.00, 4.55]],
                        "cover_broll": [
                            {"source": "01_выписка_event.mp4", "source_start": 0.5, "at_cut": 1, "duration": 1.0}
                        ],
                    },
                    {"kind": "outro", "source": "99_финал_outro.mp4"},
                ],
            }
            (folder / "_edit" / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

            # Color before/after preview
            col_rep = vmod.color_preview(folder)
            self.assertEqual(col_rep["status"], "ok")
            self.assertTrue(Path(col_rep["preview"]).is_file())
            wb_clips = {item["source"]: item["applied"] for item in col_rep["clips"]}
            self.assertIn("01_выписка_event.mp4", wb_clips)
            self.assertNotIn("00_заставка_intro.mp4", wb_clips)  # intro skips global color
            rr, _gg, bb = wb_clips["01_выписка_event.mp4"]["auto_wb_rgb"]
            self.assertLess(rr, 1.0)
            self.assertGreater(bb, 1.0)

            # Render draft_v1.mp4
            rep1 = rmod.render_project(folder, draft=True)
            self.assertEqual(rep1["status"], "ok")
            self.assertEqual(rep1["resolution"], "1280x720")
            self.assertTrue(Path(rep1["output"]).is_file())
            self.assertGreater(rep1["duration"], 6.0)
            self.assertTrue(rep1["mix"]["music_applied"])

            # Fast audio-only remix -> draft_v2.mp4
            plan["music"]["speech_db"] = -20.0
            (folder / "_edit" / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
            rep2 = rmod.render_project(folder, draft=True, audio_only=True)
            self.assertEqual(rep2["status"], "ok")
            self.assertTrue(Path(rep2["output"]).name.endswith("draft_v2.mp4"))

            # Verify render (joins sheet, per-zone loudness, stubbed ASR recheck)
            with patch.dict(os.environ, {"X9_TRANSCRIBE_CLI": str(stub_cli), "X9_TRANSCRIPTS_MODELS": str(models)}):
                vrep = vmod.verify_render(Path(rep2["output"]), engine="gigaam")
            self.assertIn(vrep["status"], ("ok", "warn"))
            self.assertIsNotNone(vrep["joins_sheet"])
            self.assertTrue(Path(vrep["joins_sheet"]).is_file())
            self.assertIsNotNone(vrep["overall_audio"]["integrated_lufs"])
            self.assertLessEqual(vrep["overall_audio"]["true_peak_dbtp"], -0.5)
            self.assertTrue(len(vrep["speech_cut_recheck"]) >= 1)

            # Source files remain untouched.
            after_names = sorted(p.name for p in folder.iterdir() if p.is_file())
            self.assertEqual(orig_names, after_names)

    def test_hdr_hlg_clip_with_auto_wb_renders_to_sdr(self) -> None:
        with tempfile.TemporaryDirectory(prefix="x9-vedit-hdr-") as tmp_s:
            folder = Path(tmp_s)
            hdr_clip = folder / "hdr_clip.mp4"
            self._mk_clip(hdr_clip, [
                "-f", "lavfi", "-i", "testsrc2=s=640x360:d=1.5:r=30",
                "-vf", "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc",
                "-c:v", "libx264", "-pix_fmt", "yuv420p10le",
                "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
            ])
            info = c.probe_media(hdr_clip)
            self.assertTrue(info["is_hdr"])
            plan = {
                "width": 1280,
                "height": 720,
                "fps": 30,
                "color": {"white_balance": "auto"},
                "segments": [{"kind": "broll", "source": "hdr_clip.mp4"}],
            }
            (folder / "_edit").mkdir(exist_ok=True)
            (folder / "_edit" / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            rep = rmod.render_project(folder, draft=True)
            self.assertEqual(rep["status"], "ok")
            out_info = c.probe_media(Path(rep["output"]))
            self.assertFalse(out_info["is_hdr"])
            self.assertEqual(out_info["color_transfer"], "bt709")


if __name__ == "__main__":
    unittest.main()
