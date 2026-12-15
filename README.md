# MIDI to ArduPilot Tune (MML)

Convert a MIDI file into the QBasic/GW-BASIC `PLAY` (MML) format used by ArduPilot's tone alarm and the [ArduPilot ToneTester](https://firmware.ardupilot.org/Tools/ToneTester/).

## Use it online

**[Open the live page](https://undermoistmoss.github.io/MIDI-to-ArduPilot-tune/)**

No install, no account and no upload. Everything runs locally in your browser.

## Download

| Version | Best for | Download |
| --- | --- | --- |
| **HTML page** (`index.html`) | Any computer with a browser, including locked-down work machines. Works offline. | [Download index.html](https://github.com/undermoistmoss/midi-to-ardupilot-tune/raw/main/index.html) |
| **Python script** (`midi2mml.py`) | Command-line use and batch conversion | [Download midi2mml.py](https://github.com/undermoistmoss/midi-to-ardupilot-tune/raw/main/midi2mml.py) |


## Quick start (web page)

1. Open the live page, or open the downloaded `index.html` in Edge, Chrome or Firefox.
2. Click **Choose a .mid file** and select your MIDI file.
3. Pick the melody track from the **Track** dropdown.
4. Copy the generated MML and paste it into the [ToneTester](https://firmware.ardupilot.org/Tools/ToneTester/) to hear it.

Example output:

```
MFT140O3C4D4E4F4.G8O4C2
```

This means: tempo 140, octave 3, then C, D, E, a dotted F, a short G, then C in octave 4.

### Page options

| Option | Description |
| --- | --- |
| Track | Which MIDI track to convert, or all tracks (highest note wins) |
| Tempo | Override the tempo (ArduPilot accepts 32-255 BPM) |
| Timing grid | Round note timing to 1/16 or 1/32 notes |
| Octave shift | Move the whole tune up or down by whole octaves |
| Include drum channel | Off by default |
| Max notes | Truncate the tune to the first N notes (0 = all) |
| Preview | Plays a rough square-wave version in the browser |

## Quick start (Python script)

Requires Python 3 and the `mido` library.

```
pip install mido
python midi2mml.py song.mid --list        # show tracks and note counts
python midi2mml.py song.mid --track 1     # convert one track
```

### Script options

| Flag | Description |
| --- | --- |
| `--list` | List the tracks in the file and exit |
| `--track N` | Convert only track N (default: all tracks) |
| `--tempo BPM` | Override the tempo (32-255) |
| `--grid 16\|32` | Timing resolution (default 16) |
| `--octave-shift N` | Shift the whole tune by N octaves |
| `--max-chars N` | Warn if the output is longer than N characters |
| `--drums` | Include the drum channel |

The MML is printed to standard output, and a summary goes to standard error. To save it to a file, use `python midi2mml.py song.mid --track 1 > tune.txt`.

## How it works

- **Parsing:** pairs note-on and note-off events and uses the MIDI tempo map to convert ticks to seconds.
- **Monophonic reduction:** the buzzer plays one note at a time. For chords the highest note is kept, and a new note cuts off the previous one.
- **Quantizing:** note starts and ends are rounded to the chosen grid. Gaps become rests (`P`).
- **Output:** durations become MML lengths (`1`, `2`, `4`, `8`, `16`, `32`, with dotted variants). Durations that do not fit one length are split into several notes. Sharps are written with `+`. Octaves are written only when they change.

## Notes and limitations

- **Octave:** MIDI middle C (note 60) maps to `O3`, following the GW-BASIC convention. If the tune sounds an octave off, use the octave shift.
- **Range:** octaves are clamped to O0-O6.
- **Length:** ArduPilot limits tune length, so keep it short (a hook of a few bars works best) and check the limits for how you load the tune.
- **Ties:** MML has no tie symbol, so long notes that do not fit one length are re-articulated.
- **Preview:** the web preview uses the MIDI file's own timing and ignores the tempo override. Use the ToneTester as the real check.
- **Time format:** MIDI files that use SMPTE time division are not supported.

## Repository contents

| File | Purpose |
| --- | --- |
| `index.html` | The converter web page (also served as the live page) |
| `midi2mml.py` | The command-line converter |
| `README.md` | This file |
