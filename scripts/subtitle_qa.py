#!/usr/bin/env python3
"""Local SRT/WebVTT quality checks. Standard library only; no file modifications."""

import argparse
import html
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path


SRT_TIME = re.compile(r"([0-9]{2,}):([0-9]{2}):([0-9]{2}),([0-9]{3})")
VTT_TIME = re.compile(r"(?:(\d{2,}):)?([0-9]{2}):([0-9]{2})\.([0-9]{3})")
SRT_ARROW = re.compile(r"^\s*(\S+)\s+-->\s+(\S+)\s*$")
VTT_ARROW = re.compile(r"^\s*(\S+)\s+-->\s+(\S+)(?:\s+.*)?$")
TAG = re.compile(r"</?(?:b|i|u|c(?:\.[\w-]+)*|v|lang|ruby|rt)(?:\s+[^<>]*)?>|<\d{2}:\d{2}(?::\d{2})?\.\d{3}>", re.I)
MAX_FILE_BYTES = 20 * 1024 * 1024


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    cue: int | None
    line: int | None
    message: str
    related_cue: int | None = None


@dataclass(frozen=True)
class Cue:
    number: int
    line: int
    start: int
    end: int
    text_lines: tuple[str, ...]


@dataclass(frozen=True)
class Limits:
    min_ms: int = 600
    max_ms: int = 7000
    max_chars: int = 42
    max_lines: int = 2
    repeat_window_ms: int = 2000


def parse_timestamp(value, kind):
    match = (SRT_TIME if kind == "srt" else VTT_TIME).fullmatch(value)
    if not match:
        return None
    hours, minutes, seconds, ms = (int(n or 0) for n in match.groups())
    if minutes >= 60 or seconds >= 60:
        return None
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + ms


def blocks(lines, start=0):
    block = []
    for i in range(start, len(lines)):
        if lines[i].strip():
            block.append((i + 1, lines[i]))
        elif block:
            yield block
            block = []
    if block:
        yield block


def visible_text(text):
    return html.unescape(TAG.sub("", text)).strip()


def normalized(text_lines):
    # Conservative: same words, punctuation and spacing normalized for comparison.
    return " ".join(" ".join(visible_text(line).casefold() for line in text_lines).split())


def validate(text, kind, limits=Limits()):
    if kind not in ("srt", "vtt"):
        raise ValueError("Unsupported format")
    lines = text.lstrip("\ufeff").splitlines()
    issues, cues = [], []

    def add(severity, code, number, line, message, related=None):
        issues.append(Issue(severity, code, number, line, message, related))

    offset = 0
    if kind == "vtt":
        if not lines or not re.fullmatch(r"WEBVTT(?:[ \t].*)?", lines[0]) or "-->" in lines[0]:
            add("error", "INVALID_VTT_HEADER", None, 1, "Expected a WEBVTT header.")
        else:
            offset = 1
            while offset < len(lines) and lines[offset].strip() and "-->" not in lines[offset]:
                # Header metadata ends at an empty line. Do not silently discard cue IDs.
                if offset + 1 < len(lines) and "-->" in lines[offset + 1]:
                    break
                offset += 1
            if offset < len(lines) and lines[offset].strip():
                add("error", "MISSING_VTT_HEADER_SEPARATOR", None, offset + 1, "Separate the WEBVTT header from cues with a blank line.")

    number = 0
    for block in blocks(lines, offset):
        if kind == "vtt" and (re.match(r"^NOTE(?:[ \t]|$)", block[0][1]) or block[0][1].strip() in ("STYLE", "REGION")):
            continue
        number += 1
        first_line = block[0][0]
        # SRT normally starts with a number; VTT permits a cue identifier.
        if "-->" in block[0][1]:
            timing_idx = 0
            if kind == "srt":
                add("error", "MISSING_SRT_INDEX", number, first_line, "Expected a numeric SRT cue index.")
        elif len(block) >= 2:
            timing_idx = 1
            if kind == "srt" and not re.fullmatch(r"[0-9]+", block[0][1].strip()):
                add("error", "INVALID_SRT_INDEX", number, first_line, "SRT cue index is not numeric.")
        else:
            add("error", "MISSING_TIMESTAMP", number, first_line, "Missing cue timing line.")
            continue

        timing_line, timing = block[timing_idx]
        match = (SRT_ARROW if kind == "srt" else VTT_ARROW).fullmatch(timing)
        if not match:
            add("error", "INVALID_TIMING_LINE", number, timing_line, "Expected start --> end with valid timestamp syntax.")
            continue
        start = parse_timestamp(match[1], kind)
        end = parse_timestamp(match[2], kind)
        if start is None or end is None:
            add("error", "INVALID_TIMESTAMP", number, timing_line, "Invalid timestamp or minute/second range.")
            continue
        if end <= start:
            add("error", "NONPOSITIVE_DURATION", number, timing_line, "End must be later than start.")
            continue
        content = block[timing_idx + 1:]
        # A missing blank separator must not turn the next timing line into ordinary caption text.
        for line_no, part in content:
            if "-->" in part and (SRT_ARROW if kind == "srt" else VTT_ARROW).fullmatch(part):
                add("error", "MISSING_CUE_SEPARATOR", number, line_no, "Another timing line appears inside this cue; check blank separators.")
        texts = tuple(part for _, part in content)
        cues.append(Cue(number, timing_line, start, end, texts))
        duration = end - start
        if duration < limits.min_ms:
            add("warning", "SHORT_DURATION", number, timing_line, f"Cue lasts {duration} ms; suggested minimum is {limits.min_ms} ms.")
        if duration > limits.max_ms:
            add("warning", "LONG_DURATION", number, timing_line, f"Cue lasts {duration} ms; suggested maximum is {limits.max_ms} ms.")
        if not normalized(texts):
            add("warning", "EMPTY_TEXT", number, timing_line, "Cue has no visible text.")
        if len(texts) > limits.max_lines:
            add("warning", "TOO_MANY_LINES", number, timing_line, f"Cue has {len(texts)} lines; suggested limit is {limits.max_lines}.")
        for line_no, part in content:
            length = len(visible_text(part))
            if length > limits.max_chars:
                add("warning", "LONG_LINE", number, line_no, f"Line contains {length} visible characters; suggested limit is {limits.max_chars}.")

    if number == 0:
        add("error", "NO_CUES", None, None, "No subtitle cues found.")
    # Source order is important for spotting a repeated take. Only adjacent valid cues qualify.
    for previous, current in zip(cues, cues[1:]):
        if current.start < previous.start:
            add("warning", "OUT_OF_ORDER", current.number, current.line, "Cue starts before the preceding cue in the file.", previous.number)
        gap = current.start - previous.end
        if abs(gap) <= limits.repeat_window_ms and normalized(previous.text_lines) and normalized(previous.text_lines) == normalized(current.text_lines):
            add("warning", "POSSIBLE_REPEAT", current.number, current.line, "Adjacent cues repeat the same visible text. Review the recording; repetition may be intentional.", previous.number)
    # Sort timed cues so even non-consecutive/unsorted overlaps are detected. Report once per cue.
    furthest = None
    for cue in sorted(cues, key=lambda c: (c.start, c.end, c.number)):
        if furthest is not None and cue.start < furthest.end:
            add("warning", "OVERLAP", cue.number, cue.line, f"Cue overlaps another by up to {min(cue.end, furthest.end) - cue.start} ms; simultaneous speakers can be intentional.", furthest.number)
        if furthest is None or cue.end > furthest.end:
            furthest = cue
    issues.sort(key=lambda item: (item.line is None, item.line or 0, item.severity != "error", item.code))
    return {"format": kind, "cue_blocks": number, "valid_timing_cues": len(cues), "errors": sum(x.severity == "error" for x in issues), "warnings": sum(x.severity == "warning" for x in issues), "issues": [asdict(x) for x in issues]}


