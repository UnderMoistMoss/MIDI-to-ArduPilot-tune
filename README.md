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

If a link doesn't start a download, right-click it and choose **Save link as...**. You can also open the file in the repo and use the download button.

## Quick start (web page)

1. Open the live page, or open the downloaded `index.html` in Edge, Chrome or Firefox.
2. Click **Choose a .mid file** and select your MIDI file.
3. Pick the melody track from the **Track** dropdown.
4. Click the **ArduPilot ToneTester** link at the top of the page. It opens the tester with your tune already loaded. You can also copy the MML and paste it in yourself.

Example output:

```
MFT140O2CDEF.G8O3C2
```

This means: tempo 140, octave 2 (which holds middle C on ArduPilot), then C, D, E and a dotted F as quarter notes (4 is the default length), a short G, then C in octave 3.

### Page options

| Option | Description |
| --- | --- |
| Track | Which MIDI track to convert, or all tracks (highest note wins) |
| Tempo | The tune's tempo and playback speed (ArduPilot accepts 32-255 BPM) |
| Timing grid | Round note timing to 1/16 or 1/32 notes |
| Octave shift | Move the whole tune up or down by whole octaves |
| Include drum channel | Off by default |
| Avoid dotted notes | On by default and recommended. Splits dotted notes into two plain notes so the timing comes out correct in the ToneTester. The tune is a bit longer |
| Write every note length explicitly | Compatibility mode: no default `L`, output starts with `MFT`. Longer, but the closest match to ToneTester-style tunes |
| Max notes | Truncate the tune to the first N notes (0 = all) |
| Shorten to 99 characters | Button that sets Max notes to the most notes that fit in 99 characters |
| Preview | Plays the generated MML in the browser using ArduPilot's own timing rules, so it should match the ToneTester |
| Timing check | Shows how far the firmware's timing ends up from the MIDI (worst and average note start) |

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
| `--tempo BPM` | Tempo and playback speed (32-255) |
| `--grid 16\|32` | Timing resolution (default 16) |
| `--octave-shift N` | Shift the whole tune by N octaves |
| `--max-chars N` | Warn if the output is longer than N characters (default 99) |
| `--drums` | Include the drum channel |
| `--allow-dots` | Use dotted notes (shorter output, but they can drift out of time in the ToneTester). By default dotted notes are split into two plain notes |
| `--explicit` | Write every note length (compatibility mode, longer output) |

The MML is printed to standard output, and a summary goes to standard error. To save it to a file, use `python midi2mml.py song.mid --track 1 > tune.txt`.

## How it works

- **Parsing:** pairs note-on and note-off events and uses the MIDI tempo map to convert ticks to seconds.
- **Monophonic reduction:** the buzzer plays one note at a time. For chords the highest note is kept, and a new note cuts off the previous one.
- **Quantizing:** note starts and ends are measured in beats and rounded to the chosen grid, then written at one integer tempo so the rhythm stays aligned. Gaps become rests (`P`). Because ArduPilot plays dotted notes slightly short, the converter tracks the real elapsed time and corrects for it, so timing errors stay under half a grid step instead of building up.
- **Output:** the most common note length becomes the default `L` so it can be left out, saving characters. Durations become MML lengths (`1`, `2`, `4`, `8`, `16`, `32`, with dotted variants). Durations that do not fit one length are split into several notes. Sharps are written with `+`. Octaves are written only when they change.

## Notes and limitations

- **Octave:** ArduPilot numbers octaves differently from GW-BASIC. MIDI middle C (note 60) is `O2`, and `O2A` is 440 Hz. Use the octave shift if a tune sits too high or low.
- **Range:** octaves are clamped to O0-O6 (about 65 Hz to 3.9 kHz).
- **Length:** The ArduPilot firmware keeps only the first 99 characters of a tune; the ToneTester and the page's preview play the whole thing. The page and script warn when you go over 99. Keep it to a short hook, or use Max notes.
- **Timing:** triplets, swing and other off-grid rhythms get rounded to the grid. Try the 1/32 grid and watch the timing check. The file's tempo changes are ignored and it is converted at a single tempo.
- **Ties:** MML has no tie symbol, so long notes that do not fit one length are re-articulated.
- **Time format:** MIDI files that use SMPTE time division are not supported.

## Repository contents

| File | Purpose |
| --- | --- |
| `index.html` | The converter web page (also served as the live page) |
| `midi2mml.py` | The command-line converter |
| `README.md` | This file |
