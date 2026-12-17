# Custom firmware for the Zoom LiveTrak L6

Unofficial firmware for the original **Zoom LiveTrak L6** (not the L6max).
It keeps everything the L6 normally does and adds performance controls:
custom sound-pad controls, a stereo AUX send, nine MIDI controller pages,
extended scenes and new Editor-port MIDI messages. Version **2.0.1**, made
from Zoom's own firmware **v1.20** (Zoom's current release).
Version 1.0.0 was built on Zoom's v1.10, which Zoom no longer offers.

This is independent work, not affiliated with or endorsed by Zoom. Zoom's
firmware is not included. You download it from Zoom, and the
[patcher page](https://bubasis.github.io/zoom-livetrak-l6/) turns it into the new firmware
file on your own computer. You can also [build it yourself](docs/setup.md).

Built on Thade O'Connor's
[zoom-l6-firmware](https://github.com/thade/zoom-l6-firmware) (MIT), which
provides the firmware patching toolchain, the stereo AUX send and the browser
patcher. This firmware does not include that project's overdub chain or take
history features. See [Credits](#licence-and-credits).

## What it adds

- **Custom sound-pad controls.** The four sound pads become:
  1. **Settings** (hold): effect parameters on encoders 1–2, controller knob
     ramp and sensitivity on encoders 5–6, Mixer Control via MIDI on/off,
     MIDI Out/Thru, and Reset.
  2. **AUX Send Point** (hold): set each channel's AUX 1/AUX 2 send to pre or
     post fader with its encoder.
  3. **Mixer/Controller**: return all controller pages to mixer, or bring back
     the ones you were using.
  4. **AUX Mute**: mute both AUX outputs while the main mix keeps playing.

  Hold all four pads for two seconds to switch back to Zoom's normal sound
  pads (and again to return). The choice is remembered.
- **Stereo AUX.** Hold **AUX 1 + AUX 2** for 1.5 seconds. AUX 1 becomes the
  left side and AUX 2 the right, placed by each channel's pan. In custom pad
  mode the **SOUND PAD** knob becomes a master level for both AUX outputs.
- **MIDI controller pages.** Hold any encoder page button (HIGH, FREQ, MID,
  LOW, AUX 1, AUX 2, EFX, PAN, LEVEL) for 1.5 seconds to turn that page into
  six MIDI controller knobs: up to 54 assignable controls, each with its own
  channel and CC. Knob sensitivity (1× to 8×) and a ramp that speeds up fast
  turns are adjustable from the Settings pad.
- **Extended scenes A/B/C.** Scenes also save stereo AUX, MIDI settings,
  controller assignments and controller pages. A short press arms a scene and
  a second press within five seconds recalls it, so a stray tap can't change
  your mix. Hold pad 1 and tap a scene to erase it. MIDI Program Change recall
  is still immediate.
- **Editor-port MIDI.** New SysEx messages let software read the full mixer
  state, set controller pages and stereo AUX, switch pad modes, and get
  notified when a scene is recalled or AUX Mute changes.

The full reference, including every gesture, LED meaning, default CC map and
SysEx message, is in the [cheat sheet](docs/cheat-sheet.md). For a step-by-step
guide with worked SysEx examples, read the [supplemental manual](docs/manual.md)
(also as a PDF, with the cheat sheet, on the
[2.0.1 release page](https://github.com/Bubasis/zoom-livetrak-l6/releases/tag/v2.0.1)).

## Before you install

- **This replaces your mixer's firmware.** The small built-in program that
  performs updates is never changed, so you can always put Zoom's own firmware
  back from the card (see [If the mixer won't start](#if-the-mixer-wont-start-after-an-update)).
- **Zoom's licence forbids altering or reverse-engineering its firmware
  without permission.** Installing this is your decision and your
  responsibility. This project's MIT licence covers its own code only and
  comes with no warranty.
- **Tested on one mixer.** These features are used regularly on one L6. Every
  feature is also covered by offline tests that run the firmware's own code
  in an emulator, but not every combination has been tried on real hardware.

## What you need

- A Zoom LiveTrak **L6** (not the L6max) with firmware v1.20, and a microSD
  card that was formatted in the L6.
- A computer with a web browser. In Chrome or Edge the patcher page can also
  send the file to the mixer for you; in any other browser you copy it to
  the card yourself.
- Zoom's own v1.20 firmware download (the patcher page links to it).

## Install

1. **Make the firmware file.** Open the
   [patcher page](https://bubasis.github.io/zoom-livetrak-l6/), download Zoom's v1.20 zip
   from the link there, and drop the zip on the page. It makes `L6.BIN` on
   your computer; nothing is uploaded. In Chrome or Edge the page can then
   send the file to the mixer for you: follow its steps, then skip to
   **Update the mixer** below.
2. **Copy `L6.BIN` to the card** (if the page didn't do it for you). Either
   put the card in a card reader, or connect the mixer by USB and click
   **File Transfer Mode** in ZOOM L6 Editor (Zoom's free app). Copy `L6.BIN`
   to the card's top folder, next to `RECORDER` and `SOUND_PAD`, replacing
   any `L6.BIN` already there. Then eject the card.
3. **Update the mixer.** Power it from its USB port (batteries may not be
   enough). Switch it off with the card in. Hold **PLAY/STOP**, then press
   and hold **POWER** until the power light comes on; let go. The light
   blinks green slowly while it updates (about 30 seconds), then quickly
   when it's done. Don't switch off during the update. Then switch the mixer
   off and on again.
   - Quick **red** blinking means the update failed: switch off, check that
     `L6.BIN` is in the card's top folder, and try again.
   - If the mixer stays dark afterwards, see
     [If the mixer won't start](#if-the-mixer-wont-start-after-an-update).

The firmware still reports itself as version 1.20, so the mixer's version
screen can't tell you which firmware is installed.

## Using it

Quick start; the [cheat sheet](docs/cheat-sheet.md) has the details.

| Do this | Result |
|---|---|
| Hold **AUX 1 + AUX 2** for 1.5 s | Switch between two mono AUX sends and one stereo send |
| Hold a **page button** for 1.5 s | Switch that page between mixer and MIDI controller |
| Hold **pad 1** | Settings: encoders 1–2 edit the selected effect, encoder 5 = controller ramp, encoder 6 = controller sensitivity; pad 2 = MIDI control, pad 3 = Out/Thru, pad 4 twice = Reset |
| Hold **pad 2** | AUX send points: pick AUX 1/2, turn a channel encoder left for pre, right for post |
| Press **pad 3** | All controller pages back to mixer, or restore them |
| Press **pad 4** | AUX Mute on/off |
| Hold **all four pads** for 2 s | Switch between custom controls and Zoom's sound pads |
| Tap a **scene**, tap again within 5 s | Recall it |
| Hold a **scene** | Save it |
| Hold **pad 1**, tap a **scene** | Erase it |

**Reset** (hold pad 1, press pad 4 twice) returns levels, sends, EQ, pan,
effects and MIDI settings to defaults and restores the default controller
map (channel 16, see the controller table in the cheat sheet). It keeps your sound-pad samples and saved scenes.

Allow about 15 seconds after changing saved settings before powering off.

## Going back to Zoom's firmware

Copy the `L6.BIN` from Zoom's own zip to the card's top folder (replacing
this one), then update the mixer as in [Install, step 3](#install). Your
recordings, pad sounds and normal settings stay. Zoom's firmware ignores the
extra settings this firmware stored.

## If the mixer won't start after an update

A firmware that gets stuck while starting leaves the mixer dark, with no
lights, and your computer doesn't see it over USB. The mixer is not broken.
You can fix it from the card.

1. **Put Zoom's own firmware on the card.** Take the card out, put it in a
   card reader on your computer, and copy the `L6.BIN` from Zoom's own v1.20
   zip into the card's top folder, replacing the one there. Put the card back
   in the mixer.
2. **Switch the mixer off completely.** Unplug *both* USB cables and take
   out the batteries, since any one of them can keep it powered.
3. **Update as usual.** Plug USB power back in, hold **PLAY/STOP**, then
   press and hold **POWER** until the power light comes on; let go. Wait for
   the slow green blinking to turn quick, then switch off and on.

This works because the update is done by a small built-in program that runs
*before* the firmware starts, and this firmware never changes it (the image review
checks that those bytes are identical to Zoom's). The upstream project tested
this recovery with a deliberately broken firmware; see its
[experiment 18](https://github.com/thade/zoom-l6-firmware/tree/main/experiments/18-recovery-hang).

## Building and developing

- **[Build from source](docs/setup.md).** macOS or Linux, Python 3.12 or
  newer; the build produces `release/2.0.1/L6.BIN` and checks that it matches
  the published image exactly.
- Source: `src/capture/master/` (the added firmware code, C and Thumb
  assembly), `tools/firmware/` (patch planning, packing and image assembly),
  `tests/emulation/` (offline tests that run the firmware's own instructions
  in an emulator), `patcher/` (the browser patcher).

## Licence and credits

MIT licence: see [LICENSE](LICENSE). Zoom, LiveTrak and L6 are trademarks of
Zoom Corporation.

- Firmware patching toolchain, stereo AUX send, linked AUX limiters and the
  browser patcher: [Thade O'Connor](https://github.com/thade/zoom-l6-firmware)
  (MIT), from commit `e2123354a52ff43e90cb2b4aeabec755cf4c1971`.
- The patcher's File Transfer Mode message sequence follows
  [philmillman/zoom-l6-companion](https://github.com/philmillman/zoom-l6-companion)
  (MIT) and Magicking/L6-MassStorage, as credited upstream.
