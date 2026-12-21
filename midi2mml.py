#!/usr/bin/env python3
"""Convert a MIDI file to a monophonic MML string for ArduPilot's ToneAlarm / ToneTester.

usage: midi2mml.py song.mid [--track N] [--tempo BPM] [--grid 16|32] [--octave-shift N] [--max-chars N] [--list]
"""
import argparse, sys
import mido

NAMES = ['C','C+','D','D+','E','F','F+','G','G+','A','A+','B']
TUNE_LIMIT = 99   # ArduPilot copies the tune into a 100-byte buffer


def load_notes(path, track, include_drums):
    """Return (notes, bpm). Note times are in quarter-note beats."""
    mid = mido.MidiFile(path)
    tpb = mid.ticks_per_beat
    first_tempo = None
    notes, active = [], {}
    tracks = [mid.tracks[track]] if track is not None else mid.tracks
    for tr in mid.tracks:                      # tempo from any track
        tick = 0
        for m in tr:
            tick += m.time
            if m.type == 'set_tempo' and (first_tempo is None or tick == 0):
                first_tempo = m.tempo
    for tr in tracks:
        tick = 0
        for m in tr:
            tick += m.time
            if m.type not in ('note_on', 'note_off'): continue
            if m.channel == 9 and not include_drums: continue
            key = (m.channel, m.note)
            if m.type == 'note_on' and m.velocity > 0:
                active[key] = tick
            elif key in active:
                notes.append([active.pop(key) / tpb, tick / tpb, m.note])
    return sorted(notes, key=lambda n: (n[0], -n[2])), 60_000_000 / (first_tempo or 500000)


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
    # In normal (MN) mode ArduPilot plays a dotted note u/16 units short; "act" is the real length.
    tab = []
    for n in (1, 2, 4, 8, 16, 32):
        u = grid / n
        if u >= 1 and u == int(u): tab.append((u, n, 0, u))
        if u * 1.5 >= 1 and u * 1.5 == int(u * 1.5): tab.append((u * 1.5, n, 1, u * 1.5 - u / 16))
    return sorted(tab, key=lambda t: -t[0])


def split(units, tab):
    parts = []
    while units > 0:
        for t in tab:
            if t[0] <= units:
                parts.append(t); units -= t[0]; break
    return parts


def to_mml(notes, bpm, grid, oct_shift, explicit=False, no_dots=False):
    T = max(32, min(255, round(bpm)))
    tab = [t for t in length_table(grid) if not (no_dots and t[2])]
    items, act = [], 0.0
    for s, e, n in notes:
        su, eu = round(s * grid / 4), round(e * grid / 4)
        if eu <= su: eu = su + 1
        r = round(su - act)
        if r > 0:
            items += [(True, t, None, None) for t in split(r, tab)]; act += r
        d = max(1, round(eu - act))
        octv = max(0, min(6, n // 12 - 3 + oct_shift))   # ArduPilot: O2 holds middle C
        for t in split(d, tab):
            items.append((False, t, octv, NAMES[n % 12])); act += t[3]
    counts = {}
    for rest, t, *_ in items:
        if not rest: counts[t[1]] = counts.get(t[1], 0) + 1
    L = max(counts, key=counts.get) if counts else 4
    if explicit: L = -1   # compatibility mode: write every length
    out = ("MFT" if explicit else "T") + str(T) + (f"L{L}" if L > 0 and L != 4 else "")
    cur = None
    for rest, t, o, name in items:
        dots = "." * t[2]
        if rest:
            out += f"P{t[1]}{dots}"             # bare P would be a whole rest
            continue
        if o != cur: out += f"O{o}"; cur = o
        out += name + ("" if t[1] == L else str(t[1])) + dots
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("midi"); a.add_argument("--track", type=int)
    a.add_argument("--tempo", type=float, help="tempo in BPM (ArduPilot allows T32-T255); changes playback speed")
    a.add_argument("--grid", type=int, default=16, choices=(16, 32))
    a.add_argument("--octave-shift", type=int, default=0)
    a.add_argument("--max-chars", type=int, default=TUNE_LIMIT)
    a.add_argument("--drums", action="store_true")
    a.add_argument("--allow-dots", action="store_true", help="use dotted notes (shorter, but they can drift out of time in the ToneTester)")
    a.add_argument("--explicit", action="store_true", help="write every note length (longer, but closest to ToneTester-style output)")
    a.add_argument("--list", action="store_true")
    a = a.parse_args()
    if a.list:
        for i, t in enumerate(mido.MidiFile(a.midi).tracks):
            print(i, t.name, sum(m.type == 'note_on' for m in t), "notes")
        sys.exit()
    notes, bpm = load_notes(a.midi, a.track, a.drums)
    notes = make_mono(notes)
    bpm = a.tempo or bpm
    if not 32 <= round(bpm) <= 255: print(f"# tempo clamped into 32-255 (was {bpm:.0f})", file=sys.stderr)
    mml = to_mml(notes, bpm, a.grid, a.octave_shift, a.explicit, not a.allow_dots)
    print(mml)
    print(f"# {len(mml)} chars, {len(notes)} notes", file=sys.stderr)
    if a.max_chars and len(mml) > a.max_chars:
        print(f"# WARNING: longer than {a.max_chars} chars; ArduPilot will cut the tune off", file=sys.stderr)