def positive_number(value):
    try:
        integer = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive integer") from None
    if integer <= 0:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return integer


def inspect_file(path, kind, limits):
    source = Path(path)
    try:
        if kind == "auto":
            kind = source.suffix.lower().lstrip(".")
        if kind not in ("srt", "vtt"):
            raise ValueError("Expected a .srt or .vtt extension; use --format to override.")
        with source.open("rb") as file:
            raw = file.read(MAX_FILE_BYTES + 1)
        if len(raw) > MAX_FILE_BYTES:
            raise ValueError("File exceeds the 20 MiB safety limit.")
        report = validate(raw.decode("utf-8-sig"), kind, limits)
    except (OSError, UnicodeError, ValueError) as error:
        report = {"format": kind, "cue_blocks": 0, "valid_timing_cues": 0, "errors": 1, "warnings": 0, "issues": [asdict(Issue("error", "INPUT_ERROR", None, None, str(error)))]}
    return {"file": str(path), **report}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate local SRT/WebVTT subtitles; never modifies files.")
    parser.add_argument("files", nargs="+", help="subtitle paths")
    parser.add_argument("--format", choices=("auto", "srt", "vtt"), default="auto", help="default: infer from filename")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--strict-warnings", action="store_true", help="exit with code 2 when only warnings are present")
    parser.add_argument("--min-ms", type=positive_number, default=600)
    parser.add_argument("--max-ms", type=positive_number, default=7000)
    parser.add_argument("--max-chars", type=positive_number, default=42)
    parser.add_argument("--max-lines", type=positive_number, default=2)
    parser.add_argument("--repeat-window-ms", type=positive_number, default=2000)
    args = parser.parse_args(argv)
    if args.min_ms > args.max_ms:
        parser.error("--min-ms cannot exceed --max-ms")
    limits = Limits(args.min_ms, args.max_ms, args.max_chars, args.max_lines, args.repeat_window_ms)
    reports = [inspect_file(path, args.format, limits) for path in args.files]
    if args.json:
        print(json.dumps({"limits": asdict(limits), "reports": reports}, ensure_ascii=False, indent=2))
    else:
        for report in reports:
            print(f"{report['file']}: {report['valid_timing_cues']}/{report['cue_blocks']} timed cues | {report['errors']} errors | {report['warnings']} warnings")
            for issue in report["issues"]:
                location = f"line {issue['line']}" if issue["line"] is not None else "file"
                cue = f", cue {issue['cue']}" if issue["cue"] is not None else ""
                related = f" (related cue {issue['related_cue']})" if issue["related_cue"] is not None else ""
                print(f"  {issue['severity'].upper()} {issue['code']} [{location}{cue}]{related}: {issue['message']}")
    if any(report["errors"] for report in reports):
        return 1
    if args.strict_warnings and any(report["warnings"] for report in reports):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
