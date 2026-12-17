# Zoom LiveTrak L6 — Custom Firmware Cheat Sheet

**Firmware 2.0.1** (built on Zoom's v1.20)

For the original Zoom LiveTrak L6 (not the L6max) running this custom firmware.

## Sound pads — Custom Controls mode

Pads are listed from top to bottom.

| Pad | Action | Indication |
|---|---|---|
| **1 — Settings** | Hold for effects, controller knobs, MIDI switches and Reset | Off when idle; lit while held |
| **2 — AUX Send Point** | Hold to edit pre/post-fader send points | Off when idle; lit while held |
| **3 — Mixer/Controller** | Return all controller pages to mixer, or restore the remembered pages | Dim in mixer; blinking if any controller page is active |
| **4 — AUX Mute** | Toggle mute for both AUX outputs | Steady when off; blinking when muted |

**AUX Mute leaves MASTER/headphones playing.** While muted, unmuted channels’ MUTE buttons blink; muted channels’ MUTE buttons remain steadily lit. If all channels are muted, only the AUX Mute pad blinks among these buttons.

### Hold Pad 1 — Settings

| Control | Function |
|---|---|
| Encoder 1 | Selected effect’s first parameter |
| Encoder 2 | Selected effect’s second parameter |
| Encoders 3–4 | Inactive, rings off |
| Encoder 5 | Controller ramp, from Off to maximum |
| Encoder 6 | Controller sensitivity, from 1× to 8× |
| Pad 2 | Toggle Mixer Control via MIDI: **solid = off; blinking = on** |
| Pad 3 | Toggle MIDI Out mode: **solid = Out; blinking = Thru** |
| Pad 4 | First press arms Reset and blinks; second press performs Reset |

| Effect | Encoder 1 | Encoder 2 |
|---|---|---|
| Hall | Decay | Tone |
| Room | Decay | Tone |
| Spring | Dwell | Tone |
| Delay | Time | Feedback |
| Echo | Time | Repeat |

SEL still selects the effect. Encoders 1–2 follow that selection. Switching with SEL retains the edits for the effect you leave; the persistent save is requested when you release Pad 1. Pad 1 stays lit while held. Pad 4 is off until Reset is armed. Page buttons retain their current indication.

**Sensitivity** sets how far all 54 controller knobs move per count. Each step adds 1/16×. At 1.5×, consecutive single counts move the value by 1, then 2, then 1, then 2.

**Ramp** adds speed when you turn the same knob quickly. At maximum it multiplies the step by 8 for turns 15 ms apart or faster. The boost fades to zero at 120 ms. Scaled turns move at most 32 MIDI values per event. At 1× with ramp Off, turns use the original count unchanged.

Both rings show the full adjustment range. Release Pad 1 to save changes. These settings apply only to physical controller turns. Mixer controls and incoming MIDI values work as before.

**Release Pad 1 to cancel an armed reset.** Reset is unavailable while recording or the recorder is busy.

### Hold Pad 2 — AUX Send Point

- AUX1 is selected first. Press AUX1 or AUX2 while holding the pad to choose the send.
- Turn a channel encoder left for **Pre** or right for **Post**.
- The ring shows **far left = Pre; far right = Post**.
- Release Pad 2 to return to the previous page.
- Pad 2 is lit while held; the selected AUX button is bright and steady, with the other selectors off. Other pads keep their normal custom-mode indications.

In stereo AUX mode, **AUX1’s send levels and send points govern the stereo pair**. AUX2 remains editable, but its independent settings become audible only in mono AUX mode.

## Stereo AUX, controller pages and the level knob

**Hold AUX1 + AUX2 for 1.5 seconds** to toggle stereo AUX. In stereo, AUX1 carries left and AUX2 carries right, following channel pan. The internal effect return and native sound-pad audio are not added to the AUX mix.

**Hold a single page button for 1.5 seconds** to toggle that page between mixer and controller operation. All nine encoder pages can be controllers, giving 54 assignments.

Pad 3 remembers which pages were controllers when you return everything to mixer. Press it again to restore them. Holding a page to enable a controller while everything is in mixer starts a new remembered selection. With nothing remembered, Pad 3 does nothing.

### Selected AUX button indication

The same indication applies to AUX1 and AUX2 outside the held send-point editor.

| Mode | Mixer page | Controller page |
|---|---|---|
| Mono AUX | Bright, steady | Bright, blinking |
| Stereo AUX | Dim, steady | Dim, blinking |

**The SOUND PAD level knob follows pad mode:**

- **Custom Controls:** master level for both AUX outputs, in mono or stereo. Full clockwise preserves the existing AUX level; minimum silences it.
- **Native Sound Pads:** original sound-pad level control.

Native sound-pad level stays at its last value while the knob controls AUX. Returning to native mode applies the knob’s current position, so that level can jump.

## Returning to native sound pads

**Hold all four sound pads together for two seconds.** This switches between Custom Controls and Native Sound Pads; all four LEDs briefly blink to confirm. Release all four before using individual pads.

Native pad LEDs are off with no sample assigned, steady with a sample assigned, and blinking during playback.

The choice survives reboot. Switching clears AUX Mute and stops native pad playback. Native pad presses have a 120 ms recognition window for this combination.

Stereo AUX remains available through AUX1+AUX2, and controller pages remain available through page holds, even in native pad mode.

## Scenes A / B / C

| Gesture | Result |
|---|---|
| Short press a saved scene | Arm it; its button blinks |
| Press the same scene again within **5 seconds** | Recall it |
| Press a different saved scene | Move the armed selection there |
| Hold a scene until steadily lit | Save/overwrite, without recalling first |
| Hold **custom Pad 1**, then tap a scene | Erase that slot; release the scene while Pad 1 is still held |
| Tap an empty scene | Nothing; its LED stays off |
| Hold an empty scene | Save into that slot |

The selected saved scene is bright and steady; other saved scenes are dim and steady. Editing settings does not cause “changed from saved” blinking. MIDI Program Change recall remains immediate.

**Scene scope:** native mixer controls, input modes, AUX send points, effects, stereo AUX mode, mixer MIDI channel/control-enable/Out–Thru/CC assignments, controller assignments, and active/remembered controller pages.

**Scenes leave AUX Mute, native/custom pad mode, native Sound Pad settings, controller sensitivity, ramp and controller feedback values untouched.** Erasing a scene does not change the current mix.

Re-save older scenes to include the extra settings. Until then, they recall their native mixer settings and leave the extra settings as currently configured.

## Reset and reboot

**Reset:** hold Pad 1, press Pad 4 twice. Returns channel levels/sends to zero, EQ/pan to center, AUX points to Post, effects to the captured baseline, and MIDI/system settings to that baseline. Stereo AUX and AUX Mute turn off; controller pages return to mixer, with no remembered set and values zero. Controller assignments return to **the channel 16 defaults listed below**. Controller sensitivity returns to **1×** and ramp to **Off**.

Reset preserves native Sound Pad settings, note/file assignments, samples and saved scenes.

| Survives reboot | Starts fresh after reboot |
|---|---|
| Stereo AUX, send points, MIDI assignments/settings, native/custom pad choice, controller sensitivity and ramp, saved scenes | AUX Mute off; all controller pages in mixer; remembered page set empty; controller values zero |

Allow about 15 seconds after saved-setting changes before powering off. Saved scenes can restore their controller selections when recalled.

---

## Default Reset Assignments

All CC numbers in this section are decimal.

### Native mixer - MIDI channel 1

| Control | Ch 1 | Ch 2 | Ch 3 | Ch 4 | Ch 5 | Ch 6 |
|---|---|---|---|---|---|---|
| HIGH | 1 | 2 | 3 | 4 | 5 | 6 |
| FREQ | 11 | 12 | 13 | 14 | 15 | 16 |
| MID | 21 | 22 | 23 | 24 | 25 | 26 |
| LOW | 33 | 34 | 35 | 36 | 37 | 38 |
| AUX1 | 43 | 44 | 45 | 46 | 47 | 48 |
| AUX2 | 53 | 54 | 55 | 56 | 57 | 58 |
| EFX | 63 | 64 | 65 | 66 | 67 | 68 |
| PAN | 73 | 74 | 75 | 76 | 77 | 78 |
| LEVEL | 83 | 84 | 85 | 86 | 87 | 88 |
| MUTE | 93 | 94 | 95 | 102 | 103 | 104 |

MONO×2 CH3: CC109; MONO×2 CH4: CC110; USB CH5: CC113; USB CH6: CC114; Effect Type: CC117; Compressor: CC119.

### Controller pages - MIDI channel 16

**2.0.1** skips bank select, data entry, pedal and sound controller CCs that hosts may intercept. MID encoder 1 now sends CC33. On startup, the L6 updates the live map and each saved scene independently. Only maps matching all 54 old defaults change. Customised maps stay intact.

| Page | Encoder 1 | Encoder 2 | Encoder 3 | Encoder 4 | Encoder 5 | Encoder 6 |
|---|---|---|---|---|---|---|
| HIGH | 20 | 21 | 22 | 23 | 24 | 25 |
| FREQ | 26 | 27 | 28 | 29 | 30 | 31 |
| MID | 33 | 34 | 35 | 36 | 37 | 39 |
| LOW | 40 | 41 | 42 | 43 | 44 | 45 |
| AUX1 | 46 | 47 | 48 | 49 | 50 | 51 |
| AUX2 | 52 | 53 | 54 | 55 | 56 | 57 |
| EFX | 58 | 59 | 60 | 61 | 62 | 63 |
| PAN | 85 | 86 | 87 | 88 | 89 | 90 |
| LEVEL | 107 | 108 | 109 | 110 | 111 | 112 |

Mixer Control via MIDI: enabled. MIDI Out: Out. Native Sound Pad MIDI note assignments are preserved.

---

## Added SysEx messages

All bytes below are **hexadecimal**. `tt` is a request token **00–7E**, echoed in the reply; **7F is reserved**. Placeholders represent bytes, not literal text.

Use **L6 for L6 Editor Port**. First verify the L6 identity and request its stock configuration to open the Editor session:

```text
Identity request:       F0 7E 00 06 01 F7
Expected L6 1.20 reply: F0 7E 00 06 02 52 72 00 0B 00 31 2E 32 30 F7
Configuration request: F0 52 00 00 2B F7
```

The configuration reply starts `F0 52 00 00 2A` and is 139 bytes. The firmware still identifies as 1.20; that alone does not identify the custom build. Custom SysEx delivery is established on the Editor USB port, not on DIN. Controller CC traffic uses **L6 Mixer Control Port**.

### Stereo AUX — command 09, version 01

```text
Request: F0 52 00 00 6F 09 01 tt op F7
Reply:   F0 52 00 00 6E 09 01 tt ss mm F7
```

`op`: **00 mono; 01 stereo; 02 query**. `mm`: 00 mono / 01 stereo.

On-board changes can send an unsolicited reply with `tt=7F`, `ss=04`.

### Mixer snapshot — command 0A, version 01

```text
Request: F0 52 00 00 6F 0A 01 tt 00 F7
Reply:   F0 52 00 00 6E 0A 01 tt ss count [values] F7
```

Success has `count=42` hex: **66 values, 77 bytes total**. Values are ordered by group, channels 1–6 within each group:

**HIGH → FREQ → MID → LOW → AUX1 → AUX2 → EFX → PAN → LEVEL → MUTE**, followed by **MONO×2 CH3, MONO×2 CH4, USB CH5, USB CH6, effect type, compressor**.

Continuous values are 00–7F; switches 00/7F. Effect type values are **00 Hall, 1A Room, 33 Spring, 4D Delay, 66 Echo**. Invalid native values produce status 03 with count 00. This snapshot excludes effect parameters and send points, which remain in the stock configuration reply.

### Controller pages — command 0B, version 02

| Page | Hex |
|---|---|
| HIGH / FREQ / MID / LOW | 00 / 01 / 02 / 03 |
| AUX1 / AUX2 / EFX / PAN / LEVEL | 04 / 05 / 06 / 07 / 08 |
| All pages, queries only | 7F |

`pp` = page; `kk` = encoder 00–05; `ch` = MIDI channel 00–0F (channels 1–16); `cc` = CC 00–7F; `mm` = 00 mixer / 01 controller.

```text
Query page or all: F0 52 00 00 6F 0B 02 tt 00 pp F7
Set page mode:    F0 52 00 00 6F 0B 02 tt 01 pp mm F7
Set assignment:   F0 52 00 00 6F 0B 02 tt 02 pp kk ch cc F7
Query all values: F0 52 00 00 6F 0B 02 tt 03 7F F7
```

Replies:

```text
One page (30 bytes):
F0 52 00 00 6E 0B 02 tt ss pp mm [6 channels] [6 CCs] [6 values] F7

All pages (182 bytes):
F0 52 00 00 6E 0B 02 tt ss 7F [9 modes] [54 channels] [54 CCs] [54 values] F7

All values only (65 bytes):
F0 52 00 00 6E 0B 02 tt ss 7F [54 values] F7
```

Arrays use page order above, then encoders 1–6. Duplicate controller assignments and assignments conflicting with native mixer controls are refused. Incoming assigned CCs update controller values even while their page is in mixer mode.

**Example: HIGH encoder 1 → channel 16, CC20:**

```text
F0 52 00 00 6F 0B 02 01 02 00 00 0F 14 F7
```

### SOUND PAD knob status — command 0C, version 01

```text
Request: F0 52 00 00 6F 0C 01 tt 00 F7
Reply:   F0 52 00 00 6E 0C 01 tt ss stereo value F7
```

`stereo` is 00/01; `value` is the physical knob reading 00–7F. This is read-only. The stereo flag describes routing, not knob ownership; use pad-mode status below to determine its function.

### Native/custom pad mode and status — command 0D, version 01

```text
Request: F0 52 00 00 6F 0D 01 tt op F7
Reply:   F0 52 00 00 6E 0D 01 tt ss native auxMute a0 a1 r0 r1 F7
```

`op`: **00 Custom Controls; 01 Native Sound Pads; 02 query**.

`native`: 00 custom / 01 native. `auxMute`: 00 unmuted / 01 muted. Active controller-page mask = `a0 + 128×a1`; remembered mask = `r0 + 128×r1`. Bits 0–8 follow the page order above.

Setting pad mode saves the choice. Changing modes clears AUX Mute. AUX Mute is reported here but has no separate SysEx setter.

### Status codes and boundaries

`ss`: **00 success; 01 busy/refused; 02 unavailable; 03 invalid values or disallowed assignment; 04 unsolicited stereo-mode change**. Codes apply where supported by each command. Malformed requests may be ignored without a reply.

There are no added dedicated SysEx commands for scene save/erase, global controller suspend/restore, or Reset. Scenes retain standard MIDI Program Change **0/1/2 for A/B/C**, on the configured mixer MIDI channel.


## Added notifications and controller selection

All messages use the open Editor USB session.

Unsolicited notification (12 bytes): `F0 52 00 00 6E 0E 01 7F 04 event value F7`.
Event 01 reports a successful scene recall; value 00/01/02 means A/B/C. Both physical and MIDI recalls notify after applying settings. Arming, saving and erasing do not.
Event 02 reports AUX Mute; value 00 off, 01 on. Reset and pad-mode clears also notify. No repeated unchanged-state events or replay of missed events.
Clients query state on load/reconnect and refresh after scene recall. Readback must not send values back or activate links.

Controller selection query: `F0 52 00 00 6F 0F 01 tt 00 F7`.
Set remembered selection: `F0 52 00 00 6F 0F 01 tt 01 r0 r1 F7`.
Reply (14 bytes): `F0 52 00 00 6E 0F 01 tt ss a0 a1 r0 r1 F7`.
Masks use page bits 0-8; mask = low + 128 times high. Low 00-7F, high 00-03. Success 00.
Setting the selection while all pages are in mixer preserves mixer view; the hardware toggle restores that selection. If any page is a controller, apply the new selection immediately. Empty selection returns all pages to mixer. Mixer positions and controller values are unchanged; this does not persist selection across reboot.

### Controller knob sensitivity and ramp — command 10, version 01

```text
Query: F0 52 00 00 6F 10 01 tt 00 F7
Set:   F0 52 00 00 6F 10 01 tt 01 ss rr F7
Reply: F0 52 00 00 6E 10 01 tt status ss rr F7
```

Both data bytes range from **00 to 70** (0–112 decimal). Sensitivity is 1× plus `ss` sixteenths, so **08** gives 1.5× and **70** gives 8×. Ramp `rr` runs from **00** (Off) to **70** (maximum).

A successful set returns **00** and requests a save only when a value changes. If either byte exceeds **70**, status **03** leaves both settings unchanged. The 12-byte reply includes the current settings.
