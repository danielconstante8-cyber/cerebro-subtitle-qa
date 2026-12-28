import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "subtitle_qa.py"
sys.path.insert(0, str(SCRIPT.parent))
from subtitle_qa import Limits, parse_timestamp, validate  # noqa: E402


def codes(report):
    return {issue["code"] for issue in report["issues"]}


class ParserTests(unittest.TestCase):
    def test_valid_timestamp_formats(self):
        self.assertEqual(parse_timestamp("01:02:03,004", "srt"), 3723004)
        self.assertEqual(parse_timestamp("02:03.004", "vtt"), 123004)
        self.assertEqual(parse_timestamp("01:02:03.004", "vtt"), 3723004)
        self.assertEqual(parse_timestamp("99:00:00,000", "srt"), 356400000)
        self.assertIsNone(parse_timestamp("00:60:00,000", "srt"))
        self.assertIsNone(parse_timestamp("00:00:01.000", "srt"))
        self.assertIsNone(parse_timestamp("00:01,000", "vtt"))

    def test_clean_srt_bom_crlf_touching_cues(self):
        text = (ROOT / "fixtures" / "clean.srt").read_text(encoding="utf-8")
        report = validate("\ufeff" + text.replace("\n", "\r\n"), "srt")
        self.assertEqual(report["valid_timing_cues"], 3)
        self.assertEqual(report["issues"], [])

    def test_vtt_metadata_and_markup(self):
        text = (ROOT / "fixtures" / "clean.vtt").read_text(encoding="utf-8")
        report = validate(text, "vtt")
        self.assertEqual(report["valid_timing_cues"], 2)
        self.assertEqual(report["errors"], 0)
        self.assertEqual(report["warnings"], 0)

    def test_review_fixture(self):
        text = (ROOT / "fixtures" / "review.srt").read_text(encoding="utf-8")
        report = validate(text, "srt")
        self.assertEqual(report["cue_blocks"], 5)
        self.assertEqual(report["valid_timing_cues"], 3)
        self.assertEqual(report["errors"], 2)
        required = {"INVALID_TIMESTAMP", "NONPOSITIVE_DURATION", "OVERLAP", "POSSIBLE_REPEAT", "SHORT_DURATION", "LONG_DURATION", "LONG_LINE", "TOO_MANY_LINES"}
        self.assertTrue(required <= codes(report))
        repeat = next(issue for issue in report["issues"] if issue["code"] == "POSSIBLE_REPEAT")
        self.assertEqual((repeat["severity"], repeat["cue"], repeat["related_cue"]), ("warning", 2, 1))
        self.assertNotIn("Revisa la señal", json.dumps(report, ensure_ascii=False))

    def test_unsorted_nested_overlap_and_touch(self):
        text = "1\n00:00:05,000 --> 00:00:06,000\nA\n\n2\n00:00:00,000 --> 00:00:04,000\nB\n\n3\n00:00:02,000 --> 00:00:03,000\nC\n\n4\n00:00:04,000 --> 00:00:05,000\nD"
        report = validate(text, "srt")
        overlaps = [i for i in report["issues"] if i["code"] == "OVERLAP"]
        self.assertEqual([(i["cue"], i["related_cue"]) for i in overlaps], [(3, 2)])
        self.assertIn("OUT_OF_ORDER", codes(report))

    def test_long_line_and_custom_limits(self):
        text = "WEBVTT\n\n00:00.000 --> 00:01.000\n<b>A &amp; B</b>"
        self.assertEqual(validate(text, "vtt", Limits(max_chars=5))["warnings"], 0)
        self.assertIn("LONG_LINE", codes(validate(text, "vtt", Limits(max_chars=4))))

    def test_structural_issues_and_empty_file(self):
        malformed = "1\n00:00:01,000 --> 00:00:02,000\nOne\n2\n00:00:02,000 --> 00:00:03,000\nTwo"
        self.assertIn("MISSING_CUE_SEPARATOR", codes(validate(malformed, "srt")))
        self.assertIn("INVALID_VTT_HEADER", codes(validate("00:01.000 --> 00:02.000\nText", "vtt")))
        self.assertIn("MISSING_VTT_HEADER_SEPARATOR", codes(validate("WEBVTT\n00:00.000 --> 00:01.000\nHi", "vtt")))
        self.assertIn("NO_CUES", codes(validate("WEBVTT\n\nNOTE only metadata", "vtt")))
        self.assertIn("NO_CUES", codes(validate("", "srt")))


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=ROOT, capture_output=True, text=True, check=False)

    def test_cli_json_multiple_files(self):
        result = self.run_cli("fixtures/clean.srt", "fixtures/clean.vtt", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([r["format"] for r in json.loads(result.stdout)["reports"]], ["srt", "vtt"])

    def test_cli_error_and_input_immutable(self):
        fixture = ROOT / "fixtures" / "review.srt"
        before = fixture.read_bytes()
        result = self.run_cli(fixture, "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["reports"][0]["errors"], 2)
        self.assertEqual(before, fixture.read_bytes())

    def test_cli_warnings_and_strict(self):
        args = ("fixtures/clean.srt", "--max-chars", "5")
        self.assertEqual(self.run_cli(*args).returncode, 0)
        strict = self.run_cli(*args, "--strict-warnings")
        self.assertEqual(strict.returncode, 2)
        self.assertIn("LONG_LINE", strict.stdout)

    def test_cli_file_error_invalid_config(self):
        result = self.run_cli("missing.srt", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["reports"][0]["issues"][0]["code"], "INPUT_ERROR")
        self.assertEqual(self.run_cli("fixtures/clean.srt", "--min-ms", "9000").returncode, 2)


if __name__ == "__main__":
    unittest.main()
