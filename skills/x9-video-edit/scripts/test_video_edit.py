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

    def test_expected_words_excludes_deleted_neighbors(self):
        words = [{"start": 1, "end": 1.5, "text": "хорошо"},
                 {"start": 1.55, "end": 1.95, "text": "ошибка"},
                 {"start": 2, "end": 2.5, "text": "спасибо"}]
        self.assertEqual(vmod._expected_words(words, 1, 1.5), ["хорошо"])
        self.assertEqual(vmod._expected_words(words, 2, 2.5), ["спасибо"])
        self.assertEqual(vmod._boundary_missing_words(["слово"], ["слово"], "слово"), ["слово"])

    def test_filter_limitations_are_reported(self):
        with patch.object(c, "ffmpeg_filters", return_value={"colorspace"}):
            filters, meta = c.resolve_color_spec({"temperature": 6200, "tint": 0.2}, is_hdr=True)
            self.assertEqual(filters, [])
            self.assertEqual(meta["unsupported"], ["temperature", "tint"])
            self.assertIn("no HDR tone mapping", meta["hdr_mode"])
        with patch.object(c, "ffmpeg_filters", return_value={"zscale", "tonemap"}):
            self.assertIn("Hable", c.hdr_mode())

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

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.edit = self.folder / "_edit"
        self.edit.mkdir()
        self.src = self.folder / "start_take.mp4"

    def _tone(self):
        self._mk_clip(self.src, ["-f", "lavfi", "-i", "color=red:s=320x180:d=4:r=30",
                                  "-f", "lavfi", "-i", "sine=f=500:d=4", "-c:v", "libx264", "-c:a", "aac"])

    def _plan(self, seg, **options):
        plan = {"width": 320, "height": 180, "segments": [dict(source=self.src.name, **seg)], **options}
        (self.edit / "plan.json").write_text(json.dumps(plan))
        return plan

    def test_output_and_manifest_collisions_protect_sources_and_versions(self):
        self._tone()
        self._plan({"kind": "broll", "color": {"contrast": 1.02}})
        before = self.src.read_bytes()
        alias = self.folder / "alias.mp4"
        alias.symlink_to(self.src)
        dangling = self.folder / "missing.mp4"
        dangling.symlink_to(self.folder / "absent")
        for path in (self.src, alias, dangling):
            for render in (rmod.render_project, vmod.color_preview):
                with self.assertRaises(FileExistsError):
                    render(self.folder, out_path=path)
        manifest = self.edit / "v1.manifest.json"
        manifest.write_text("mine")
        with self.assertRaises(FileExistsError):
            rmod.render_project(self.folder, out_path=self.edit / "v1.mp4")
        self.assertEqual(manifest.read_text(), "mine")
        self.assertFalse((self.edit / "v1.mp4").exists())
        report = rmod.render_project(self.folder)
        self.assertTrue(report["output"].endswith("v2.mp4"))
        with self.assertRaises(FileExistsError):
            rmod.render_project(self.folder, out_path=Path(report["output"]))
        preview = Path(vmod.color_preview(self.folder)["preview"])
        self.assertEqual(vmod.color_preview(self.folder)["status"], "ok")
        previous = preview.read_bytes()
        with patch.object(c, "probe_media", return_value=c.probe_media(self.src)), \
             patch.object(c, "run_cmd", return_value=subprocess.CompletedProcess([], 1, "", "")):
            self.assertEqual(vmod.color_preview(self.folder)["status"], "fail")
        self.assertEqual(preview.read_bytes(), previous)
        preview.unlink()
        preview.symlink_to(self.src)
        with self.assertRaises(FileExistsError):
            vmod.color_preview(self.folder)
        self.assertEqual(self.src.read_bytes(), before)

    def test_short_cut_cover_trim_validation_and_join_reuse(self):
        self._tone()
        cov = {"source": self.src.name, "duration": 0.5, "at_cut": 1, "color": {"contrast": 1.1}}
        seg = {"kind": "speech", "keep": [[0, 1.5], [1.65, 4]], "cover_broll": [cov]}
        self._plan(seg)
        self.assertEqual(vmod.color_preview(self.folder)["clips"][0]["source"], self.src.name)
        first = rmod.render_project(self.folder)
        item = first["timeline"][0]
        self.assertEqual(item["kept_ranges"], [(0, 1.5), (1.65, 4)])
        self.assertEqual(item["cuts"], [1.5])
        self.assertEqual(item["cover_broll"][0]["at_cut"], 1)
        self.assertAlmostEqual(first["duration"], 3.85, delta=0.05)
        with patch.object(c, "transcribe_wav_words", return_value={"words": []}):
            checked = vmod.verify_render(Path(first["output"]))
        self.assertEqual(checked["checks"]["speech_asr"]["status"], "incomplete")
        self.assertEqual(checked["checks"]["speech_asr"]["compared"], 0)
        self.assertEqual(checked["checks"]["joins_sheet"]["status"], "ok")
        second = rmod.render_project(self.folder)
        self.assertTrue(second["cache_reused"])
        with patch.object(vmod, "build_joins_sheets", side_effect=AssertionError("duplicate join work")):
            for output, explicit in ((first["output"], True), (second["output"], False)):
                checked = vmod.verify_render(Path(output), skip_joins=explicit, skip_asr=True)
                self.assertEqual(checked["checks"]["joins_sheet"]["status"], "skipped_unchanged_picture")
        for change in ({"at_cut": 2}, {"at_cut": 0}, {"source_start": 4}, {"at": 4, "at_cut": None},
                       {"at": -1, "at_cut": None}, {"at_cut": 1.5}):
            bad = self._plan(dict(seg, cover_broll=[dict(cov, **change)]))
            self.assertTrue(rmod.validate_plan(bad, self.folder), change)
        for change in ({"start": 0.5}, {"keep": [[2, 3], [0, 1]]}, {"keep": [[0, 2], [1, 4]]}):
            self.assertTrue(rmod.validate_plan(self._plan(dict(seg, **change)), self.folder))
        self._plan({"kind": "speech", "start": 1, "end": 3})
        self.assertEqual(rmod.render_project(self.folder)["timeline"][0]["kept_ranges"], [(1, 3)])
        self._plan({"kind": "speech"})
        with patch.object(rmod, "_extract_full_audio_wav", side_effect=AssertionError("uncut")):
            self.assertEqual(rmod.render_project(self.folder)["duration"], 4)

    def test_scan_keys_failures_and_external_output(self):
        self._tone()
        words = [{"start": a, "end": a + 0.2, "text": "слово"} for a in (0.1, 3.5)]
        with patch.object(c, "transcribe_wav_words", return_value={"words": words}) as asr, \
             patch.object(smod, "make_contact_sheet", wraps=smod.make_contact_sheet) as sheet:
            for engine, lang in (("gigaam", "ru"), ("gigaam", "ru"), ("whisper", "ru"), ("whisper", "en")):
                inv = smod.scan_folder(self.folder, engine=engine, lang=lang)
                self.assertEqual(inv["files"][0]["word_count"], 2)
            self.assertEqual((asr.call_count, sheet.call_count), (3, 1))
            stamp = self.src.stat().st_mtime_ns + 100000
            os.utime(self.src, ns=(stamp, stamp))
            smod.scan_folder(self.folder, engine="whisper", lang="en")
            self.assertEqual((asr.call_count, sheet.call_count), (4, 2))
            model_dir = self.folder / "models"
            model_dir.mkdir()
            weights = model_dir / c.MODELS["whisper"]
            with patch.object(c, "models_dir", return_value=model_dir):
                for content in ("first", "second"):
                    weights.write_text(content)
                    smod.scan_folder(self.folder, engine="whisper", lang="en")
            self.assertEqual((asr.call_count, sheet.call_count), (6, 2))
            self._plan({"kind": "speech"})
            render = rmod.render_project(self.folder, out_path=self.folder / "external/out.mp4")
            checked = vmod.verify_render(Path(render["output"]))
            self.assertEqual(checked["checks"]["speech_asr"]["compared"], 2)
            self.assertEqual(checked["checks"]["volume_dips"]["segments_checked"], 1)
        with patch.object(c, "models_dir", return_value=self.folder / "missing"):
            self.assertEqual(smod.check_deps(no_transcribe=True)["status"], "ok")
            smod.scan_folder(self.folder, no_transcribe=True)
            self.assertEqual(vmod._load_transcript_index(self.edit), {})
        with patch.object(smod, "extract_wav_16k", return_value=False), \
             patch.object(smod, "make_contact_sheet", return_value=False):
            failed = smod.scan_folder(self.folder, force=True)
            self.assertEqual(failed["status"], "partial")
            self.assertEqual(len(failed["errors"]), 2)
            self.assertIn("extraction failed", failed["files"][0]["asr_error"])
            self.assertIsNone(failed["files"][0]["contact_sheet"])

    def test_audio_preservation_silence_measurement_failure_and_wrong_render(self):
        self._tone()
        self._plan({"kind": "broll", "color": "warm"}, preserve_audio=True)
        report = rmod.render_project(self.folder)
        out = Path(report["output"])
        self.assertEqual(report["mix"]["preserve_audio"], "copy")
        def audio_bytes(p):
            return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:a:0",
                                            "-c:a", "copy", "-f", "adts", "-"])
        self.assertEqual(audio_bytes(out), audio_bytes(self.src))
        self.assertEqual(vmod.verify_render(out)["status"], "ok")
        failed = c.measure_loudness(self.folder / "missing.mp4")
        self.assertEqual(failed["status"], "failed")
        with patch.object(c, "measure_loudness", return_value=failed):
            check = vmod.verify_render(out)
            self.assertEqual(check["status"], "incomplete")
            self.assertEqual(check["checks"]["loudness"]["zones_checked"], 0)
        quiet = self.folder / "silence.mp4"
        self._mk_clip(quiet, ["-i", str(out), "-f", "lavfi", "-i", "anullsrc=d=4:r=48000",
                              "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac"])
        self.assertEqual(c.measure_loudness(quiet)["status"], "silence")
        check = vmod.verify_render(quiet, manifest_path=Path(report["manifest"]))
        self.assertEqual(check["checks"]["volume_dips"]["status"], "fail")
        self._plan({"kind": "broll"})
        muted = rmod.render_project(self.folder)
        self.assertEqual(vmod.verify_render(Path(muted["output"]))["status"], "ok")
        self._mk_clip(out, ["-f", "lavfi", "-i", "color=black:s=180x320:d=1:r=24", "-c:v", "libx264"])
        wrong = vmod.verify_render(out)
        self.assertEqual(wrong["status"], "fail")
        for problem in ("Stream mismatch", "Resolution", "Frame rate", "duration", "packets"):
            self.assertIn(problem, str(wrong["errors"]))

    def test_late_intro_audio_survives(self):
        self._mk_clip(self.src, ["-f", "lavfi", "-i", "color=red:s=320x180:d=12:r=30",
                                 "-f", "lavfi", "-i", "sine=f=500:d=1.5", "-af", "adelay=10500",
                                 "-c:v", "libx264", "-c:a", "aac"])
        self._plan({"kind": "intro"})
        report = rmod.render_project(self.folder)
        self.assertTrue(report["timeline"][0]["has_foreground_audio"])
        self.assertGreater(c.measure_loudness(Path(report["output"]), start_s=10.5)["integrated_lufs"], -50)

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
            self.assertLessEqual(vrep["overall_audio"]["true_peak_dbtp"], c.TRUE_PEAK_LIMIT_DBTP)
            self.assertLessEqual(vrep["av_duration_diff"], 0.05)
            self.assertTrue(len(vrep["speech_cut_recheck"]) >= 1)
            # cover_broll entry & exit edges must appear in join_entries
            join_kinds = {e["kind"] for e in vrep["join_entries"]}
            self.assertTrue(any("cover_broll_in" in k for k in join_kinds))
            self.assertTrue(any("cover_broll_out" in k for k in join_kinds))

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

    def _measure_flash_and_beep_times(self, video_path: Path, fps: int = 30) -> tuple[list[float], list[float]]:
        """Decode raw luma frames and 48kHz mono PCM to detect white flashes and 1kHz audio impulses."""
        # Video flashes (mean luma > 160 on black background)
        r = subprocess.run([
            "ffmpeg", "-hide_banner", "-v", "error", "-i", str(video_path),
            "-vf", f"fps={fps},scale=32:18,format=gray", "-f", "rawvideo", "-",
        ], capture_output=True, check=True, timeout=60)
        frame_bytes = 32 * 18
        n_frames = len(r.stdout) // frame_bytes
        flash_times: list[float] = []
        in_flash = False
        for i in range(n_frames):
            chunk = r.stdout[i * frame_bytes:(i + 1) * frame_bytes]
            mean_y = sum(chunk) / frame_bytes
            if mean_y > 140 and not in_flash:
                flash_times.append(i / float(fps))
                in_flash = True
            elif mean_y < 60:
                in_flash = False

        # Audio impulses (short bursts rising sharply over -60 dB silence)
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "a.wav"
            c.run_cmd([
                "ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(video_path),
                "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(wav),
            ], timeout=60)
            with wave.open(str(wav), "rb") as w:
                sr = w.getframerate()
                samples = array.array("h")
                samples.frombytes(w.readframes(w.getnframes()))
        win = sr // 200  # 5ms window
        beep_times: list[float] = []
        in_beep = False
        for i in range(0, len(samples) - win, win):
            peak = max(abs(s) for s in samples[i:i + win])
            if peak > 2500 and not in_beep:
                beep_times.append(i / float(sr))
                in_beep = True
            elif peak < 400:
                in_beep = False
        return flash_times, beep_times

    def test_av_sync_long_multi_segment_and_vfr_within_one_frame(self) -> None:
        """Regression for #9: loudnorm + multi-segment + VFR stays locked within 1 video frame at start/middle/end."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-sync-") as tmp_s:
            folder = Path(tmp_s)
            # Build a 6s clip with synchronized white flash + 1kHz 80ms beep at t=1.0s and t=4.5s,
            # encoded as VFR-like 24fps (and another clip at 29.97fps) so FPS conversion is exercised.
            for fname, src_fps in (("clip_24.mp4", "24"), ("clip_vfr.mp4", "29.97")):
                wav = folder / f"_{fname}.wav"
                sr = 48000
                buf = array.array("h", [0] * (sr * 6))
                for t0 in (1.0, 4.5):
                    for k in range(int(t0 * sr), int((t0 + 0.08) * sr)):
                        buf[k] = int(24000 * math.sin(2.0 * math.pi * 1000.0 * k / sr))
                with wave.open(str(wav), "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(sr)
                    w.writeframes(buf.tobytes())
                self._mk_clip(folder / fname, [
                    "-f", "lavfi", "-i",
                    f"color=c=black:s=320x180:d=6.0:r={src_fps},"
                    "drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='between(t,1.0,1.08)+between(t,4.5,4.58)'",
                    "-i", str(wav),
                    "-c:v", "libx264", "-g", "60", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k",
                ])
                wav.unlink()

            # Assemble 4 segments totaling 20s (>3s speech segments that previously lost 2.9s to loudnorm+-shortest).
            plan = {
                "width": 640,
                "height": 360,
                "fps": 30,
                "segments": [
                    {"kind": "speech", "source": "clip_24.mp4", "keep": [[0.0, 5.5]], "snap_cuts": False},
                    {"kind": "broll", "source": "clip_vfr.mp4", "start": 0.0, "end": 2.0},
                    {"kind": "speech", "source": "clip_vfr.mp4", "keep": [[0.0, 5.5]], "snap_cuts": False},
                    {"kind": "speech", "source": "clip_24.mp4", "keep": [[0.0, 5.5]], "snap_cuts": False},
                ],
            }
            (folder / "_edit").mkdir()
            (folder / "_edit" / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            rep = rmod.render_project(folder, draft=True)
            out = Path(rep["output"])

            # Total stream durations match tightly (no 2.9s truncation!).
            self.assertIsNotNone(rep["av_duration_diff"])
            self.assertLessEqual(rep["av_duration_diff"], 1.0 / 30.0 + 0.005)

            flashes, beeps = self._measure_flash_and_beep_times(out, fps=30)
            # Expect 7 flashes (2 in seg0, 1 in seg1 broll at t=1.0 muted, 2 in seg2, 2 in seg3) and 6 beeps (speech segs).
            speech_flashes = [f for f in flashes if not (5.5 <= f < 7.5)]
            self.assertEqual(len(speech_flashes), 6, f"flashes={flashes}")
            self.assertEqual(len(beeps), 6, f"beeps={beeps}")
            # Start, middle, and end pulses must each stay within 1 video frame (1/30s = 0.0333s).
            for ft, bt in zip(speech_flashes, beeps):
                self.assertLessEqual(abs(bt - ft), 1.0 / 30.0 + 0.005, f"drift at flash={ft:.3f}s beep={bt:.3f}s")

            # Verify that an internally shifted middle pulse is detected even when total stream lengths match.
            shifted = folder / "_edit" / "shifted_middle.mp4"
            self._mk_clip(shifted, [
                "-f", "lavfi", "-i",
                "color=c=black:s=320x180:d=4.0:r=30,"
                "drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='between(t,2.0,2.08)'",
                "-f", "lavfi", "-i", "sine=f=1000:d=4.0:r=48000",
                "-af", "volume='if(between(t,2.5,2.58),1,0)':eval=frame",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            s_info = c.probe_media(shifted)
            self.assertLessEqual(s_info["av_duration_diff"], 0.03)
            sf, sb = self._measure_flash_and_beep_times(shifted, fps=30)
            self.assertEqual(len(sf), 1)
            self.assertEqual(len(sb), 1)
            self.assertGreater(abs(sb[0] - sf[0]), 0.4)

    def test_joins_sheets_paginate_over_12_and_preserve_pairs_on_missing_frame(self) -> None:
        """Regression for #10: 16 transitions produce 2 sheets with 16 pairs; missing frame does not shift pairs."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-joins-") as tmp_s:
            tmp = Path(tmp_s)
            vid = tmp / "long.mp4"
            self._mk_clip(vid, [
                "-f", "lavfi", "-i", "testsrc2=s=320x180:d=20.0:r=30",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
            ])
            events = [
                {"timestamp": float(i), "kind": "segment_join", "label": f"j{i}"}
                for i in range(1, 17)
            ]
            res = vmod.build_joins_sheets(vid, events, tmp / "out_joins.jpg", per_sheet=12)
            self.assertEqual(len(res["sheets"]), 2)
            self.assertEqual(len(res["entries"]), 16)
            self.assertEqual(res["planned"], 16)
            self.assertEqual(res["rendered"], 16)
            self.assertEqual(res["missing_frames"], [])
            for sp in res["sheets"]:
                self.assertTrue(Path(sp).is_file())

            # Simulate one failed frame extraction (left side of transition #2): pairs must not shift.
            orig_run = c.run_cmd

            def flaky_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                if "-ss" in cmd and str(cmd[-1]).endswith("j_02_before.jpg"):
                    return subprocess.CompletedProcess(cmd, 1, "", "simulated extract error")
                return orig_run(cmd, **kwargs)  # type: ignore[arg-type]

            with patch.object(c, "run_cmd", side_effect=flaky_run):
                res2 = vmod.build_joins_sheets(vid, events[:4], tmp / "flaky_joins.jpg", per_sheet=12)
            self.assertEqual(len(res2["sheets"]), 1)
            self.assertEqual(len(res2["entries"]), 4)
            self.assertEqual(len(res2["missing_frames"]), 1)
            self.assertEqual(res2["missing_frames"][0]["timestamp"], 2.0)
            self.assertEqual(res2["missing_frames"][0]["side"], "before")
            self.assertFalse(res2["entries"][1]["before_ok"])
            self.assertTrue(res2["entries"][1]["after_ok"])
            self.assertTrue(res2["entries"][2]["before_ok"])

    def test_speech_boundary_asr_checks_separate_segments_and_over_15_cuts(self) -> None:
        """Regression for #11: ASR checks separate speech segment joins (no internal cuts), flags clipped word, no [:15] cap."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-asr-") as tmp_s:
            folder = Path(tmp_s)
            edit_dir = folder / "_edit"
            tr_dir = edit_dir / "transcripts"
            tr_dir.mkdir(parents=True)

            # Create two short speech clips with no internal cuts.
            for name in ("rev1.mp4", "rev2.mp4"):
                self._mk_clip(folder / name, [
                    "-f", "lavfi", "-i", "color=c=0x224466:s=320x180:d=2.0:r=30",
                    "-f", "lavfi", "-i", "sine=f=440:d=2.0", "-af", "volume=-16dB",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                ])
            (tr_dir / "rev1.json").write_text(json.dumps({
                "source": "rev1.mp4",
                "source_key": c.source_key(folder / "rev1.mp4"),
                "words": [
                    {"start": 0.2, "end": 0.8, "text": "Очень"},
                    {"start": 0.9, "end": 1.6, "text": "полезно"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            (tr_dir / "rev2.json").write_text(json.dumps({
                "source": "rev2.mp4",
                "source_key": c.source_key(folder / "rev2.mp4"),
                "words": [
                    {"start": 0.2, "end": 0.9, "text": "Спасибо"},
                    {"start": 1.0, "end": 1.7, "text": "врачу"},
                ],
            }, ensure_ascii=False), encoding="utf-8")

            plan = {
                "width": 640,
                "height": 360,
                "fps": 30,
                "segments": [
                    {"kind": "speech", "source": "rev1.mp4", "keep": [[0.0, 1.8]], "snap_cuts": False},
                    {"kind": "speech", "source": "rev2.mp4", "keep": [[0.0, 1.8]], "snap_cuts": False},
                ],
            }
            (edit_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            rep = rmod.render_project(folder, draft=True)

            # Stub ASR: simulate clipped last word ("полезно" missing at speech_boundary!)
            def fake_asr(_wav: Path, **_kw: object) -> dict[str, object]:
                return {"engine": "gigaam", "words": [{"start": 0.1, "end": 0.6, "text": "Очень"}, {"start": 0.7, "end": 1.2, "text": "Спасибо"}]}

            with patch.object(c, "transcribe_wav_words", side_effect=fake_asr):
                vrep = vmod.verify_render(Path(rep["output"]))
            kinds = [x["kind"] for x in vrep["speech_cut_recheck"]]
            self.assertEqual(kinds, ["speech_start", "speech_boundary", "speech_end"])
            boundary = next(x for x in vrep["speech_cut_recheck"] if x["kind"] == "speech_boundary")
            self.assertIn("полезно", boundary.get("missing_expected", []))
            self.assertEqual(vrep["status"], "warn")

            # Also verify >15 speech targets are ALL collected and checked (no silent [:15] cap).
            many_tl = [
                {
                    "index": i, "kind": "speech", "source": "rev1.mp4",
                    "start": float(i * 2), "end": float(i * 2 + 2),
                    "has_foreground_audio": True, "kept_ranges": [[0.0, 2.0]], "output_cuts": [],
                }
                for i in range(17)
            ]
            targets = vmod._collect_speech_targets(many_tl, {}, 34.0)
            # 1 start + 16 speech_boundary + 1 end = 18 checks (> 15)
            self.assertEqual(len(targets), 18)

    def test_contact_sheet_covers_full_duration_of_long_clip_and_lists_companion_docs(self) -> None:
        """Regression for #12 and #7: 260s clip sheet includes start (red), middle (green), and last quarter (blue)."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-longsheet-") as tmp_s:
            folder = Path(tmp_s)
            clip = folder / "long_masterclass.mp4"
            # Ultrafast 1fps low-res 260s clip: 0-86s red, 86-173s green, 173-260s blue.
            self._mk_clip(clip, [
                "-f", "lavfi", "-i", "color=c=0xff0000:s=160x90:d=86:r=1",
                "-f", "lavfi", "-i", "color=c=0x00ff00:s=160x90:d=87:r=1",
                "-f", "lavfi", "-i", "color=c=0x0000ff:s=160x90:d=87:r=1",
                "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
                "-map", "[v]", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            ])
            (folder / "notes.md").write_text("# Masterclass plan\n", encoding="utf-8")

            inv = smod.scan_folder(folder, no_transcribe=True)
            self.assertEqual(inv["companion_docs"], ["notes.md"])
            sheet_path = folder / inv["files"][0]["contact_sheet"]
            self.assertTrue(sheet_path.is_file())

            # Decode sheet to RGB24 and verify red, green, and blue regions are all present.
            raw = subprocess.run([
                "ffmpeg", "-hide_banner", "-v", "error", "-i", str(sheet_path),
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
            ], capture_output=True, check=True, timeout=30).stdout
            red_px = green_px = blue_px = 0
            for i in range(0, len(raw), 3):
                r_v, g_v, b_v = raw[i], raw[i + 1], raw[i + 2]
                if r_v > 180 and g_v < 70 and b_v < 70:
                    red_px += 1
                elif g_v > 180 and r_v < 70 and b_v < 70:
                    green_px += 1
                elif b_v > 180 and r_v < 70 and g_v < 70:
                    blue_px += 1
            self.assertGreater(red_px, 500, "Start of 4:20 clip missing from contact sheet")
            self.assertGreater(green_px, 500, "Middle of 4:20 clip missing from contact sheet")
            self.assertGreater(blue_px, 500, "Last quarter of 4:20 clip missing from contact sheet")

    def test_volume_dip_detection_flags_artificial_drop_and_ignores_natural_pause(self) -> None:
        """Regression for #13: catches localized attenuation while ignoring a natural silence pause."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-dip-") as tmp_s:
            folder = Path(tmp_s)
            edit_dir = folder / "_edit"
            edit_dir.mkdir()
            # Source speech: 0.3s sil | 2.0s speech | 1.2s natural pause | 3.2s speech | 0.3s sil (total 7.0s)
            src_wav = folder / "_src.wav"
            _write_test_wav(src_wav, [(0.3, -75), (2.0, -16), (1.2, -75), (3.2, -16), (0.3, -75)])
            self._mk_clip(folder / "talk.mp4", [
                "-f", "lavfi", "-i", "color=c=0x112233:s=320x180:d=7.0:r=30",
                "-i", str(src_wav), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            src_wav.unlink()

            plan = {
                "width": 640, "height": 360, "fps": 30,
                "segments": [{"kind": "speech", "source": "talk.mp4", "keep": [[0.0, 7.0]], "snap_cuts": False}],
            }
            (edit_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            rep = rmod.render_project(folder, draft=True)
            out_ok = Path(rep["output"])
            v_ok = vmod.verify_render(out_ok, skip_asr=True)
            self.assertEqual(v_ok["volume_dips"], [], f"Natural pause should not trigger dip: {v_ok['volume_dips']}")

            # Create a dipped render: attenuate 4.2s..5.8s by -16 dB (inside active speech).
            out_dipped = edit_dir / "dipped.mp4"
            self._mk_clip(out_dipped, [
                "-i", str(out_ok), "-c:v", "copy",
                "-af", "volume='if(between(t,4.2,5.8),0.15,1.0)':eval=frame",
                "-c:a", "aac", "-b:a", "192k",
            ])
            manifest_copy = edit_dir / "dipped.manifest.json"
            manifest_copy.write_text(Path(rep["manifest"]).read_text(encoding="utf-8"), encoding="utf-8")
            v_dip = vmod.verify_render(out_dipped, skip_asr=True)
            self.assertEqual(len(v_dip["volume_dips"]), 1, f"Expected 1 dip, got {v_dip['volume_dips']}")
            dip_range = v_dip["volume_dips"][0]["range"]
            self.assertGreaterEqual(dip_range[0], 3.8)
            self.assertLessEqual(dip_range[1], 6.2)
            self.assertEqual(v_dip["checks"]["volume_dips"]["status"], "warn")
            self.assertEqual(v_dip["status"], "incomplete")  # --skip-asr takes precedence

    def test_audio_only_cache_fingerprint_reuses_on_music_change_and_invalidates_on_keep_or_file_change(self) -> None:
        """Regression for #14: --audio-only reuses cache for music tweaks, rebuilds on keep or file replacement."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-cache-") as tmp_s:
            folder = Path(tmp_s)
            self._mk_clip(folder / "sp.mp4", [
                "-f", "lavfi", "-i", "color=c=0x336699:s=320x180:d=4.0:r=30",
                "-f", "lavfi", "-i", "sine=f=440:d=4.0", "-af", "volume=-16dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            self._mk_clip(folder / "bg.mp3", [
                "-f", "lavfi", "-i", "sine=f=220:d=5.0", "-af", "volume=-16dB",
                "-c:a", "libmp3lame", "-q:a", "4",
            ])
            edit_dir = folder / "_edit"
            edit_dir.mkdir()
            plan = {
                "width": 640, "height": 360, "fps": 30,
                "music": {"source": "bg.mp3", "speech_db": -18.0},
                "segments": [{"kind": "speech", "source": "sp.mp4", "keep": [[0.2, 2.2]], "snap_cuts": False}],
            }
            (edit_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            r1 = rmod.render_project(folder, draft=True)
            self.assertFalse(r1["cache_reused"])

            # 1. Change only music -> must reuse picture cache.
            plan["music"]["speech_db"] = -22.0
            (edit_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            r2 = rmod.render_project(folder, draft=True, audio_only=True)
            self.assertTrue(r2["cache_reused"])
            self.assertAlmostEqual(r2["duration"], r1["duration"], places=2)

            # 2. Change keep range -> must invalidate cache and rebuild.
            plan["segments"][0]["keep"] = [[0.2, 3.5]]
            (edit_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            r3 = rmod.render_project(folder, draft=True, audio_only=True)
            self.assertFalse(r3["cache_reused"])
            self.assertIsNotNone(r3["cache_invalidation_reason"])
            self.assertGreater(r3["duration"], r2["duration"] + 1.0)

            # 3. Replace source file under the same name -> must invalidate cache and rebuild.
            self._mk_clip(folder / "sp.mp4", [
                "-f", "lavfi", "-i", "color=c=0x993333:s=320x180:d=4.5:r=30",
                "-f", "lavfi", "-i", "sine=f=520:d=4.5", "-af", "volume=-16dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            r4 = rmod.render_project(folder, draft=True, audio_only=True)
            self.assertFalse(r4["cache_reused"])

    def test_verify_distinguishes_incomplete_and_fail_statuses(self) -> None:
        """Regression for #15: missing manifest, --skip-asr, ASR failure, and A/V duration mismatch never report ok."""
        with tempfile.TemporaryDirectory(prefix="x9-vedit-status-") as tmp_s:
            folder = Path(tmp_s)
            edit_dir = folder / "_edit"
            edit_dir.mkdir()
            # 1. Missing manifest -> incomplete (never ok)
            bare = edit_dir / "bare.mp4"
            self._mk_clip(bare, [
                "-f", "lavfi", "-i", "color=c=0x111111:s=320x180:d=2.0:r=30",
                "-f", "lavfi", "-i", "sine=f=440:d=2.0", "-af", "volume=-16dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            rep_no_man = vmod.verify_render(bare)
            self.assertEqual(rep_no_man["status"], "incomplete")
            self.assertEqual(rep_no_man["checks"]["manifest"]["status"], "missing")
            self.assertEqual(rep_no_man["checks"]["manual_review"]["status"], "not_performed")

            # 2. Large video/audio duration mismatch -> fail
            desynced = edit_dir / "desynced.mp4"
            self._mk_clip(desynced, [
                "-f", "lavfi", "-i", "color=c=0x111111:s=320x180:d=4.0:r=30",
                "-f", "lavfi", "-i", "sine=f=440:d=2.0", "-af", "volume=-16dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            rep_desync = vmod.verify_render(desynced)
            self.assertEqual(rep_desync["status"], "fail")
            self.assertEqual(rep_desync["checks"]["av_sync"]["status"], "fail")

            # 3. ASR failure -> fail; --skip-asr -> incomplete
            self._mk_clip(folder / "s.mp4", [
                "-f", "lavfi", "-i", "color=c=0x222222:s=320x180:d=2.5:r=30",
                "-f", "lavfi", "-i", "sine=f=440:d=2.5", "-af", "volume=-16dB",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            ])
            plan = {
                "width": 640, "height": 360, "fps": 30,
                "segments": [{"kind": "speech", "source": "s.mp4", "keep": [[0.0, 2.5]], "snap_cuts": False}],
            }
            (edit_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            r = rmod.render_project(folder, draft=True)
            out_p = Path(r["output"])

            rep_skip = vmod.verify_render(out_p, skip_asr=True)
            self.assertEqual(rep_skip["status"], "incomplete")
            self.assertEqual(rep_skip["checks"]["speech_asr"]["status"], "skipped")

            with patch.object(c, "transcribe_wav_words", side_effect=RuntimeError("asr crashed")):
                rep_asr_fail = vmod.verify_render(out_p)
            self.assertEqual(rep_asr_fail["status"], "fail")
            self.assertEqual(rep_asr_fail["checks"]["speech_asr"]["status"], "fail")

    def test_publish_exclusive_falls_back_when_hardlinks_unsupported_and_never_overwrites(self) -> None:
        import errno as _errno
        with tempfile.TemporaryDirectory(prefix="x9-vedit-exfat-") as tmp_s:
            tmp = Path(tmp_s)
            src = tmp / "staged.mp4"
            dest = tmp / "out.mp4"
            src.write_bytes(b"video-payload")
            with patch.object(c.os, "link", side_effect=OSError(_errno.ENOTSUP, "Operation not supported")):
                c.publish_exclusive(src, dest)
                self.assertEqual(dest.read_bytes(), b"video-payload")
                src.write_bytes(b"other-payload")
                with self.assertRaises(FileExistsError):
                    c.publish_exclusive(src, dest)
                self.assertEqual(dest.read_bytes(), b"video-payload")


if __name__ == "__main__":
    unittest.main()
