# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

**Track Splitter** — a local Flask web app that accepts an MP3 file (or YouTube/Spotify URL) and:
1. Identifies the song (AcoustID fingerprint + ID3 tags + MusicBrainz)
2. Analyzes it (BPM, key, time signature, beat grid, chord progression, song sections)
3. Separates it into stems using Demucs (vocals, drums, bass, guitar, piano, other)
4. Stores everything in a local library (SQLite) with playlist support
5. Serves a browser-based studio for playback, stem mixing, pitch transposition, and recording

## Running the app

```bat
# First-time setup (creates venv, installs all packages, downloads ffmpeg + fpcalc)
install.bat

# Start server (launches pythonw.exe headless, opens browser at http://localhost:5000)
start.bat

# Or: launch with no console window at all
wscript start_hidden.vbs

# Stop server
stop.bat
```

To run directly during development:
```bat
venv\Scripts\python.exe app.py
```

The app auto-shuts down if no browser heartbeat is received for 5 minutes (configurable via `_shutdown_delay`).

## Architecture

### Backend: `app.py` (single file, ~1589 lines)

All server logic lives in one Flask file. Key sections:

**Startup / DB**
- `get_db()` / `init_db()` / `migrate_db()` — SQLite at `library.db`; schema has `songs`, `playlists`, `playlist_songs` tables
- `cleanup_missing_stems()` — removes DB stem entries whose audio files were deleted

**Processing pipeline** — `process_job(job_id, mp3_path)` runs in a background thread:
1. `extract_metadata()` — reads ID3 tags; falls back to AcoustID + MusicBrainz (uses `fpcalc.exe` for fingerprint, 10s timeout)
2. `detect_key()` — Krumhansl-Schmuckler algorithm over CQT chroma
3. `detect_time_signature()` — autocorrelation of onset strength envelope
4. `detect_sections()` — agglomerative segmentation → repetition-based labeling (Intro/Verse/Chorus/Bridge/Outro)
5. Chord detection — tries `_essentia_chords()` (Essentia ML) first; falls back to `detect_chords()` which uses chroma_cens + Viterbi HMM over chord templates; for Turkish songs also fetches from repertuarim.com
6. Demucs stem separation — tries `htdemucs_6s` (6 stems), falls back to `htdemucs` (4 stems)

**Audio utilities**
- `/transpose/<job_id>` — pitch shift via `ffmpeg rubberband` or `asetrate`
- `/merge` — mix multiple stems with `ffmpeg amix`
- `/studio/<song_id>/add-track` — accepts browser-recorded WebAudio blobs, converts to MP3 via ffmpeg
- `/split-track` — re-runs Demucs on a single stem for further separation

**Library / API routes**
- `POST /upload`, `POST /youtube`, `POST /spotify` — ingest entry points
- `GET /status/<job_id>` — poll processing progress
- `GET /audio/<path>`, `GET /download/<path>` — serve files from `outputs/`
- `/library/*`, `/playlists/*` — CRUD for songs and playlists

### Frontend: `templates/index.html` (single file, all CSS+JS inline)

A dark-themed SPA (~purple/blue palette, CSS variables in `:root`). No build step, no framework — vanilla JS + CSS. The sidebar shows the library; the main area has Upload/YouTube/Spotify import tabs and a studio view when a song is loaded.

### Storage layout

```
outputs/<job_id>/
    <Artist - Title>.mp3       # renamed original
    htdemucs_6s/<job_id>/
        vocals.mp3
        drums.mp3
        bass.mp3
        guitar.mp3
        piano.mp3
        other.mp3
    splits/                    # if a stem was further separated
    rec_<n>_<name>.mp3         # browser recordings
    transposed_*.mp3           # pitch-shifted variants

uploads/
    <job_id>.mp3               # temp file during processing
    spot_<job_id>/             # temp dir for spotdl downloads
```

Stems are stored in the DB as JSON: `{"stem_name": "relative/path.mp3|start_offset_seconds"}`.

### Bundled binaries

- `ffmpeg/ffmpeg.exe` + `ffprobe.exe` — added to `PATH` at startup; required for conversion, merging, transposition
- `fpcalc.exe` — Chromaprint fingerprinter; optional (song ID degrades to filename parsing if missing)

## Key constants / tunables in `app.py`

| Name | Default | Purpose |
|---|---|---|
| `MAX_CONTENT_LENGTH` | 300 MB | Max upload size |
| `_shutdown_delay` | 300 s | Idle auto-shutdown timeout |
| `ACOUSTID_API_KEY` | `'cSpUJKpD'` | AcoustID API key |
| `CHORD_TEMPLATES` | 60 templates | maj/min/7/maj7/min7 for all 12 roots |

## Important notes

### Source vs. bytecode
The true application lives in `__pycache__/app.cpython-314.pyc` (the compiled bytecode, ~68 KB).
The `app.py` at the project root is a **launcher wrapper** that:
1. Patches `Flask.add_url_rule` to allow the duplicate `reanalyze_chords` endpoint (a bug in the original source where two route handlers share the same Python function name)
2. Loads and runs the .pyc via `importlib`, passing the correct `__file__` so `BASE_DIR` resolves to the project root

- `app_fragment.py` — the raw code fragment that was left in `app.py`; not runnable on its own.
- `app_recovered.py` — a bytecode-recovery artifact (control flow mangled with `# jump`, `# reraise`, `?` placeholders). Do **not** use as reference for correct logic.
- `.txt` files (`all_funcs_by_line.txt`, `app_bytecode_dump.txt`, etc.) — analysis artifacts, not part of the app.
- No test suite. Smoke-test by uploading a short MP3 and polling `/status/<job_id>` until `"status":"done"`.
- `essentia` is optional — chord detection falls back gracefully if not installed.
- `spotdl` is not in `requirements.txt`; install separately (`pip install spotdl`) only if Spotify import is needed.
