# Cerebro Subtitle QA

[Leer en español](README.es.md) · MIT license.

Validate local SRT or WebVTT subtitle files before exporting or publishing. No packages, API keys, or internet connection are needed. The CLI never edits input files; it identifies structural problems and editorial candidates to check against the recording.

## Usage

Requires Python 3.10 or later. From the extracted folder:

```sh
python3 scripts/subtitle_qa.py "my captions.srt"
python3 scripts/subtitle_qa.py "captions.vtt" --json
python3 scripts/subtitle_qa.py fixtures/clean.srt fixtures/clean.vtt
python3 scripts/subtitle_qa.py fixtures/review.srt --json
python3 scripts/subtitle_qa.py "my captions.srt" --min-ms 500 --max-ms 8000 --max-chars 45 --max-lines 2 --repeat-window-ms 2500
```

Windows users can replace `python3` with `py -3` if available. The CLI writes English messages and stable JSON codes. Input must be UTF-8 (BOM accepted) with an `.srt` or `.vtt` extension, or specify `--format srt` or `--format vtt`. The local file limit is 20 MiB.

| Result | Meaning |
|---|---|
| Error | Invalid timestamps or timing lines, nonpositive duration, missing cue separator, missing/invalid SRT index, invalid VTT header, input error, or no cues. |
| Warning | Timing overlap, unusual order, empty cue, unusually short or long duration, too many lines, long text or possible adjacent repetition. |

Suggested thresholds: 600–7000 ms, 42 visible characters per line, two lines per cue, and a 2000 ms window for adjacent repeated text. **These are heuristics, not universal platform requirements.** Overlap and repeated text may be intentional; check the recording. Text-length and repeat checks remove common markup but are not exact visual width or audio verification. The validator does not implement every specification rule or transcribe or translate.

JSON reports include configuration, paths, counts, and stable issue codes with cue and line references; they do not include full caption text. Paths can reveal sensitive filenames, so review reports before sharing. Example: `python3 scripts/subtitle_qa.py my.srt --json > report.json`.

Exit codes: 0 if there are no structural errors (warnings may remain), 1 for errors, 2 when warnings are the only issues and `--strict-warnings` is supplied. The argument parser also exits 2 for invalid arguments.

See [SKILL.md](SKILL.md) for agent usage. It is not installed automatically. Optional installation for compatible agents: `npx skills add danielconstante8-cyber/cerebro-subtitle-qa --skill cerebro-subtitle-qa`. Review the skill and permissions before installing. For editing, use the [Cerebro Híbrido SRT/VTT editor](https://cerebrohibrido.com/utilidades/editor-de-subtitulos-srt-vtt/) and validate the resulting copy again.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

All three fixtures are synthetic and written for this project. Licensed under [MIT](LICENSE).

## Related open-source tools

- [Cerebro Video Preflight](https://github.com/danielconstante8-cyber/cerebro-video-preflight) — Check local media framing, codec, audio and optional full video decoding.
- [Cerebro SEO Audit](https://github.com/danielconstante8-cyber/cerebro-seo-audit) — Review canonical, hreflang and metadata in a static directory or authorized sitemap.
- [Cerebro PDF Check](https://github.com/danielconstante8-cyber/cerebro-pdf-check) — Inspect PDF extractability and possible scans locally; no OCR.

More resources for creators: [Cerebro Híbrido](https://cerebrohibrido.com/recursos/creadores/).
