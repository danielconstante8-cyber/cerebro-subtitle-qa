---
name: cerebro-subtitle-qa
description: Validate local SRT and WebVTT subtitles for malformed timestamps, timing overlap, duration, long lines, and possible repeated takes. Use for subtitle QA before publishing or editing; this skill does not transcribe media or silently rewrite captions.
---

# Cerebro Subtitle QA

Use the bundled standard-library Python script on a subtitle artifact the user has provided or authorized you to read. It operates locally and does not upload or rewrite files.

From this skill's directory:

```sh
python3 scripts/subtitle_qa.py path/to/captions.srt --json
python3 scripts/subtitle_qa.py path/to/captions.vtt --max-chars 42 --max-lines 2
```

- JSON reports have `reports[]`, counts, and stable `issues[]` codes with source line, cue number and optional related cue. Errors are structural; warnings are editorial candidates. The default duration/line thresholds are configurable heuristics, not universal platform rules.
- Exit 0 means no structural errors, not necessarily no warnings. Exit 1 means structural/input errors. With `--strict-warnings`, exit 2 means warnings without errors (the argument parser also exits 2 for invalid arguments; read stderr).
- Summarize the most actionable issues with timestamps or line references. To inspect timestamps, use the source cue identified by the line. A repeated subtitle may be legitimate speech, emphasis, or accessibility notation; an overlap may be simultaneous speakers. Never delete either automatically. If editing is authorized, preserve the original and write a new file; re-run QA after changes. This tool cannot hear audio: review the recording when suspected repeated takes, misheard words, or sync problems need verification.
- Use UTF-8 input; if decoding fails, confirm its encoding before converting a copy. Do not treat text width as exact display width (fonts, grapheme clusters and screens differ). Do not claim to verify speech alignment or every WebVTT specification rule.
- Answer in the user's language. The CLI diagnostic labels are English; explain them in Spanish when appropriate.

## Ejemplo en español

Solicitud: «Revisa mis subtítulos antes de subirlos». Ejecuta el CLI y, si hay una repetición, indica el número de subtítulo, el de referencia y que necesita escuchar la grabación. Si hay un marcador inválido, informa su línea. No publiques ni cambies el archivo sin autorización.

## English example

Request: “Check this SRT for repeated takes and timing issues.” Run the CLI, summarize structural errors separately from warnings, and identify issues to verify against the audio. Keep the original intact.
