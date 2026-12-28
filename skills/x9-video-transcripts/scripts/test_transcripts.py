#!/usr/bin/env python3
"""Regression tests for transcripts.py. Run: python3 test_transcripts.py

End-to-end cases replace ffmpeg, ffprobe, and both recognizers with stub scripts, so no model runs.
"""
import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transcripts as t  # noqa: E402

SRT = """1
00:00:01,000 --> 00:00:04,500
Всем привет.

2
00:01:02,250 --> 00:01:05,000
Ёлка стоит
у окна.

3
01:00:00,000 --> 01:00:02,000
Финал.
"""

STUB_FFMPEG = """#!/bin/sh
# last argument is the output wav; fail for inputs named *noaudio*
[ -n "$X9_STUB_FFMPEG_LOG" ] && printf '%s\n' "$*" >> "$X9_STUB_FFMPEG_LOG"
case "$*" in *noaudio*) echo "Output file does not contain any stream" >&2; exit 1;; esac
for a; do out="$a"; done
printf 'RIFF' > "$out"
"""
STUB_FFPROBE = "#!/bin/sh\necho 12.5\n"
STUB_GIGAAM = """#!/bin/sh
echo "run: ok"
case "$2" in
  *silero*)
    if [ -n "$X9_STUB_EMPTY" ]; then echo 'speech segments: 0'; exit 0; fi
    echo 'speech segments: 1'
    echo '  segment: 0 start=0 end=64000 t0=0.000 t1=4.000'
    exit 0;;
esac
echo "$*" >> "$X9_STUB_LOG"
if [ -n "$X9_STUB_FAIL" ]; then echo "broken model" >&2; exit 3; fi
echo 'tokens: 5'
echo '  [   0.00 ->    0.20] p=0.000 ▁Простран'
echo '  [   0.25 ->    0.50] p=0.000 ствус'
echo '  [   1.00 ->    2.00] p=0.000 ▁пришёл.'
echo '  [   2.00 ->    4.00] p=0.000 ▁Конец.'
echo '  [   9.00 ->    9.50] p=0.000 ▁Хм.'
"""
STUB_WHISPER = """#!/bin/sh
[ -n "$X9_STUB_WHISPER_LOG" ] && printf '%s\n' "$*" >> "$X9_STUB_WHISPER_LOG"
lang=""
while [ $# -gt 0 ]; do
  case "$1" in -of) base="$2"; shift;; -l) lang="$2"; shift;; esac
  shift
done
echo "$base" >> "$X9_STUB_LOG"
if [ -n "$X9_STUB_FAIL" ]; then echo "error: unknown argument --vad" >&2; exit 3; fi
[ "$lang" = auto ] && echo "auto-detected language: ru (p = 0.99)" >&2
if [ -n "$X9_STUB_EMPTY" ]; then : > "$base.srt"; exit 0; fi
cat > "$base.srt" <<'SRT'
1
00:00:00,000 --> 00:00:02,000
Пространствус пришёл.

2
00:00:02,000 --> 00:00:04,000
Конец.
SRT
"""


