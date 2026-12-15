#!/usr/bin/env python3
"""Convert a MIDI file to a monophonic MML string for ArduPilot's ToneAlarm / ToneTester.

usage: midi2mml.py song.mid [--track N] [--tempo BPM] [--grid 16|32] [--octave-shift N] [--max-chars N] [--list]
"""
import argparse, sys
import mido

NAMES = ['C','C+','D','D+','E','F','F+','G','G+','A','A+','B']

def load_notes(path, track, include_drums):
    mid = mido.MidiFile(path)
    tracks = [mid.tracks[track]] if track is not None else mid.tracks
    sub = mido.MidiFile(ticks_per_beat=mid.ticks_per_beat)
    # merge selected tracks plus tempo info from track 0 so seconds are right
    keep = list(tracks)
    if mid.type == 1 and mid.tracks[0] not in keep:
        keep.append(mid.tracks[0])
    merged = mido.merge_tracks(keep)
    t = 0.0; tempo = 500000; ticks = 0
    active = {}; notes = []
    first_tempo = None
    for msg in merged:
        t += mido.tick2second(msg.time, mid.ticks_per_beat, tempo)
        if msg.type == 'set_tempo':
            tempo = msg.tempo
            if first_tempo is None: first_tempo = tempo
            continue
        if msg.type not in ('note_on', 'note_off'): continue
        if hasattr(msg, 'channel') and msg.channel == 9 and not include_drums: continue
        key = (msg.channel, msg.note)
        if msg.type == 'note_on' and msg.velocity > 0:
            active[key] = t
        elif key in active:
            notes.append([active.pop(key), t, msg.note])
    bpm = 60_000_000 / (first_tempo or 500000)
    return sorted(notes), bpm

def make_mono(notes):
    out = []
    for s, e, n in notes:
        if out and s < out[-1][1]:
            if abs(s - out[-1][0]) < 1e-3:      # chord: keep highest note
                if n > out[-1][2]: out[-1] = [s, e, n]
                continue
            out[-1][1] = s                       # later note cuts earlier one
        out.append([s, e, n])
    return out

def length_table(grid):
    tab = []
    for n in (1, 2, 4, 8, 16, 32):
        u = grid / n
        if u >= 1 and u == int(u): tab.append((int(u), str(n)))
        if u * 1.5 >= 1 and (u * 1.5) == int(u * 1.5): tab.append((int(u * 1.5), f"{n}."))
    return sorted(set(tab), reverse=True)

def split(units, tab):
    parts = []
    while units > 0:
        for u, s in tab:
            if u <= units:
                parts.append(s); units -= u; break
    return parts

def to_mml(notes, bpm, grid, oct_shift):
    unit = (60.0 / bpm) * 4 / grid          # seconds per grid unit
    tab = length_table(grid)
    toks = [f"MFT{int(round(bpm))}"]
    pos = 0; cur_oct = None
    for s, e, n in notes:
        su, eu = round(s / unit), round(e / unit)
        if eu <= su: eu = su + 1
        if su > pos:
            toks += [f"P{p}" for p in split(su - pos, tab)]
        elif su < pos: su = pos
        octv = n // 12 - 1 - 1 + oct_shift   # midi 60 -> O3 (GW-BASIC: O3 starts at middle C)
        octv = max(0, min(6, octv))
        if octv != cur_oct:
            toks.append(f"O{octv}"); cur_oct = octv
        name = NAMES[n % 12]
        toks += [f"{name}{p}" for p in split(eu - su, tab)]
        pos = eu
    return "".join(toks)

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("midi"); a.add_argument("--track", type=int)
    a.add_argument("--tempo", type=float, help="override BPM (ArduPilot allows T32-T255)")
    a.add_argument("--grid", type=int, default=16, choices=(16, 32))
    a.add_argument("--octave-shift", type=int, default=0)
    a.add_argument("--max-chars", type=int, default=0)
    a.add_argument("--drums", action="store_true")
    a.add_argument("--list", action="store_true")
    a = a.parse_args()
    if a.list:
        for i, t in enumerate(mido.MidiFile(a.midi).tracks):
            print(i, t.name, sum(m.type == 'note_on' for m in t), "notes")
        sys.exit()
    notes, bpm = load_notes(a.midi, a.track, a.drums)
    notes = make_mono(notes)
    bpm = a.tempo or bpm
    if not 32 <= bpm <= 255: bpm = max(32, min(255, bpm)); print(f"# tempo clamped to {bpm}", file=sys.stderr)
    mml = to_mml(notes, bpm, a.grid, a.octave_shift)
    print(mml)
    print(f"# {len(mml)} chars, {len(notes)} notes", file=sys.stderr)
    if a.max_chars and len(mml) > a.max_chars:
        print(f"# WARNING: longer than {a.max_chars} chars", file=sys.stderr)
