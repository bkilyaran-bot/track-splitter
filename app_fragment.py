    import librosa
    from scipy.ndimage import median_filter

    hop = 4096  # ~93ms per frame at 44100 Hz

    # CQT chroma with strong smoothing
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, bins_per_octave=36)
    smooth = max(1, int(4.0 * sr / hop))
    chroma = median_filter(chroma, size=(1, smooth))

    # Beat tracking + bar grid
    tempo_arr, beat_frames = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop, trim=False)
    tempo = float(np.atleast_1d(tempo_arr)[0])
    if tempo > 145 and tempo / 2 >= 55:
        tempo = tempo / 2
        beat_frames = beat_frames[::2]
    beat_frames = beat_frames[beat_frames < chroma.shape[1]]
    if len(beat_frames) < 4:
        bd = int(60.0 / max(tempo, 40) * sr / hop)
        beat_frames = np.arange(0, chroma.shape[1], max(1, bd))

    bpb = 4
    try:
        ts  = detect_time_signature(y, sr)
        bpb = 3 if ts == "3/4" else 2 if ts == "2/4" else 4
    except Exception:
        pass

    # Classify one chord per bar
    bar_chords = []
    for i in range(0, len(beat_frames), bpb):
        end_i = min(i + bpb, len(beat_frames))
        f0 = beat_frames[i]
        f1 = beat_frames[end_i - 1] if end_i < len(beat_frames) else chroma.shape[1]
        f1 = min(f1, chroma.shape[1])
        if f0 >= f1:
            continue
        seg  = chroma[:, f0:f1].mean(axis=1)
        norm = np.linalg.norm(seg)
        t    = float(librosa.frames_to_time(f0, sr=sr, hop_length=hop))
        if norm < 0.03:
            chord = "N"
        else:
            seg_n = seg / norm
            best_score, chord = -1, "N"
            for name, tmpl in CHORD_TEMPLATES:
                s = np.dot(seg_n, tmpl / np.linalg.norm(tmpl))
                if s > best_score:
                    best_score, chord = s, name
        bar_chords.append((round(t, 3), chord))

    if not bar_chords:
        return []

    # Build runs
    runs = []
    for i, (t, chord) in enumerate(bar_chords):
        if runs and runs[-1][0] == chord:
            runs[-1][2] = i + 1
        else:
            runs.append([chord, i, i + 1])

    # Remove sandwiched single-bar blips (same chord on both sides)
    for _ in range(4):
        changed, new_runs = False, []
        for j, (chord, s, e) in enumerate(runs):
            prev_c = new_runs[-1][0] if new_runs else None
            next_c = runs[j + 1][0] if j + 1 < len(runs) else None
            if (e - s) < 2 and prev_c and next_c and prev_c == next_c:
                new_runs[-1][2] = e
                changed = True
            else:
                new_runs.append([chord, s, e])
        runs = new_runs
        if not changed:
            break

    # Convert to result list
    result, prev = [], None
    for chord, start_idx, _ in runs:
        t = bar_chords[start_idx][0]
        if chord != prev:
            result.append({"time": round(float(t), 3), "chord": chord})
            prev = chord

    return result