def write_exec(path: Path, body: str) -> None:
    path.write_text(body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


class Pure(unittest.TestCase):
    def test_parse_srt_joins_multiline_text_and_ignores_indexes(self):
        segs = t.parse_srt(SRT)
        self.assertEqual([s[2] for s in segs], ["Всем привет.", "Ёлка стоит у окна.", "Финал."])
        self.assertAlmostEqual(segs[1][0], 62.25)
        self.assertEqual(segs[2][0], 3600.0)

    def test_txt_has_source_header_and_hour_timestamps(self):
        txt = t.segments_to_txt(t.parse_srt(SRT), Path("/v/clip.mp4"), "ru").splitlines()
        self.assertEqual(txt[0], "# source: /v/clip.mp4")
        self.assertEqual(txt[3], "[00:01:02] Ёлка стоит у окна.")
        self.assertEqual(txt[4], "[01:00:00] Финал.")

    def test_output_base_sidecar_and_mirror(self):
        root = Path("/videos")
        src = Path("/videos/2026/trip.final.mp4")
        self.assertEqual(t.output_base(src, root, None), Path("/videos/2026/trip.final"))
        self.assertEqual(t.output_base(src, root, Path("/lib")), Path("/lib/2026/trip.final"))

    def test_search_normalizes_yo_and_matches_phrase_split_across_lines(self):
        lines = t.segments_to_txt(t.parse_srt(SRT), Path("/v/a.mp4"), "ru").splitlines()
        stamps = lambda q: [lines[i][:10] for i in t.search_lines(lines, q)]
        self.assertEqual(stamps("елка"), ["[00:01:02]"])
        self.assertEqual(stamps("привет ёлка"), ["[00:00:01]"])
        self.assertEqual(stamps("отсутствует"), [])

    def test_search_finds_inflected_forms(self):
        lines = ["[00:00:05] Мы жили в загородном доме.", "[00:00:09] Потом уехали."]
        self.assertEqual(t.search_lines(lines, "загородный дом"), [0])

    def test_txt_includes_optional_model_header(self):
        txt = t.segments_to_txt(t.parse_srt(SRT), Path("/v/clip.mp4"), "ru", model="ggml-large-v3-turbo-q8_0.bin").splitlines()
        self.assertEqual(txt[:3], [
            "# source: /v/clip.mp4",
            "# language: ru",
            "# model: ggml-large-v3-turbo-q8_0.bin",
        ])
        self.assertEqual(txt[3], "[00:00:01] Всем привет.")

    def test_search_fuzzy_matches_misspelled_proper_names_only_when_enabled(self):
        lines = [
            "# source: /v/talk.mp4",
            "# language: ru",
            "[00:00:01] Мы развернули Кюбернетес на сервере.",
            "[00:00:05] И обсудили Вархамер.",
        ]
        self.assertEqual(t.search_lines(lines, "Кубернетис", fuzzy=False), [])
        self.assertEqual(t.search_lines(lines, "Кубернетис", fuzzy=True), [2])
        self.assertEqual(t.search_lines(lines, "Вархаммер", fuzzy=False), [])
        self.assertEqual(t.search_lines(lines, "Вархаммер", fuzzy=True), [3])
        self.assertEqual(t.search_lines(lines, "кот", fuzzy=True), [])
        self.assertEqual(t.search_lines(lines, "   ", fuzzy=False), [])
        self.assertEqual(t.search_lines(lines, "   ", fuzzy=True), [])

    def test_find_repeated_segments_detects_loops_and_ignores_short_replies(self):
        self.assertIsNone(t.find_repeated_segments([
            (0.0, 1.0, "Да."), (1.0, 2.0, "Да."), (2.0, 3.0, "Да."), (3.0, 4.0, "Да."),
        ]))
        self.assertIsNone(t.find_repeated_segments([
            (0.0, 2.0, "Спасибо за просмотр."), (2.0, 4.0, "Спасибо за просмотр."),
        ]))
        self.assertEqual(
            t.find_repeated_segments([
                (0.0, 2.0, "Начало."),
                (62.0, 64.0, "Спасибо за просмотр!"),
                (64.0, 66.0, "спасибо за просмотр."),
                (66.0, 68.0, "Спасибо за просмотр"),
                (68.0, 70.0, "Спасибо за просмотр."),
                (70.0, 72.0, "Дальше."),
            ]),
            ("00:01:02", 4),
        )
        self.assertEqual(
            t.find_repeated_segments([
                (5.0, 6.0, "Ёжикиёжики"), (6.0, 7.0, "ежикиежики"), (7.0, 8.0, "Ёжикиёжики."),
            ]),
            ("00:00:05", 3),
        )


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.tmp = Path(self._temporary.name)
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        write_exec(bin_dir / "ffmpeg", STUB_FFMPEG)
        write_exec(bin_dir / "ffprobe", STUB_FFPROBE)
        write_exec(bin_dir / "whisper-cli", STUB_WHISPER)
        write_exec(bin_dir / "transcribe-cli", STUB_GIGAAM)
        models = self.tmp / "models"
        models.mkdir()
        for name, _url in t.MODELS.values():
            (models / name).write_text("stub")
        self.log = self.tmp / "calls.log"
        self.env = mock_env({
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "X9_TRANSCRIPTS_MODELS": str(models),
            "X9_STUB_LOG": str(self.log),
            "X9_WHISPER_CLI": "",
            "X9_TRANSCRIBE_CLI": "",
        })
        self.env.__enter__()
        self.videos = self.tmp / "videos"
        (self.videos / "day2").mkdir(parents=True)
        (self.videos / ".hidden").mkdir()
        for rel in ("a.mp4", "day2/b.mov", "day2/noaudio.mp4", ".hidden/c.mp4", "notes.txt"):
            (self.videos / rel).write_text("x")

    def tearDown(self):
        try:
            self.env.__exit__(None, None, None)
        finally:
            self._temporary.cleanup()

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = t.main(list(argv))
        return code, out.getvalue()

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_default_uses_gigaam_silero_and_original_times(self):
        (self.tmp / "models" / t.MODELS["whisper"][0]).unlink()
        with mock_env({"X9_WHISPER_CLI": "missing-whisper"}):
            code, report = self.call("check")
            self.assertEqual((code, json.loads(report)["engine"]), (0, "gigaam"))
            code, _ = self.call("run", str(self.videos / "a.mp4"), "--max-line-len", "12")
        self.assertEqual(code, 0)
        self.assertIn("--timestamps token", self.calls()[0])
        self.assertIn("# model: " + t.MODELS["gigaam"][0], (self.videos / "a.transcript.txt").read_text())
        cues = t.parse_srt((self.videos / "a.transcript.srt").read_text())
        self.assertEqual(cues, [(0, .5, "Пространствус"), (1, 2, "пришёл."), (2, 4, "Конец.")])

    def test_engine_selection_and_model_compatibility(self):
        source = str(self.videos / "a.mp4")
        for args, engine in [(["--lang", "ru"], "gigaam"), (["--lang", "en"], "gigaam"),
                             (["--lang", "de"], "whisper"), (["--lang", "auto"], "whisper"),
                             (["--model", str(self.tmp / "models" / t.MODELS["whisper"][0])], "whisper")]:
            code, _ = self.call("run", source, "--force", *args)
            self.assertEqual(code, 0)
            self.assertIn(t.MODELS[engine][0], (self.videos / "a.transcript.txt").read_text())
        for args in [["--engine", "gigaam", "--lang", "fr"], ["--engine", "gigaam", "--prompt", "x"],
                     ["--engine", "whisper", "--model", "other.gguf"]]:
            with self.assertRaises(SystemExit):
                self.call("run", source, *args)

    def test_no_hidden_fallback_and_no_missing_timestamp_publication(self):
        with mock_env({"X9_TRANSCRIBE_CLI": "missing-transcribe-cli"}):
            code, out = self.call("run", str(self.videos))
            self.assertEqual((code, json.loads(out)["missing"]), (2, ["transcribe-cli"]))
        write_exec(self.tmp / "bin" / "transcribe-cli", STUB_GIGAAM.replace("tokens: 5", "tokens: 6"))
        code, out = self.call("run", str(self.videos / "a.mp4"))
        self.assertEqual((code, json.loads(out)["status"]), (1, "partial"))
        self.assertFalse((self.videos / "a.transcript.srt").exists())

    def test_gigaam_no_vad_and_silence(self):
        source = str(self.videos / "a.mp4")
        with mock_env({"X9_STUB_EMPTY": "1"}):
            self.assertEqual(self.call("run", source)[0], 0)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.call("run", source, "--no-vad", "--force")[0], 0)
        self.assertIn("[00:00:09] Хм.", (self.videos / "a.transcript.txt").read_text())

    def test_batch_writes_sidecars_continues_after_failure_and_resumes(self):
        code, out = self.call("run", str(self.videos), "--lang", "ru")
        summary = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual((summary["files"], summary["done"], summary["skipped"]), (3, 2, 0))
        self.assertIn("noaudio.mp4", summary["failed"][0]["file"])
        txt = (self.videos / "day2" / "b.transcript.txt").read_text()
        self.assertIn("[00:00:00] Пространствус пришёл.", txt)
        self.assertTrue((self.videos / "a.transcript.srt").exists())
        self.assertFalse((self.videos / ".hidden" / "c.transcript.txt").exists())
        self.assertEqual(len(self.calls()), 2)

        code, out = self.call("run", str(self.videos))
        summary = json.loads(out)
        self.assertEqual((summary["done"], summary["skipped"], len(summary["failed"])), (0, 2, 1))
        self.assertEqual(len(self.calls()), 2, "current outputs must not be re-transcribed")

    def test_changed_source_and_force_retranscribe(self):
        self.call("run", str(self.videos / "a.mp4"))
        future = time.time() + 5
        os.utime(self.videos / "a.mp4", (future, future))
        self.call("run", str(self.videos / "a.mp4"))
        self.call("run", str(self.videos / "a.mp4"), "--force")
        self.assertEqual(len(self.calls()), 3)

    def test_source_changed_during_recognition_preserves_previous_outputs(self):
        source = self.videos / "a.mp4"
        self.call("run", str(source))
        srt = self.videos / "a.transcript.srt"
        txt = self.videos / "a.transcript.txt"
        previous_srt, previous_txt = srt.read_bytes(), txt.read_bytes()
        real_run = t.subprocess.run

        def change_source_after_recognition(command, **kwargs):
            result = real_run(command, **kwargs)
            if "--timestamps" in command:
                source.write_bytes(b"recording changed while recognition was running")
            return result

        with patch.object(t.subprocess, "run", side_effect=change_source_after_recognition):
            code, out = self.call("run", str(source), "--force")

        summary = json.loads(out)
        self.assertEqual((code, summary["done"]), (1, 0), out)
        self.assertIn("source changed during transcription", summary["failed"][0]["error"])
        self.assertEqual((srt.read_bytes(), txt.read_bytes()), (previous_srt, previous_txt))
        self.assertEqual(list(self.videos.glob(".x9-transcript-*.part")), [])

    def test_out_dir_mirrors_layout_and_reports_collisions(self):
        lib = self.tmp / "lib"
        (self.tmp / "other").mkdir()
        (self.tmp / "other" / "a.mp4").write_text("x")
        code, out = self.call("run", str(self.videos / "a.mp4"), str(self.tmp / "other" / "a.mp4"), "--out", str(lib))
        summary = json.loads(out)
        self.assertEqual((code, summary["done"], summary["status"]), (1, 1, "partial"))
        self.assertEqual(len(summary["collisions"]), 1)
        self.assertTrue((lib / "a.transcript.txt").exists())
        self.assertFalse((self.videos / "a.transcript.txt").exists())

        self.call("run", str(self.videos), "--out", str(lib))
        self.assertTrue((lib / "day2" / "b.transcript.srt").exists())

    def test_symlinked_source_gets_transcript_beside_the_link(self):
        links = self.tmp / "links"
        links.mkdir()
        (links / "alias.mp4").symlink_to(self.videos / "a.mp4")
        self.call("run", str(links))
        self.assertTrue((links / "alias.transcript.txt").exists())
        self.assertFalse((self.videos / "a.transcript.txt").exists())

    def test_case_insensitive_collision_is_reported_not_skipped(self):
        d = self.tmp / "case"
        d.mkdir()
        (d / "Clip.MP4").write_text("x")
        (d / "clip.mov").write_text("x")
        code, out = self.call("run", str(d))
        summary = json.loads(out)
        self.assertEqual((code, summary["done"], summary["skipped"]), (1, 1, 0))
        self.assertEqual(len(summary["collisions"]), 1)

    def test_explicit_file_with_unlisted_extension_is_transcribed(self):
        f = self.tmp / "memo.xyz"
        f.write_text("x")
        code, out = self.call("run", str(f), "--lang", "auto")
        self.assertEqual((code, json.loads(out)["done"]), (0, 1))
        self.assertIn("# language: ru", (self.tmp / "memo.transcript.txt").read_text())

    def test_long_source_name_with_valid_sidecar_names_is_transcribed(self):
        stem = "a" * (252 - len(t.SRT_SUFFIX))
        source = self.videos / (stem + ".mp4")
        source.write_bytes(b"source recording")

        code, out = self.call("run", str(source))

        self.assertEqual((code, json.loads(out)["done"]), (0, 1), out)
        self.assertEqual(source.read_bytes(), b"source recording")
        for suffix in (t.SRT_SUFFIX, t.TXT_SUFFIX):
            self.assertIn("Пространствус", (self.videos / (stem + suffix)).read_text())
        self.assertEqual(list(self.videos.glob("*.part")), [])

    def test_folder_without_media_is_an_error(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        code, out = self.call("run", str(empty))
        self.assertEqual((code, json.loads(out)["status"]), (2, "no_media"))

    def test_unwritable_output_fails_before_recognition(self):
        ro = self.tmp / "ro"
        ro.mkdir()
        (ro / "a.mp4").write_text("x")
        ro.chmod(0o555)
        try:
            code, out = self.call("run", str(ro))
        finally:
            ro.chmod(0o755)
        self.assertEqual(code, 1)
        self.assertIn("not writable", json.loads(out)["failed"][0]["error"])
        self.assertEqual(self.calls(), [])

    def test_repeated_recognizer_error_aborts_batch(self):
        d = self.tmp / "three"
        d.mkdir()
        for name in ("1.mp4", "2.mp4", "3.mp4"):
            (d / name).write_text("x")
        with mock_env({"X9_STUB_FAIL": "1"}):
            code, out = self.call("run", str(d))
        summary = json.loads(out)
        self.assertEqual((code, summary["status"], len(summary["failed"])), (1, "aborted", 2))
        self.assertEqual(len(summary["not_attempted"]), 1)
        self.assertEqual(len(self.calls()), 2)

    def test_nonrecognizer_failure_breaks_repeated_error_sequence(self):
        folder = self.tmp / "interrupted-error-sequence"
        folder.mkdir()
        for name in ("1.mp4", "2-noaudio.mp4", "3.mp4", "4.mp4"):
            (folder / name).write_text("media")
        with mock_env({"X9_STUB_FAIL": "1"}):
            code, out = self.call("run", str(folder))
        summary = json.loads(out)
        self.assertEqual((code, summary["status"], len(summary["failed"])), (1, "aborted", 4))
        self.assertEqual(summary["not_attempted"], [])
        self.assertTrue(summary["failed"][-1]["file"].endswith("4.mp4"))

    def test_no_speech_is_reported(self):
        with mock_env({"X9_STUB_EMPTY": "1"}):
            code, out = self.call("run", str(self.videos / "a.mp4"))
        summary = json.loads(out)
        self.assertEqual((code, summary["done"], len(summary["no_speech"])), (0, 1, 1))

    def test_file_inside_folder_argument_keeps_folder_layout(self):
        lib = self.tmp / "lib"
        self.call("run", str(self.videos / "day2" / "b.mov"), str(self.videos), "--out", str(lib))
        self.assertTrue((lib / "day2" / "b.transcript.txt").exists())
        self.assertFalse((lib / "b.transcript.txt").exists())

    def test_search_without_transcripts_is_an_error(self):
        code, _out = self.call("search", "что-то", str(self.videos))
        self.assertEqual(code, 2)
        code, _out = self.call("search", "что-то", str(self.tmp / "missing"))
        self.assertEqual(code, 2)

    def test_missing_dependency_stops_before_any_work(self):
        with mock_env({"X9_TRANSCRIPTS_MODELS": str(self.tmp / "nomodels")}):
            code, out = self.call("run", str(self.videos))
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["status"], "setup_required")
        self.assertEqual(self.calls(), [])

    def test_separate_runs_into_one_library_do_not_overwrite(self):
        lib = self.tmp / "lib"
        for year in ("2025", "2026"):
            (self.tmp / year).mkdir()
            (self.tmp / year / "intro.mp4").write_text("x")
        self.call("run", str(self.tmp / "2025"), "--out", str(lib))
        for extra in ((), ("--force",)):
            code, out = self.call("run", str(self.tmp / "2026"), "--out", str(lib), *extra)
            summary = json.loads(out)
            self.assertEqual((code, summary["done"], len(summary["collisions"])), (1, 0, 1))
        self.assertIn("/2025/intro.mp4", (lib / "intro.transcript.txt").read_text().splitlines()[0])
        self.assertEqual(len(self.calls()), 1)

    def test_output_cannot_replace_an_explicit_source_with_unlisted_extension(self):
        second = self.videos / "a.transcript.srt"
        second.write_bytes(b"user recording with an unlisted extension")
        before = second.read_bytes()
        code, out = self.call("run", str(self.videos / "a.mp4"), str(second))
        summary = json.loads(out)
        self.assertEqual(second.read_bytes(), before)
        self.assertEqual((code, len(summary["collisions"])), (1, 1))
        self.assertIn("overwrite", summary["collisions"][0]["error"])

    def test_output_hard_links_to_supplied_sources_are_collisions(self):
        for suffix in (t.SRT_SUFFIX, t.TXT_SUFFIX):
            with self.subTest(suffix=suffix):
                folder = self.tmp / suffix.replace(".", "_")
                folder.mkdir()
                source, other = folder / "clip.mp4", folder / "other.mp4"
                source.write_bytes(b"first recording")
                other.write_bytes(b"second recording")
                destination = folder / ("clip" + suffix)
                os.link(other, destination)
                code, out = self.call("run", str(source), str(other))
                summary = json.loads(out)
                self.assertEqual(source.read_bytes(), b"first recording")
                self.assertEqual(other.read_bytes(), b"second recording")
                self.assertEqual((code, len(summary["collisions"])), (1, 1))
                self.assertIn("overwrite", summary["collisions"][0]["error"])

    def test_existing_temporary_outputs_and_their_targets_are_preserved(self):
        for suffix in (t.SRT_SUFFIX, t.TXT_SUFFIX):
            for kind in ("file", "symlink", "hardlink"):
                with self.subTest(suffix=suffix, kind=kind):
                    folder = self.tmp / (suffix + kind)
                    folder.mkdir()
                    source = folder / "clip.mp4"
                    source.write_bytes(b"source recording")
                    unrelated = folder / "unrelated.mov"
                    unrelated.write_bytes(b"unrelated recording")
                    temporary = folder / ("clip" + suffix + ".part")
                    if kind == "symlink":
                        temporary.symlink_to(unrelated)
                    elif kind == "hardlink":
                        os.link(unrelated, temporary)
                    else:
                        temporary.write_bytes(b"user-owned partial file")
                    before, inode = temporary.read_bytes(), temporary.lstat().st_ino

                    code, out = self.call("run", str(source))

                    self.assertEqual((code, json.loads(out)["done"]), (0, 1))
                    self.assertEqual(source.read_bytes(), b"source recording")
                    self.assertEqual(unrelated.read_bytes(), b"unrelated recording")
                    self.assertTrue(temporary.exists())
                    self.assertEqual(temporary.read_bytes(), before)
                    self.assertEqual(temporary.lstat().st_ino, inode)
                    self.assertEqual(temporary.is_symlink(), kind == "symlink")
                    self.assertIn("Пространствус", (folder / ("clip" + suffix)).read_text())

    def test_output_links_are_replaced_without_changing_their_targets(self):
        for suffix in (t.SRT_SUFFIX, t.TXT_SUFFIX):
            for kind in ("symlink", "hardlink"):
                with self.subTest(suffix=suffix, kind=kind):
                    folder = self.tmp / (suffix + kind)
                    folder.mkdir()
                    source, unrelated = folder / "clip.mp4", folder / "unrelated.mov"
                    source.write_bytes(b"source recording")
                    unrelated.write_bytes(b"unrelated recording")
                    destination = folder / ("clip" + suffix)
                    if kind == "symlink":
                        destination.symlink_to(unrelated)
                    else:
                        os.link(unrelated, destination)

                    code, out = self.call("run", str(source), "--force")

                    self.assertEqual((code, json.loads(out)["done"]), (0, 1))
                    self.assertEqual(unrelated.read_bytes(), b"unrelated recording")
                    self.assertEqual(source.read_bytes(), b"source recording")
                    self.assertFalse(destination.is_symlink())
                    self.assertFalse(os.path.samefile(destination, unrelated))
                    self.assertIn("Пространствус", destination.read_text())

    def test_failed_publication_preserves_user_files_and_resumes_consistently(self):
        replace = os.replace
        for suffix, done, skipped, phrase in (
            (t.SRT_SUFFIX, 0, 1, "Пространствус пришёл."),
            (t.TXT_SUFFIX, 1, 0, "Новая расшифровка."),
        ):
            with self.subTest(suffix=suffix):
                folder = self.tmp / suffix
                folder.mkdir()
                source = folder / "clip.mp4"
                source.write_bytes(b"source recording")
                write_exec(self.tmp / "bin" / "transcribe-cli", STUB_GIGAAM)
                code, out = self.call("run", str(source))
                self.assertEqual((code, json.loads(out)["done"]), (0, 1))
                destination = folder / ("clip" + suffix)
                previous = destination.read_bytes()
                old_partial = folder / (destination.name + ".part")
                old_partial.write_bytes(b"user-owned partial file")
                write_exec(self.tmp / "bin" / "transcribe-cli",
                           STUB_GIGAAM.replace("Простран", "Но").replace("ствус", "вая").replace("пришёл", "расшифровка"))

                def fail_selected_publication(src, dest):
                    if dest == destination:
                        raise OSError("publication denied")
                    return replace(src, dest)

                with patch.object(t.os, "replace", side_effect=fail_selected_publication):
                    code, out = self.call("run", str(source), "--force")

                self.assertEqual((code, json.loads(out)["status"]), (1, "partial"))
                self.assertIn("publication denied", json.loads(out)["failed"][0]["error"])
                self.assertEqual(destination.read_bytes(), previous)
                self.assertTrue(old_partial.exists())
                self.assertEqual(old_partial.read_bytes(), b"user-owned partial file")
                self.assertEqual(set(folder.glob("*.part")), {old_partial})

                code, out = self.call("run", str(source))
                summary = json.loads(out)
                self.assertEqual((code, summary["done"], summary["skipped"]), (0, done, skipped))
                for output_suffix in (t.SRT_SUFFIX, t.TXT_SUFFIX):
                    self.assertIn(phrase, (folder / ("clip" + output_suffix)).read_text())
                self.assertEqual(source.read_bytes(), b"source recording")
                self.assertEqual(old_partial.read_bytes(), b"user-owned partial file")
                self.assertEqual(set(folder.glob("*.part")), {old_partial})

    def test_moved_folder_stays_current_and_search_names_the_transcript(self):
        old = self.tmp / "old"
        old.mkdir()
        (old / "talk.mp4").write_text("x")
        self.call("run", str(old))
        new = self.tmp / "new"
        old.rename(new)
        code, out = self.call("run", str(new))
        self.assertEqual((code, json.loads(out)["skipped"]), (0, 1))
        code, out = self.call("search", "пространствус", str(new))
        self.assertTrue(out.startswith(f"{new / 'talk.transcript.txt'}\t"), out)

    def test_search_on_media_reads_its_transcript_and_rejects_other_files(self):
        self.call("run", str(self.videos / "a.mp4"))
        code, out = self.call("search", "пространствус", str(self.videos / "a.mp4"))
        self.assertEqual((code, out.count("\n")), (0, 1))
        for other in ("a.transcript.srt", "day2/b.mov"):
            code, _out = self.call("search", "пространствус", str(self.videos / other))
            self.assertEqual(code, 2, other)

    def test_missing_ffprobe_or_wrong_whisper_path_requires_setup(self):
        with mock_env({"X9_WHISPER_CLI": str(self.tmp / "nowhere" / "whisper-cli")}):
            code, out = self.call("run", str(self.videos), "--engine", "whisper")
        self.assertEqual((code, json.loads(out)["missing"]), (2, ["whisper-cli"]))
        partial_bin = self.tmp / "partial-bin"
        partial_bin.mkdir()
        for name in ("ffmpeg", "whisper-cli"):
            (partial_bin / name).symlink_to(self.tmp / "bin" / name)
        with mock_env({"PATH": str(partial_bin)}):
            code, out = self.call("run", str(self.videos), "--engine", "whisper")
        self.assertEqual((code, json.loads(out)["missing"]), (2, ["ffprobe"]))
        self.assertEqual(self.calls(), [])

    def test_search_prints_source_and_timestamp(self):
        self.call("run", str(self.videos / "a.mp4"))
        code, out = self.call("search", "пространствус", str(self.videos))
        self.assertEqual(code, 0)
        self.assertEqual(out.strip().splitlines(), [
            f"{self.videos / 'a.mp4'}\t[00:00:00] Пространствус пришёл.",
            "note: 2 media files have no current transcript beside them",
        ])

    def test_run_forwards_prompt_vad_stream_channel_max_line_len_and_records_model(self):
        ff_log = self.tmp / "ffmpeg.log"
        wh_log = self.tmp / "whisper.log"
        with mock_env({"X9_STUB_FFMPEG_LOG": str(ff_log), "X9_STUB_WHISPER_LOG": str(wh_log)}):
            code, out = self.call(
                "run", str(self.videos / "a.mp4"),
                "--lang", "ru",
                "--prompt", "Kubernetes, Whisper",
                "--vad-threshold", "0.3",
                "--stream", "1",
                "--channel", "right",
                "--max-line-len", "42",
            )
        self.assertEqual((code, json.loads(out)["done"]), (0, 1))
        ff_args = ff_log.read_text()
        self.assertIn("-nostdin", ff_args)
        self.assertIn("-map 0:a:1", ff_args)
        self.assertIn("-af pan=mono|c0=c1", ff_args)
        self.assertNotIn("-ac 1", ff_args)
        wh_args = wh_log.read_text()
        self.assertIn("--prompt Kubernetes, Whisper --carry-initial-prompt", wh_args)
        self.assertIn("-vt 0.3", wh_args)
        self.assertIn("-ml 42 -sow", wh_args)
        txt = (self.videos / "a.transcript.txt").read_text()
        self.assertIn("# model: ggml-large-v3-turbo-q8_0.bin", txt)
        self.assertEqual(t.recorded_source(self.videos / "a.transcript.txt"), self.videos / "a.mp4")

    def test_no_vad_omits_vad_flags_and_works_without_vad_model(self):
        (self.tmp / "models" / t.MODELS["vad"][0]).unlink()
        wh_log = self.tmp / "whisper-novad.log"
        with mock_env({"X9_STUB_WHISPER_LOG": str(wh_log)}):
            code, out = self.call("run", str(self.videos / "a.mp4"), "--no-vad", "--engine", "whisper")
        self.assertEqual((code, json.loads(out)["done"]), (0, 1))
        wh_args = wh_log.read_text()
        self.assertNotIn("--vad", wh_args)
        self.assertNotIn("-vm", wh_args)

    def test_subprocesses_receive_devnull_stdin(self):
        real_run = t.subprocess.run
        seen_stdin = []

        def record_stdin(command, **kwargs):
            seen_stdin.append((Path(command[0]).name, kwargs.get("stdin")))
            return real_run(command, **kwargs)

        with patch.object(t.subprocess, "run", side_effect=record_stdin):
            code, _out = self.call("run", str(self.videos / "a.mp4"))
        self.assertEqual(code, 0)
        self.assertEqual([name for name, _ in seen_stdin], ["ffprobe", "ffmpeg", "transcribe-cli", "transcribe-cli"])
        self.assertTrue(all(s is t.subprocess.DEVNULL for _, s in seen_stdin))

    def test_qta_is_discovered_and_batch_prints_eta_on_stderr(self):
        memos = self.tmp / "memos"
        memos.mkdir()
        (memos / "m1.qta").write_text("x")
        (memos / "m2.qta").write_text("x")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = t.main(["run", str(memos)])
        summary = json.loads(out.getvalue())
        self.assertEqual((code, summary["files"], summary["done"]), (0, 2, 2))
        self.assertIn("(ETA ~", err.getvalue())

    def test_search_fuzzy_and_context_merges_and_separates_spans(self):
        d = self.tmp / "ctx"
        d.mkdir()
        txt = d / "clip.transcript.txt"
        txt.write_text(
            "# source: /missing/clip.mp4\n"
            "# language: ru\n"
            "[00:00:01] Первая строка.\n"
            "[00:00:02] Про Кубернетес.\n"
            "[00:00:03] Третья строка.\n"
            "[00:00:04] Четвёртая строка.\n"
            "[00:00:05] Пятая строка.\n"
            "[00:00:06] Снова Кубернетес.\n"
            "[00:00:07] Седьмая строка.\n",
            encoding="utf-8",
        )
        code, out = self.call("search", "Кубернетис", str(d), "--fuzzy", "--context", "1")
        self.assertEqual(code, 0)
        lines = out.strip().splitlines()
        self.assertEqual(lines, [
            f"{txt}\t[00:00:01] Первая строка.",
            f"{txt}\t[00:00:02] Про Кубернетес.",
            f"{txt}\t[00:00:03] Третья строка.",
            "--",
            f"{txt}\t[00:00:05] Пятая строка.",
            f"{txt}\t[00:00:06] Снова Кубернетес.",
            f"{txt}\t[00:00:07] Седьмая строка.",
        ])

    def test_channel_right_rejects_mono_audio(self):
        write_exec(self.tmp / "bin" / "ffprobe", "#!/bin/sh\ncase \"$*\" in *stream=channels*) echo 1;; *) echo 12.5;; esac\n")
        code, out = self.call("run", str(self.videos / "a.mp4"), "--channel", "right")
        summary = json.loads(out)
        self.assertEqual((code, summary["done"]), (1, 0))
        self.assertIn("at least 2 audio channels", summary["failed"][0]["error"])
        self.assertEqual(self.calls(), [])

    def test_search_notes_missing_and_stale_media_including_on_truncated_output(self):
        d = self.tmp / "cov"
        d.mkdir()
        (d / "one.mp4").write_text("x")
        (d / "two.mp4").write_text("x")
        self.call("run", str(d))
        # All media current: no note.
        code, out = self.call("search", "пространствус", str(d))
        self.assertEqual(code, 0)
        self.assertNotIn("note:", out)

        # Make two.mp4 stale and verify singular wording + deduplication across overlapping paths.
        future = time.time() + 5
        os.utime(d / "two.mp4", (future, future))
        rel_d = os.path.relpath(d, os.getcwd())
        code, out = self.call("search", "отсутствует", str(d), rel_d)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip().splitlines(), [
            "no matches in 2 transcripts",
            "note: 1 media file has no current transcript beside it",
        ])

        # Add three.mp4 without a transcript and check plural + truncated paths.
        (d / "three.mp4").write_text("x")

        code, out = self.call("search", "отсутствует", str(d))
        self.assertEqual(code, 0)
        self.assertEqual(out.strip().splitlines(), [
            "no matches in 2 transcripts",
            "note: 2 media files have no current transcript beside them",
        ])

        for extra in (("--max", "1"), ("--max", "1", "--context", "1")):
            code, out = self.call("search", "пространствус", str(d), *extra)
            self.assertEqual(code, 0)
            lines = out.strip().splitlines()
            self.assertEqual(lines[-2:], [
                "... more matches; raise --max to see them",
                "note: 2 media files have no current transcript beside them",
            ])

    def test_unknown_sidecars_require_force_and_new_pair_resumes(self):
        source = self.videos / "a.mp4"
        for suffix in (t.SRT_SUFFIX, t.TXT_SUFFIX):
            dest = self.videos / ("a" + suffix)
            dest.write_text("user data")
            code, out = self.call("run", str(source))
            self.assertEqual((code, len(json.loads(out)["collisions"])), (1, 1))
            self.assertEqual(dest.read_text(), "user data")
            dest.unlink()
        link = os.link

        def interrupt(src, dst):
            if dst.name.endswith(t.SRT_SUFFIX):
                raise OSError("interrupted")
            link(src, dst)

        with patch.object(t.os, "link", side_effect=interrupt):
            self.assertEqual(self.call("run", str(source))[0], 1)
        self.assertEqual(t.recorded_source(self.videos / "a.transcript.txt"), source)
        self.assertEqual(self.call("run", str(source))[0], 0)

    def test_sidecar_created_during_recognition_is_preserved(self):
        source = self.videos / "a.mp4"
        srt = self.videos / "a.transcript.srt"
        def concurrent_write(*args):
            srt.write_text("other transcript")
            return SRT
        with patch.object(t, "gigaam_srt", side_effect=concurrent_write):
            self.assertEqual(self.call("run", str(source))[0], 1)
        self.assertEqual(srt.read_text(), "other transcript")
        self.assertFalse((self.videos / "a.transcript.txt").exists())

    def test_search_ownership_stale_hidden_and_limit(self):
        source = self.videos / "a.mp4"
        other = self.videos / "a.mov"
        other.touch()
        self.call("run", str(source), str(self.videos / ".hidden/c.mp4"))
        code, out = self.call("search", "пришёл", str(other))
        self.assertEqual(code, 2)
        self.assertNotIn("Пространствус", out)
        code, out = self.call("search", "пришёл", str(self.videos), str(source), "--max", "1")
        self.assertEqual(code, 0)
        self.assertNotIn("more matches", out)
        self.assertNotIn(".hidden", out)
        self.assertIn("3 media files", out)
        os.utime(source, (time.time()+10,) * 2)
        self.assertIn("stale or incomplete", self.call("search", "пришёл", str(source))[1])

    def test_invalid_whisper_preserves_previous_pair(self):
        source = self.videos / "a.mp4"
        self.call("run", str(source))
        pair = [self.videos / ("a" + suffix) for suffix in (t.TXT_SUFFIX, t.SRT_SUFFIX)]
        previous = [f.read_bytes() for f in pair]
        for bad in ("bad cue", "00:00:02,000 --> 00:00:01,000"):
            write_exec(self.tmp / "bin/whisper-cli", STUB_WHISPER.replace("00:00:02,000 --> 00:00:04,000", bad))
            code, out = self.call("run", str(source), "--engine", "whisper", "--force")
            self.assertEqual(code, 1)
            self.assertIn("SRT", json.loads(out)["failed"][0]["error"])
            self.assertEqual(previous, [f.read_bytes() for f in pair])

    def test_model_tilde_and_channel_maps_probed_stream(self):
        log = self.tmp / "ffmpeg.log"
        with mock_env({"HOME": str(self.tmp), "X9_STUB_FFMPEG_LOG": str(log)}), \
             patch.object(t, "audio_channels", return_value=2) as probe:
            source = self.videos / "a.mp4"
            code, out = self.call("run", str(source), "--model", "~/models/" + t.MODELS["whisper"][0],
                                  "--channel", "right")
            self.assertEqual(code, 0, out)
            probe.assert_called_once_with(source, 0)
            self.assertIn("-map 0:a:0", log.read_text())

    def test_download_preserves_existing_part_on_success_and_error(self):
        dest = self.tmp / "sample.model"
        other = self.tmp / "sample.model.part"
        other.write_bytes(b"user")
        for size in (7, 3):
            response = io.BytesIO(b"abc")
            response.headers = {"Content-Length": str(size)}
            with patch.object(t.urllib.request, "urlopen", return_value=response), contextlib.redirect_stderr(io.StringIO()):
                if size == 7:
                    with self.assertRaises(RuntimeError):
                        t.fetch("mock", dest)
                else:
                    t.fetch("mock", dest)
            self.assertEqual(list(self.tmp.glob("*.part")), [other])
            self.assertEqual(other.read_bytes(), b"user")
        self.assertEqual(dest.read_bytes(), b"abc")

    def test_run_reports_repeated_segments_and_supports_no_context(self):
        loop_stub = STUB_WHISPER.replace(
            "1\n00:00:00,000 --> 00:00:02,000\nПространствус пришёл.\n\n2\n00:00:02,000 --> 00:00:04,000\nКонец.",
            "1\n00:00:05,000 --> 00:00:07,000\nСпасибо за просмотр.\n\n"
            "2\n00:00:07,000 --> 00:00:09,000\nСпасибо за просмотр.\n\n"
            "3\n00:00:09,000 --> 00:00:11,000\nСпасибо за просмотр.",
        )
        write_exec(self.tmp / "bin" / "whisper-cli", loop_stub)
        wh_log = self.tmp / "whisper-nocontext.log"
        with mock_env({"X9_STUB_WHISPER_LOG": str(wh_log)}):
            code, out = self.call("run", str(self.videos / "a.mp4"), "--no-context")
        summary = json.loads(out)
        self.assertEqual((code, summary["status"], summary["done"]), (0, "ok", 1))
        self.assertEqual(summary["repeated_segments"], [
            {"file": str(self.videos / "a.mp4"), "at": "00:00:05", "count": 3},
        ])
        self.assertIn("-mc 0", wh_log.read_text())

    def test_publish_succeeds_on_filesystems_without_hardlinks(self):
        import errno as _errno
        source = self.videos / "a.mp4"
        with patch.object(t.os, "link", side_effect=OSError(_errno.ENOTSUP, "Operation not supported")):
            code, out = self.call("run", str(source))
        summary = json.loads(out)
        self.assertEqual((code, summary["done"]), (0, 1))
        self.assertTrue((self.videos / "a.transcript.srt").is_file())
        self.assertTrue((self.videos / "a.transcript.txt").is_file())
        # Exclusive fallback still refuses to clobber an existing file.
        staged = self.tmp / "staged.txt"
        staged.write_text("new")
        with patch.object(t.os, "link", side_effect=OSError(_errno.ENOTSUP, "Operation not supported")):
            with self.assertRaises(FileExistsError):
                t.publish_exclusive(staged, self.videos / "a.transcript.txt")

        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            t.main(["run", str(self.videos / "a.mp4"), "--prompt", "Foo", "--no-context"])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("not allowed with argument", err.getvalue())


@contextlib.contextmanager
def mock_env(values):
    old = {k: os.environ.get(k) for k in values}
    os.environ.update({k: v for k, v in values.items() if v})
    for k, v in values.items():
        if not v:
            os.environ.pop(k, None)
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


if __name__ == "__main__":
    unittest.main(verbosity=1)
