# ZOOM LiveTrak L6 Custom Firmware

**Supplemental Manual · Custom firmware 2.0.0 · Based on ZOOM firmware 1.20**

Josh Francis · 14 December 2026

This manual explains the custom firmware additions for the **original LiveTrak L6**. It supplements the [official ZOOM L6 manual](https://zoomcorp.com/manuals/l6-en/); it is not a guide to normal mixer operation. This is an independent project, not affiliated with or endorsed by ZOOM.

## Contents

1. [Installation and Compatibility](#installation-and-compatibility)
2. [Stereo AUX Mode](#stereo-aux-mode)
3. [Custom-Pad Mode](#custom-pad-mode)
4. [MIDI-Controller Pages](#midi-controller-pages)
5. [Scenes](#scenes)
6. [MIDI Commands](#midi-commands)
7. [SysEx Examples](#sysex-examples)
8. [Quick Reference](#quick-reference)
9. [Troubleshooting and Known Limitations](#troubleshooting-and-known-limitations)
10. [About and Credits](#about-and-credits)

Useful shortcuts: [AUX Master Volume](#aux-master-volume) · [Sensitivity and Ramp](#controller-sensitivity-and-ramp) · [Controller Assignments](#controller-assignments) · [MIDI Session Setup](#open-an-editor-session)

<a id="installation-and-compatibility"></a>
## 1. Installation and Compatibility

### Supported hardware

This firmware is for the **original ZOOM LiveTrak L6**, using ZOOM firmware **1.20 as its base**. The custom release described here is **2.0.0**. Custom firmware 1.0.0 used the older ZOOM 1.10 base.

**It is not for the L6max.** Download the firmware for the original L6, not the similarly named L6max.

This is a complete replacement firmware image, not an add-on installed alongside the original firmware. It is an independent modification, not made or supported by ZOOM.

### Before you begin

You will need:

- ZOOM's original **L6 firmware v1.20** download.
- A computer with a web browser.
- A compatible microSD card prepared for use in the L6.
- Reliable USB power for the mixer.

Back up important recordings before working with the card. Do not format a card containing files you want to keep. Keep the official firmware download so you can return to stock operation later.

### Create the custom firmware file

1. Open the [L6 Custom Firmware page](https://bubasis.github.io/zoom-livetrak-l6/).
2. Follow its link to ZOOM's support page and download **L6 Firmware v1.20** for the original L6.
3. Keep the downloaded **L6_v1.20_E.zip** file zipped.
4. Read the installation notice and select the acknowledgment checkbox.
5. Drop the ZIP onto the page, or use **Choose the file**. The original **L6.BIN** extracted from that ZIP is also accepted.
6. Wait for the page to generate and check the custom firmware.

The conversion happens **locally in your browser**. Your firmware file is not uploaded, and the page does not contain ZOOM's original firmware.

The patcher accepts only the exact supported firmware. If it rejects your file, check the model, version and whether the download completed.

### Put the file on the card

Choose either method below.

#### Option A — Transfer through the browser

Use **Chrome or Edge on a computer**.

1. Start the L6 normally with its microSD card inserted, and connect it to the computer by USB.
2. Close **ZOOM L6 Editor**.
3. Under **Send it to the mixer**, select **Connect** and allow MIDI access when requested.
4. Select **Open** to enter File Transfer Mode. The mixer temporarily pauses normal operation, and its card appears as a drive.
5. Select **Choose**, then select the card's top-level folder containing **RECORDER** and **SOUND_PAD**.
6. Allow file access so the page can write **L6.BIN**.
7. Safely eject the card using Finder or Windows' Safely Remove Hardware.
8. Select **I've ejected the card**, then **Leave** to exit File Transfer Mode.

Writing the file to the card does not install it. Continue to **Update the mixer** below.

#### Option B — Copy the file yourself

1. Select **Download L6.BIN** on the patcher page.
2. Access the card using a card reader, or use **File Transfer Mode** in ZOOM L6 Editor.
3. Copy the generated **L6.BIN** into the card's top-level folder, replacing any existing file with that name.
4. Safely eject the card before removing it or leaving File Transfer Mode.

The card should look like this:

```text
L6.BIN
RECORDER/
SOUND_PAD/
```

### Update the mixer

1. Keep the L6 powered through USB-C and switch it off.
2. Insert the prepared card if it is not already installed.
3. Hold **PLAY/STOP**, then hold **POWER** until the power indicator lights. Release the buttons.
4. Wait while the indicator blinks green slowly, normally about **30 seconds**.
5. Rapid green blinking indicates completion. Switch the mixer off and start it normally.

**Do not disconnect power or remove the card during installation.**

Rapid red blinking indicates failure. Switch off, check the card and file, then retry. See the [official ZOOM firmware update guide](https://zoomcorp.com/documents/3579/L6_Firmware_Update_Guide_EN.pdf) and the project's [recovery instructions](https://github.com/Bubasis/zoom-livetrak-l6/tree/main/firmware#if-the-mixer-wont-start-after-an-update).

### Check the custom features

Hold **HIGH** for approximately **1.5 seconds**. Its blinking indicator identifies MIDI-controller operation. Repeat the gesture to return it to mixer operation. Check your audio routing and output levels before use.

See [MIDI-Controller Pages](#midi-controller-pages).

### Return to official firmware

Extract the original **L6.BIN** from ZOOM's firmware ZIP. Copy that original file to the card in place of the custom file, then repeat the update procedure.

Custom features will no longer be available. Do not rely on custom settings surviving a rollback and later reinstallation; document important assignments first.

[Back to contents](#contents)

<a id="stereo-aux-mode"></a>
## 2. Stereo AUX Mode

Stereo AUX mode turns AUX1 and AUX2 into a single stereo mix:

- **AUX1 carries the left channel.**
- **AUX2 carries the right channel.**

This lets you send a stereo mix to a PA, monitor system, recorder or another stereo destination.

### Turn stereo AUX on or off

Hold **AUX1 and AUX2 together for approximately 1.5 seconds**, then release. Repeat the gesture to return to two independent mono AUX sends.

### Build the stereo mix

In stereo mode:

- Each channel's **AUX1 send level** controls how much of that channel enters the stereo AUX mix.
- Each channel's **PAN/balance** determines its left/right position.
- Each channel's **AUX1 pre/post setting** determines whether its send follows the channel level.

AUX2's independent send settings are retained but do not control the stereo mix. They become effective again when you return to mono AUX operation.

The AUX limiters are linked in stereo mode to preserve the stereo image.

### Recognize the current mode

When an AUX page is selected, its button indicates the routing mode:

| Selected AUX button | Routing mode |
| --- | --- |
| Bright | Independent mono AUX sends |
| Dim | Stereo AUX |

Blinking indicates that the selected page is operating as a MIDI-controller page. Brightness still identifies mono or stereo AUX routing.

### After powering off

The stereo AUX setting is remembered across power cycles.

### AUX output volume

In **custom-pad mode**, the SOUND PAD knob controls both AUX output levels together. This also works in mono AUX mode. See [AUX Master Volume](#aux-master-volume) for details.

[Back to contents](#contents)

<a id="custom-pad-mode"></a>
## 3. Custom-Pad Mode

Custom-pad mode replaces the four SOUND PAD buttons' sample functions with mixer and MIDI-controller shortcuts. It also turns the SOUND PAD volume knob into an AUX master volume control.

### Switch between custom and native pads

Hold **all four SOUND PAD buttons together for two seconds**, then release all four buttons.

The pad LEDs flash briefly to confirm the switch. Repeat the gesture to return to native sound-pad operation.

The selected mode is remembered across power cycles. Allow approximately **15 seconds** after switching before powering off so the setting can finish saving.

Switching modes stops any active sound-pad playback but preserves your sample assignments and files. Returning to native mode clears AUX Mute.

**Switching to native mode also removes AUX master attenuation. If you had turned down AUX Master Volume, the AUX outputs can become louder.** See [AUX Master Volume](#aux-master-volume) below.

### Custom-pad controls

The pads are numbered **from top to bottom**.

| Pad | Function |
| --- | --- |
| 1 — Settings | Hold to access effect parameters, controller response, MIDI settings and reset. |
| 2 — AUX Send Point | Hold to edit AUX pre/post settings. |
| 3 — Mixer/Controller | Press to suspend or restore your controller pages. |
| 4 — AUX Mute | Press to mute or restore both AUX outputs. |

<a id="pad-1-settings"></a>
### Pad 1 — Settings

Hold **Pad 1** to open the settings layer.

| Encoder | Function |
| --- | --- |
| 1–2 | Selected effect's two parameters |
| 3–4 | Inactive; rings remain dark |
| 5 | MIDI-controller ramp: Off to maximum |
| 6 | MIDI-controller sensitivity: 1× to 8× |

While holding Pad 1:

- **Pad 2** toggles Mixer Control via MIDI. Its LED is steady when disabled and blinking when enabled.
- **Pad 3** toggles MIDI Out/Thru. Its LED is steady for Out and blinking for Thru.
- **Pad 4** provides the two-step reset described below.

The effect controls are:

| Selected effect | Encoder 1 | Encoder 2 |
| --- | --- | --- |
| Hall | Decay | Tone |
| Room | Decay | Tone |
| Spring | Dwell | Tone |
| Delay | Time | Feedback |
| Echo | Time | Repeat |

If you select another effect while holding Pad 1, the encoders follow that selection. Release Pad 1 to leave the settings layer.

<a id="controller-sensitivity-and-ramp"></a>
### Controller Sensitivity and Ramp

Hold **Pad 1** to adjust how the MIDI-controller knobs respond. The rings on encoders 5 and 6 show their settings as levels, increasing from left to right.

#### Sensitivity — Encoder 6

Sensitivity determines how far a controller value moves for a given encoder movement.

Choose from **1× to 8×**, in fine steps of **1/16×**. Higher sensitivity covers more of the MIDI range with less turning. **1×** provides the original response.

#### Ramp — Encoder 5

Ramp adds acceleration for fast turns.

Slow turns keep the response selected by Sensitivity. Faster turns move farther, helping you travel quickly through a range while retaining finer adjustment with slow turns.

Set Ramp to **Off** for a consistent response regardless of turning speed.

In detail: at maximum Ramp, clicks of the same knob **15 ms apart or faster** move up to **8×** farther; the boost fades to nothing at **120 ms** between clicks. Lower Ramp settings scale that boost down. A single click never moves a controller value more than **32** steps.

#### Scope and saving

One pair of settings applies to **all 54 MIDI-controller knobs**. Normal mixer controls and incoming MIDI feedback are unaffected. Controller values remain whole numbers from 0 to 127.

Release Pad 1 to save changes. Both settings survive restarting and are independent of scenes.

The custom Settings Reset and ZOOM's factory reset return **Sensitivity to 1×** and **Ramp to Off**.

See [MIDI Commands — Controller Sensitivity and Ramp](#sensitivity-and-ramp-commands).

<a id="reset-mixer-and-custom-settings"></a>
### Reset mixer and custom settings

1. Hold **Pad 1**.
2. Press and release **Pad 4** once to arm Reset. Pad 4 blinks.
3. Press and release **Pad 4** again to apply Reset.

Releasing Pad 1 before the second press cancels Reset. Reset is unavailable while recording or the recorder is busy.

Reset restores the defined mixer and custom-control defaults, including independent mono AUX sends, controller pages in mixer mode, and default controller assignments. It clears AUX Mute and returns Sensitivity to **1×** and Ramp to **Off**.

**Reset does not erase saved scenes, sound-pad settings, sample assignments or sample files.**

<a id="pad-2-aux-send-point"></a>
### Pad 2 — AUX Send Point

Hold **Pad 2** to edit whether each channel's AUX send is taken before or after its channel level.

- AUX1 is selected initially. Press **AUX1 or AUX2** to choose the send you want to edit.
- Turn a channel encoder **left for Pre** or **right for Post**.
- Its ring lights at the **left endpoint for Pre** or **right endpoint for Post**.

Release Pad 2 to return to the previous page.

Both sends remain editable in stereo AUX mode, but only **AUX1's send settings** control the stereo mix. AUX2's settings are retained for independent mono operation.

See [Stereo AUX Mode](#stereo-aux-mode).

<a id="pad-3-mixer-controller"></a>
### Pad 3 — Mixer/Controller

Press **Pad 3** to return all active MIDI-controller pages to mixer operation. Their selection is remembered. Press it again to restore those controller pages.

- **Dim:** all pages are operating as mixer pages.
- **Blinking:** one or more controller pages are active.

If you manually enable a controller page while all pages are in mixer operation, that starts a new remembered selection.

See [MIDI-Controller Pages](#midi-controller-pages) for individual page switching and MIDI assignments.

<a id="aux-mute"></a>
### Pad 4 — AUX Mute

Press **Pad 4** to silence both AUX outputs. Press it again to restore them.

AUX Mute leaves **MAIN output, headphones and individual channel mute settings unchanged**.

For example, you can connect the **AUX outputs to your speakers** and the **MAIN output to a monitor**. AUX Mute then lets you silence the speakers while continuing to monitor through MAIN and headphones.

While AUX Mute is active:

- Pad 4 blinks.
- MUTE buttons for normally unmuted channels blink.
- Already-muted channels remain steadily lit.

AUX Mute clears when you return to native sound-pad mode, apply the custom Reset, or restart the mixer. It is not saved or recalled with scenes.

<a id="aux-master-volume"></a>
### AUX Master Volume

In custom-pad mode, the **SOUND PAD knob controls both AUX output levels together**, whether AUX routing is mono or stereo.

- **Fully clockwise:** normal AUX output level, with no added boost.
- **Fully counterclockwise:** both AUX outputs are silent.

This control does not change MAIN/headphone levels or individual channel send settings.

#### What happens when you switch modes?

In **native sound-pad mode**, the knob returns to controlling sound-pad playback volume. AUX master attenuation is removed, returning the AUX outputs to their normal level.

**A reduced AUX master level is not retained while native mode is active. Switching to native mode can therefore increase AUX output volume.**

When you return to custom-pad mode, AUX Master Volume follows the knob's **current physical position**, not its previous custom-mode setting.

### What is remembered in custom-pad mode?

| Setting | After restarting |
| --- | --- |
| Custom/native pad mode | Remembered |
| Stereo AUX mode and AUX send points | Remembered |
| Controller MIDI assignments | Remembered |
| Controller sensitivity and ramp | Remembered |
| Active and remembered controller-page selections | Reset |
| Controller feedback values | Reset to zero |
| AUX Mute | Off |

AUX Master Volume follows the physical knob position whenever custom-pad mode is active.

[Back to contents](#contents)

<a id="midi-controller-pages"></a>
## 4. MIDI-Controller Pages

The six channel encoders can control external MIDI equipment or software independently of the L6's internal mixer.

Each of the nine mixer pages has its own set of six MIDI controls, giving you **54 assignable controls**. You can switch individual pages into controller operation while leaving others available for mixing.

### Switch an individual page

Hold a page button for approximately **1.5 seconds**, then release:

**HIGH, FREQ, MID, LOW, AUX1, AUX2, EFX, PAN or LEVEL.**

Repeat the gesture to return that page to mixer operation.

- **Steady page button:** mixer operation.
- **Blinking page button:** MIDI-controller operation.

Holding **AUX1 and AUX2 together** controls [Stereo AUX Mode](#stereo-aux-mode), rather than switching either controller page.

### Use the encoders

When a page is operating as a MIDI controller:

- Each encoder sends its assigned MIDI Control Change message.
- The encoder rings show the six controller values for that page.
- Turning an encoder does **not** change the corresponding internal mixer setting.

For example, HIGH can control six synthesizer parameters while LEVEL continues to control the L6's channel levels.

Switching a page back to mixer operation restores its normal mixer controls and display. Its MIDI-controller values remain available when you switch back, until the mixer is restarted.

### Adjust the turning response

To change how quickly controller values move, hold **custom Pad 1** and adjust:

- **Encoder 6 — Sensitivity:** 1× to 8×.
- **Encoder 5 — Ramp:** acceleration for fast turns, from Off to maximum.

One pair of settings controls all 54 knobs. Normal mixer controls and incoming MIDI feedback are unaffected.

See [Custom-Pad Mode — Controller Sensitivity and Ramp](#controller-sensitivity-and-ramp).

### Suspend and restore controller pages

In custom-pad mode, **Pad 3 — Mixer/Controller** switches all active controller pages back to mixer operation and remembers their selection. Press Pad 3 again to restore that selection.

This provides a quick way to return to mixing without individually switching every controller page.

See [Custom-Pad Mode — Pad 3: Mixer/Controller](#pad-3-mixer-controller).

### MIDI assignments

Each of the 54 controls has an independently assignable **MIDI channel and CC number**. Configure these using the MIDI commands described in [MIDI Commands — Controller Assignments](#controller-assignments).

A Mac editor and an MPC plugin are planned for a future release.

The default assignments use **MIDI channel 16**:

| Page | Encoders 1–6 |
| --- | --- |
| HIGH | CC20–25 |
| FREQ | CC26–31 |
| MID | CC32–37 |
| LOW | CC38–43 |
| AUX1 | CC44–49 |
| AUX2 | CC50–55 |
| EFX | CC56–61 |
| PAN | CC62–67 |
| LEVEL | CC68–73 |

Each channel/CC combination must be unique among the controller controls. Assignments must also avoid the L6's native mixer-control assignments on the same MIDI channel.

If a later mixer MIDI-map change creates a conflict, the **native mixer control takes priority**. The conflicting controller assignment stops sending and responding until it is reassigned.

### Receive MIDI feedback

Incoming MIDI CC messages matching a controller's assigned channel and CC update its value.

Feedback works even when that controller page is not currently active. When you return to the page, its rings display the updated values.

Incoming controller feedback is **not echoed back out**, avoiding a feedback loop.

Native mixer MIDI messages continue to control the internal mixer even when the corresponding page is operating as a controller.

### AUX page indicators

For AUX1 and AUX2, brightness and blinking convey separate information:

| Selected AUX button | Meaning |
| --- | --- |
| Bright, steady | Mono AUX; mixer operation |
| Bright, blinking | Mono AUX; controller operation |
| Dim, steady | Stereo AUX; mixer operation |
| Dim, blinking | Stereo AUX; controller operation |

### What is remembered for controller pages?

Controller MIDI assignments are stored in the mixer and survive power cycles without requiring an SD card. Sensitivity and Ramp also survive restarting and are not changed by scenes.

After restarting:

- All nine pages begin in **mixer operation**.
- All 54 controller values begin at **zero**.
- The remembered selection used by Pad 3 is cleared.

Your saved MIDI assignments remain available after restart. The zeroed controller values are separate from the L6's audio mixer settings.

Saved scenes can restore controller assignments and active/remembered page selections. Controller feedback values are not stored in scenes.

See [Scenes](#scenes).

[Back to contents](#contents)

<a id="scenes"></a>
## 5. Scenes

The three scene buttons — **A, B and C** — save and recall mixer setups. The modified firmware adds confirmation before physical recall, a scene-delete gesture and additional settings stored with each scene.

### Recall a scene

1. Briefly press a saved scene button. It blinks to show that recall is armed.
2. Press the **same button again within five seconds** to recall it.

Pressing a different saved scene button moves the armed selection to that scene. If you do not confirm within five seconds, arming expires without changing the mix.

An empty scene cannot be recalled. Hold its button to save a setup there.

**MIDI Program Change recall remains immediate:** it does not require a second message.

### Save or overwrite a scene

Hold **A, B or C** to save the current setup into that slot. Release after the button becomes steadily lit.

Holding saves without first recalling the scene, including when that scene is armed for recall. Saving into an occupied slot replaces its previous setup.

### Delete a scene

This gesture is available in **custom-pad mode**:

1. Hold **Sound Pad 1**.
2. Press and release the scene button you want to erase, keeping Pad 1 held until the scene button is released.
3. Release Pad 1.

Deleting a scene empties that slot **without changing the current mix**.

While Pad 1 is held, holding a scene button does not save or overwrite it. In native sound-pad mode, Pad 1 retains its sample function and cannot be used to delete scenes.

See [Custom-Pad Mode](#custom-pad-mode).

### Scene-button indicators

| Button appearance | Meaning |
| --- | --- |
| Off | Empty scene |
| Dim, steady | Saved scene |
| Bright, steady | Selected saved scene |
| Blinking | Recall armed; press again within five seconds |

Changing mixer settings no longer makes the selected scene button blink. Blinking is reserved for recall confirmation; it is not an indication of unsaved changes.

### What scenes save

Scenes retain their normal mixer contents, including channel levels, mutes, EQ, sends, send points, input modes and effects.

They additionally save:

| Added setting | Contents |
| --- | --- |
| Stereo AUX | Stereo AUX on/off |
| Mixer MIDI configuration | MIDI channel, Mixer Control via MIDI, Out/Thru and mixer CC assignments |
| Controller assignments | MIDI channel and CC number for all 54 controller controls |
| Controller-page selection | Active controller pages and the remembered selection used by Pad 3 |

See [Stereo AUX Mode](#stereo-aux-mode) and [MIDI-Controller Pages](#midi-controller-pages).

**Recalling a scene can change the mixer's MIDI channel and assignments.** Subsequent MIDI control messages must use the recalled settings.

### What scenes do not change

Saving, recalling or deleting a scene does not change:

- **AUX Mute** — its current state is preserved.
- Native/custom pad mode.
- Native sound-pad settings, MIDI note assignments, sample assignments or files.
- MIDI-controller feedback values.
- Controller sensitivity and ramp, which are global settings retained independently of scenes.

AUX Master Volume continues to follow the physical SOUND PAD knob whenever custom-pad mode is active.

### Scenes saved before this firmware

Existing scenes still recall their original mixer settings.

If a scene does not contain the added settings, those settings remain as currently configured. **Save the scene again** to include them.

### Scene behavior after restarting

Saved scenes remain available, but their controller-page selections are not automatically activated at startup.

All controller pages start in mixer operation, their remembered selection is cleared, and AUX Mute starts off. Recall a scene to restore its saved controller-page configuration.

[Back to contents](#contents)

<a id="midi-commands"></a>
## 6. MIDI Commands

The custom firmware adds MIDI commands for configuring controller assignments, switching modes and reading mixer state.

These commands use **USB MIDI**. The custom System Exclusive commands must be sent to **L6 for L6 Editor Port**. Their operation through the physical MIDI sockets has not been established.

A Mac editor and an MPC plugin are planned for a future release.

### MIDI ports

| Port | Purpose |
| --- | --- |
| L6 for L6 Editor Port | Custom SysEx commands, replies and notifications |
| L6 Mixer Control Port | Mixer-control CC messages and MIDI-controller CC messages |

Select both the input and output for the relevant port if your software needs to receive replies or feedback.

### Reading the examples

All message bytes below are **hexadecimal**. Words such as `token`, `page` and `cc` are placeholders: replace them with the appropriate byte before sending.

- `F0` starts a SysEx message; `F7` ends it.
- `token` identifies your request. Use `00`–`7E`; replies repeat the token.
- `7F` is reserved as a token for unsolicited notifications.
- MIDI channels are encoded as **00–0F**, representing channels **1–16**.
- Encoder numbers are encoded as **00–05**, representing encoders **1–6**.
- CC numbers and controller values use **00–7F**, representing **0–127**.

<a id="open-an-editor-session"></a>
### Open an Editor session

Before using the custom commands, establish an Editor session on **L6 for L6 Editor Port**.

Send the identity request:

```text
F0 7E 00 06 01 F7
```

The original L6 with the ZOOM 1.20 firmware base identifies itself with:

```text
F0 7E 00 06 02 52 72 00 0B 00 31 2E 32 30 F7
```

Then request the configuration:

```text
F0 52 00 00 2B F7
```

The configuration reply begins with `F0 52 00 00 2A` and contains 139 bytes in total.

To maintain an ongoing session, send this keepalive approximately every half-second:

```text
F0 52 00 00 31 0B F7
```

Custom commands are ignored when the Editor session is closed.

### Controller page numbers

| Page | Hexadecimal number |
| --- | --- |
| HIGH | 00 |
| FREQ | 01 |
| MID | 02 |
| LOW | 03 |
| AUX1 | 04 |
| AUX2 | 05 |
| EFX | 06 |
| PAN | 07 |
| LEVEL | 08 |
| All pages, where supported | 7F |

<a id="controller-assignments"></a>
### Controller assignments

Assign one encoder's MIDI channel and CC:

```text
F0 52 00 00 6F 0B 02 token 02 page encoder channel cc F7
```

**Example:** assign HIGH encoder 1 to MIDI channel 16, CC74:

```text
F0 52 00 00 6F 0B 02 01 02 00 00 0F 4A F7
```

Here, `01` is the request token, `00` selects HIGH, the next `00` selects encoder 1, `0F` means channel 16, and `4A` means CC74.

Assignments are stored in the mixer. Allow approximately **15 seconds** before powering off after changing them. Each channel/CC pair must be unique among the controller controls and must not conflict with a native mixer assignment on the same channel.

See [MIDI-Controller Pages](#midi-controller-pages).

<a id="read-controller-assignments-and-values"></a>
### Read controller assignments and values

Read one page:

```text
F0 52 00 00 6F 0B 02 token 00 page F7
```

Read all nine pages:

```text
F0 52 00 00 6F 0B 02 token 00 7F F7
```

Read all 54 controller values without the assignment information:

```text
F0 52 00 00 6F 0B 02 token 03 7F F7
```

Replies use this prefix:

```text
F0 52 00 00 6E 0B 02 token status
```

The remaining data depends on the request:

| Request | Data after status, before F7 |
| --- | --- |
| One page | Page number, mode, six channels, six CC numbers, six values |
| All pages | 7F, nine modes, 54 channels, 54 CC numbers, 54 values |
| Values only | 7F, 54 values |

Controls are ordered by page, then encoder 1–6. For these commands, status `00` indicates success, `02` means the service is unavailable, and `03` indicates an invalid or conflicting request.

### Switch a controller page

```text
F0 52 00 00 6F 0B 02 token 01 page mode F7
```

Use `00` for mixer operation or `01` for MIDI-controller operation.

**Example:** switch HIGH to controller operation:

```text
F0 52 00 00 6F 0B 02 02 01 00 01 F7
```

This changes the page's operating mode without changing its MIDI assignments.

### Send controller feedback

Send an ordinary MIDI CC message on **L6 Mixer Control Port**, using the controller's assigned channel and CC number.

For the earlier example — channel 16, CC74 — send:

```text
BF 4A 64
```

This sets its controller value to decimal 100. Feedback updates the stored controller value even when its page is inactive. Incoming controller feedback is not echoed back out.

### Stereo AUX commands

```text
F0 52 00 00 6F 09 01 token operation F7
```

| Operation | Value |
| --- | --- |
| Set independent mono AUX sends | 00 |
| Set stereo AUX | 01 |
| Read current mode | 02 |

Reply:

```text
F0 52 00 00 6E 09 01 token status mode F7
```

Mode `00` means mono; `01` means stereo. Status `00` indicates success, `01` means the change was refused because the recorder was busy, and `02` means the service is unavailable.

Repeatedly setting the existing mode does not toggle it. See [Stereo AUX Mode](#stereo-aux-mode).

### Native/custom pad mode commands

```text
F0 52 00 00 6F 0D 01 token operation F7
```

| Operation | Value |
| --- | --- |
| Select custom-pad mode | 00 |
| Select native sound-pad mode | 01 |
| Read current state | 02 |

Reply:

```text
F0 52 00 00 6E 0D 01 token status native auxMute
activeLow activeHigh rememberedLow rememberedHigh F7
```

The reply is one continuous message; the line break above is only for readability.

- `native`: `00` custom, `01` native.
- `auxMute`: `00` off, `01` on.
- The remaining fields describe active and remembered controller pages.

Status `00` indicates success. A mode change can be refused with status `01` while recording or busy.

**Selecting native mode clears AUX Mute and removes AUX master attenuation.** See [AUX Master Volume](#aux-master-volume) before switching during use.

### Remembered controller-page selection

Read the selection:

```text
F0 52 00 00 6F 0F 01 token 00 F7
```

Replace the selection:

```text
F0 52 00 00 6F 0F 01 token 01 maskLow maskHigh F7
```

Reply:

```text
F0 52 00 00 6E 0F 01 token status
activeLow activeHigh rememberedLow rememberedHigh F7
```

The reply is one continuous message. Each page corresponds to one bit:

| Page | Bit value, decimal |
| --- | --- |
| HIGH | 1 |
| FREQ | 2 |
| MID | 4 |
| LOW | 8 |
| AUX1 | 16 |
| AUX2 | 32 |
| EFX | 64 |
| PAN | 128 |
| LEVEL | 256 |

Add the desired bit values. Encode the result as `maskLow` (the lower seven bits) and `maskHigh` (the remaining upper bits). Equivalently, the mask is `maskLow + 128 × maskHigh`.

If controller pages are currently active, setting the selection also changes the active pages. If all pages are suspended in mixer operation, it changes only the remembered selection. This command does not save the selection across a restart.

<a id="read-mixer-state"></a>
### Read mixer state

```text
F0 52 00 00 6F 0A 01 token 00 F7
```

Successful reply:

```text
F0 52 00 00 6E 0A 01 token 00 42 [66 values] F7
```

`42` is hexadecimal for 66. The values contain six channels for each group, in this order:

**HIGH, FREQ, MID, LOW, AUX1, AUX2, EFX, PAN, LEVEL and MUTE.**

The final six values are **MONO×2 CH3, MONO×2 CH4, USB CH5, USB CH6, effect type and compressor**.

Continuous controls use values 0–127, switches use 0/127, and effect type uses Hall 0, Room 26, Spring 51, Delay 77 and Echo 102. These numbers are decimal.

This is a read-only snapshot; it does not change the mixer. It covers the 66 native CC-mapped controls, not every physical control. Effect parameters and AUX send points are supplied by the configuration reply.

### Read the shared knob position

```text
F0 52 00 00 6F 0C 01 token 00 F7
```

Reply:

```text
F0 52 00 00 6E 0C 01 token status stereoMode knobValue F7
```

`knobValue` is the physical SOUND PAD knob reading, from `00` to `7F`. It is not a decibel value.

The `stereoMode` field reports mono/stereo AUX routing, not whether the knob is currently controlling AUX volume. Check native/custom pad mode separately.

<a id="sensitivity-and-ramp-commands"></a>
### Controller sensitivity and ramp commands

Read the current settings:

```text
F0 52 00 00 6F 10 01 token 00 F7
```

Set both settings:

```text
F0 52 00 00 6F 10 01 token 01 sensitivity ramp F7
```

Reply:

```text
F0 52 00 00 6E 10 01 token status sensitivity ramp F7
```

The sensitivity byte runs from `00` to `70`:

| Byte | Sensitivity |
| --- | --- |
| 00 | 1× |
| 08 | 1.5× |
| 10 | 2× |
| 30 | 4× |
| 70 | 8× |

Sensitivity is **1 + (byte value ÷ 16)**. The ramp byte also runs from `00` to `70`: `00` is Off and `70` is maximum.

| Status | Meaning |
| --- | --- |
| 00 | Success |
| 02 | Service not available yet |
| 03 | Value out of range; neither setting changed |

Replies contain the current settings. A Set requests a persistent save only if a setting changes. Existing custom message and reply formats are unchanged.

### Scene recall by MIDI

Scene recall uses the L6's existing Program Change messages on its configured mixer MIDI channel:

| Scene | Program value |
| --- | --- |
| A | 00 |
| B | 01 |
| C | 02 |

Unlike physical recall, **one Program Change recalls the scene immediately**. A recalled scene can change the mixer's MIDI channel and assignments. Use the recalled configuration for subsequent messages. See [Scenes](#scenes).

### Automatic notifications

During an open Editor session, the firmware sends notifications for scene recall and AUX Mute changes:

```text
F0 52 00 00 6E 0E 01 7F 04 event value F7
```

| Event | Event byte | Value |
| --- | --- | --- |
| Scene recalled | 01 | 00 A, 01 B, 02 C |
| AUX Mute changed | 02 | 00 off, 01 on |

Physical stereo AUX changes use:

```text
F0 52 00 00 6E 09 01 7F 04 mode F7
```

These are notifications, not requests. Receiving one does not require sending it back.

### Saving and replies

A successful settings reply confirms that the firmware accepted the change and requested a save where applicable. It does **not** confirm that writing the setting to persistent memory has finished.

Allow approximately **15 seconds** after changing persistent settings before powering off.

[Back to contents](#contents)

<a id="sysex-examples"></a>
## 7. SysEx Examples

These examples show complete messages in the order you would send them. All bytes are **hexadecimal**.

Send SysEx messages to **L6 for L6 Editor Port** and receive replies from that same port. Use software capable of sending and receiving arbitrary SysEx messages.

**Wait for each reply before sending the next request.** If a request fails or receives no reply, resolve that before continuing.

See [MIDI Commands](#midi-commands) for reply formats and status codes.

### Start here — Open an Editor session

Perform these steps once when connecting, before using any example below.

**1. Request the device identity:**

```text
F0 7E 00 06 01 F7
```

The original L6 using the firmware's 1.20 base replies:

```text
F0 7E 00 06 02 52 72 00 0B 00 31 2E 32 30 F7
```

**2. Request the configuration:**

```text
F0 52 00 00 2B F7
```

Wait for the 139-byte reply beginning:

```text
F0 52 00 00 2A
```

**3. Keep the session open:**

Send this approximately every half-second while using the custom commands:

```text
F0 52 00 00 31 0B F7
```

The examples below assume this session remains open.

### Example 1 — Read all controller assignments

This does not change any settings.

**Send:**

```text
F0 52 00 00 6F 0B 02 01 00 7F F7
```

A successful reply contains 182 bytes and begins:

```text
F0 52 00 00 6E 0B 02 01 00 7F
```

It contains nine page modes, all 54 MIDI-channel assignments, all 54 CC assignments and all 54 controller values. Within each group, controls are ordered **HIGH through LEVEL**, with encoders **1–6** on each page.

See [Read Controller Assignments and Values](#read-controller-assignments-and-values).

### Example 2 — Assign HIGH encoder 1 and enable its controller page

This example assigns **HIGH encoder 1 to MIDI channel 16, CC74**, then switches HIGH into controller operation.

First check that channel 16/CC74 is not already assigned to another controller or native mixer control. It is outside the default controller CC20–73 range, but your assignments may have changed.

**1. Set the assignment:**

```text
F0 52 00 00 6F 0B 02 01 02 00 00 0F 4A F7
```

Wait for a successful page reply beginning:

```text
F0 52 00 00 6E 0B 02 01 00 00
```

**2. Enable HIGH's controller mode:**

```text
F0 52 00 00 6F 0B 02 02 01 00 01 F7
```

Wait for a successful page reply beginning:

```text
F0 52 00 00 6E 0B 02 02 00 00 01
```

The HIGH button blinks while selected in controller operation. Encoder 1 now sends channel 16/CC74 rather than changing channel 1's HIGH EQ.

**3. Optionally send a feedback value of 100:**

Send this ordinary CC message to **L6 Mixer Control Port**, not the Editor port:

```text
BF 4A 64
```

**4. Return HIGH to mixer operation:**

Send to **L6 for L6 Editor Port**:

```text
F0 52 00 00 6F 0B 02 03 01 00 00 F7
```

The MIDI assignment remains stored. Allow approximately **15 seconds** after changing it before powering off.

### Example 3 — Enable stereo AUX and verify it

**1. Set stereo AUX:**

```text
F0 52 00 00 6F 09 01 01 01 F7
```

Successful reply:

```text
F0 52 00 00 6E 09 01 01 00 01 F7
```

**2. Query the current mode:**

```text
F0 52 00 00 6F 09 01 02 02 F7
```

Reply confirming stereo:

```text
F0 52 00 00 6E 09 01 02 00 01 F7
```

**To return to independent mono AUX sends:**

```text
F0 52 00 00 6F 09 01 03 00 F7
```

Successful reply:

```text
F0 52 00 00 6E 09 01 03 00 00 F7
```

These are explicit mode selections, so repeating a Set message does not toggle the mode. See [Stereo AUX Mode](#stereo-aux-mode).

### Example 4 — Select custom or native sound-pad mode

**1. Select custom-pad mode:**

```text
F0 52 00 00 6F 0D 01 01 00 F7
```

A successful reply begins:

```text
F0 52 00 00 6E 0D 01 01 00 00
```

**2. Read the current pad state:**

```text
F0 52 00 00 6F 0D 01 02 02 F7
```

The reply reports pad mode, AUX Mute, and active/remembered controller pages.

**3. To select native sound-pad mode:**

```text
F0 52 00 00 6F 0D 01 03 01 F7
```

A successful reply begins:

```text
F0 52 00 00 6E 0D 01 03 00 01
```

**Selecting native mode clears AUX Mute and removes AUX master attenuation. The AUX outputs may become louder.** See [AUX Master Volume](#aux-master-volume).

### Example 5 — Remember HIGH and LEVEL as controller pages

This sets the selection used by **Pad 3 — Mixer/Controller** to HIGH and LEVEL. Their combined page mask is decimal **257**, encoded as low byte `01` and high byte `02`.

**1. Set the selection:**

```text
F0 52 00 00 6F 0F 01 01 01 01 02 F7
```

If all pages are currently in mixer operation, they remain there; the selection is ready for Pad 3 to restore. If any controller pages are active, the active selection changes to HIGH and LEVEL immediately.

**2. Read the selection:**

```text
F0 52 00 00 6F 0F 01 02 00 F7
```

With the pages suspended, the successful reply is:

```text
F0 52 00 00 6E 0F 01 02 00 00 00 01 02 F7
```

With HIGH and LEVEL active, it is:

```text
F0 52 00 00 6E 0F 01 02 00 01 02 01 02 F7
```

This command does not make the selection survive a restart. Save it in a scene if you want to recall it later. See [Scenes](#scenes).

### Example 6 — Read the current mixer state

This reads the mixer without changing levels, assignments or operating modes.

**Send:**

```text
F0 52 00 00 6F 0A 01 01 00 F7
```

A successful reply contains 77 bytes and begins:

```text
F0 52 00 00 6E 0A 01 01 00 42
```

The next 66 bytes contain the mixer values; the final byte is `F7`. Their order is described in [Read Mixer State](#read-mixer-state).

### Example 7 — Set sensitivity to 2× with ramp off

First open and maintain an Editor session. Send these messages to **L6 for L6 Editor Port**, waiting for each reply.

**1. Set sensitivity to 2× and ramp to Off:**

```text
F0 52 00 00 6F 10 01 01 01 10 00 F7
```

Successful reply:

```text
F0 52 00 00 6E 10 01 01 00 10 00 F7
```

**2. Query the settings:**

```text
F0 52 00 00 6F 10 01 02 00 F7
```

Reply confirming 2× / Off:

```text
F0 52 00 00 6E 10 01 02 00 10 00 F7
```

**3. To restore 1× sensitivity and ramp Off:**

```text
F0 52 00 00 6F 10 01 03 01 00 00 F7
```

Successful reply:

```text
F0 52 00 00 6E 10 01 03 00 00 00 F7
```

### If an example does not work

Check that the matching custom firmware is installed on the original L6, the correct Editor input/output ports are selected, and the session is open and being kept alive. Send hexadecimal bytes, not the printed characters, and check that the reply reports success before continuing.

See [Troubleshooting and Known Limitations](#troubleshooting-and-known-limitations).

[Back to contents](#contents)

<a id="quick-reference"></a>
## 8. Quick Reference

### Button gestures

| Action | Gesture |
| --- | --- |
| Toggle stereo AUX | Hold AUX1 + AUX2 for approximately 1.5 seconds |
| Toggle one MIDI-controller page | Hold its page button for approximately 1.5 seconds |
| Switch custom/native sound-pad mode | Hold all four SOUND PAD buttons for 2 seconds, then release all four |
| Arm scene recall | Briefly press a saved A, B or C scene |
| Confirm scene recall | Press the same scene again within 5 seconds |
| Save or overwrite a scene | Hold its button until it becomes steadily lit |
| Delete a scene | In custom-pad mode, hold Pad 1, then press and release the scene button |

See [Stereo AUX Mode](#stereo-aux-mode), [MIDI-Controller Pages](#midi-controller-pages) and [Scenes](#scenes).

### Custom-pad shortcuts

Pads are numbered **from top to bottom**.

| Control | Function |
| --- | --- |
| Hold Pad 1 | Settings layer |
| Hold Pad 2 | AUX pre/post editing |
| Press Pad 3 | Suspend or restore controller pages |
| Press Pad 4 | Toggle AUX Mute |
| SOUND PAD knob | AUX master volume |

#### While holding Pad 1

| Control | Function |
| --- | --- |
| Encoders 1–2 | Selected effect's two parameters |
| Encoders 3–4 | Inactive |
| Encoder 5 | Controller ramp: Off to maximum |
| Encoder 6 | Controller sensitivity: 1× to 8× |
| Pad 2 | Toggle Mixer Control via MIDI |
| Pad 3 | Toggle MIDI Out/Thru |
| Pad 4, first press | Arm Reset |
| Pad 4, second press | Apply Reset |

Release Pad 1 to leave Settings or cancel an armed Reset. Reset returns Sensitivity to 1× and Ramp to Off.

#### While holding Pad 2

| Control | Function |
| --- | --- |
| AUX1 / AUX2 | Select the send to edit |
| Turn a channel encoder left | Select Pre |
| Turn a channel encoder right | Select Post |
| Release Pad 2 | Return to the previous page |

See [Custom-Pad Mode](#custom-pad-mode).

### Effect parameters at a glance

While holding Pad 1:

| Effect | Encoder 1 | Encoder 2 |
| --- | --- | --- |
| Hall | Decay | Tone |
| Room | Decay | Tone |
| Spring | Dwell | Tone |
| Delay | Time | Feedback |
| Echo | Time | Repeat |

### LED meanings

| Indicator | Meaning |
| --- | --- |
| Page button steady | Mixer operation |
| Page button blinking | MIDI-controller operation |
| Selected AUX button bright | Independent mono AUX sends |
| Selected AUX button dim | Stereo AUX |
| Pad 3 dim | All controller pages suspended or inactive |
| Pad 3 blinking | One or more controller pages active |
| Pad 4 blinking | AUX Mute active |
| Channel MUTE blinking during AUX Mute | Channel is normally unmuted |
| Channel MUTE steady during AUX Mute | Channel is already muted |
| Scene button off | Empty scene |
| Scene button dim, steady | Saved scene |
| Scene button bright, steady | Selected saved scene |
| Scene button blinking | Recall armed |

For AUX pages, **brightness identifies routing mode; blinking identifies controller operation**. The held Settings and AUX Send Point layers temporarily use their own indicators. See [Custom-Pad Mode](#custom-pad-mode).

<a id="what-survives-restarting"></a>
### What survives restarting?

| Item | After restart |
| --- | --- |
| Native/custom pad mode | Remembered |
| Stereo AUX mode | Remembered |
| AUX pre/post settings | Remembered |
| Controller MIDI channel/CC assignments | Remembered |
| Controller sensitivity and ramp | Remembered; independent of scenes |
| Saved scenes and their additional settings | Retained |
| Active controller pages | All return to mixer operation |
| Remembered controller-page selection | Cleared |
| Controller feedback values | Zero |
| AUX Mute | Off |
| AUX master volume in custom mode | Follows the physical SOUND PAD knob |

Allow approximately **15 seconds** after changing persistent settings before powering off.

### Important reminders

- **AUX Mute silences AUX1 and AUX2**, leaving MAIN and headphones available.
- In stereo AUX mode, **AUX1 is left and AUX2 is right**. AUX1's channel send levels and pre/post settings govern the stereo mix.
- **Returning to native-pad mode clears AUX Mute and removes AUX master attenuation. AUX output volume may increase.**
- MIDI scene recall is immediate; it does not use the physical two-press confirmation.
- Custom SysEx uses **L6 for L6 Editor Port**. Controller CC traffic uses **L6 Mixer Control Port**.

See [MIDI Commands](#midi-commands) and [SysEx Examples](#sysex-examples).

[Back to contents](#contents)

<a id="troubleshooting-and-known-limitations"></a>
## 9. Troubleshooting and Known Limitations

### A custom MIDI command receives no reply

Check that:

- The supported custom firmware is installed.
- Your software sends and receives through **L6 for L6 Editor Port**.
- You completed the identity and configuration exchange.
- Keepalive messages are maintaining the Editor session.
- Your software sends SysEx bytes rather than the printed hexadecimal characters.

A closed Editor session ignores custom requests. If the connection was interrupted, open a new session before retrying.

See [Open an Editor Session](#open-an-editor-session) and [SysEx Examples](#sysex-examples).

### An encoder changes the mix instead of sending controller messages

The selected page is probably in mixer operation. Hold its page button for approximately **1.5 seconds**, then release. The selected page button blinks in controller operation.

Controller modes reset to mixer operation after restarting. MIDI assignments remain stored. See [MIDI-Controller Pages](#midi-controller-pages).

### A controller assignment is rejected or stops working

Each controller must have a unique **MIDI channel/CC combination**. It must not conflict with a native mixer assignment on the same channel.

If a later mixer-map change creates a conflict, the native mixer control takes priority. Reassign the affected controller. Also check that your receiving instrument or software is listening on the assigned channel.

### Incoming feedback does not update an encoder ring

Send feedback to **L6 Mixer Control Port**, using the controller's assigned MIDI channel and CC.

The value is updated even if its page is inactive, but its ring is visible when you select that page in controller operation. The firmware does not echo incoming controller feedback back out.

### Controller values return to zero after restarting

This is expected. Controller values and active-page selections are temporary.

Your saved MIDI assignments remain available after restart. The zeroed controller values are separate from the L6's audio mixer settings.

External equipment or software can send feedback to restore the displayed controller values.

### Controller knobs move too quickly or slowly

Check the global Sensitivity and Ramp settings under custom Pad 1. Start with **Sensitivity 1× and Ramp Off**, then increase Sensitivity for more travel and Ramp if you want faster turns to move farther.

These settings affect all controller pages and are not changed by scene recall. See [Controller Sensitivity and Ramp](#controller-sensitivity-and-ramp).

### Stereo AUX does not respond to AUX2 send adjustments

In stereo AUX mode, **AUX1's channel send levels and pre/post settings** govern the stereo mix. AUX2's independent settings are retained for returning to mono operation. Channel PAN/balance determines left/right placement.

See [Stereo AUX Mode](#stereo-aux-mode).

### An AUX button blinks or appears dim

These indicate separate settings:

- **Blinking:** that page is operating as a MIDI controller.
- **Dim selected AUX button:** stereo AUX routing.
- **Bright selected AUX button:** independent mono AUX routing.

A dim, blinking AUX button therefore means **stereo routing with controller operation**.

### AUX outputs are silent, but MAIN and headphones work

Check AUX Mute (Pad 4 blinks in custom-pad mode), the SOUND PAD knob position, channel AUX send levels and pre/post settings, channel mute states and connected equipment.

See [AUX Mute](#aux-mute) and [AUX Master Volume](#aux-master-volume).

### AUX volume increases when switching to native pads

Native sound-pad mode removes the custom AUX master attenuation and clears AUX Mute.

If you had reduced AUX Master Volume, switching modes can make the AUX outputs louder. Check downstream levels before switching.

Returning to custom mode applies the SOUND PAD knob's **current physical position**, not its previous custom-mode level.

### One press does not recall a scene

Physical scene recall requires two short presses of the same saved scene button within **five seconds**. The first press arms recall; the second confirms it. An empty scene cannot be recalled.

MIDI Program Change recall remains immediate. See [Scenes](#scenes).

### An older scene does not restore the added settings

Scenes saved before the custom scene extensions still recall their original mixer data. Their additional custom settings remain unchanged until you save the scene again with this firmware.

### MIDI control changes after recalling a scene

Scenes can restore the mixer MIDI channel, MIDI-control enable, Out/Thru and CC assignments. Your next MIDI messages must follow the recalled configuration. Controller-page channel/CC assignments can change too.

### A setting does not survive powering off

Only persistent settings are saved. Active controller modes, remembered page selections, controller values and AUX Mute reset at startup.

After changing persistent settings, leave the mixer powered for approximately **15 seconds** before switching it off. A successful MIDI reply confirms acceptance of the request; it does not confirm that the persistent write has finished.

See [What Survives Restarting?](#what-survives-restarting).

### A mode change or Reset is refused

Some operations are blocked while recording or while the recorder is busy. Stop recording and allow pending recorder activity to finish before retrying.

### Firmware installation fails

Rapid red blinking of the power indicator indicates an update failure. Check the supported model, source firmware and card preparation, then follow [Installation and Compatibility](#installation-and-compatibility).

If the mixer will not start normally, follow the project's [recovery instructions](https://github.com/Bubasis/zoom-livetrak-l6/tree/main/firmware#if-the-mixer-wont-start-after-an-update).

### Known limitations

- Custom SysEx is intended for the **USB Editor port**. Its operation through physical MIDI sockets has not been established.
- Controller values are not stored in scenes or retained across restart.
- The shared SOUND PAD knob cannot simultaneously provide native sound-pad volume and custom AUX master volume.
- Returning to official firmware may clear custom settings.
- Hardware testing has covered selected functions, not every combination of recording, routing, MIDI traffic and power interruption.

For release-specific verification details and outstanding issues, see the project's [releases](https://github.com/Bubasis/zoom-livetrak-l6/releases) and [issue tracker](https://github.com/Bubasis/zoom-livetrak-l6/issues).

[Back to contents](#contents)

<a id="about-and-credits"></a>
## 10. About and Credits

### About this project

This project adds performance controls and MIDI-controller capabilities to the original ZOOM LiveTrak L6.

The additions include stereo AUX routing, custom sound-pad controls, AUX master volume and mute, MIDI-controller pages, expanded scenes and additional USB MIDI commands.

This manual supplements the official L6 documentation. It covers the custom features rather than normal mixer operation.

### Project links

- [GitHub project](https://github.com/Bubasis/zoom-livetrak-l6)
- [Browser firmware patcher](https://bubasis.github.io/zoom-livetrak-l6/)
- [Report an issue](https://github.com/Bubasis/zoom-livetrak-l6/issues)
- [Official ZOOM L6 manual](https://zoomcorp.com/manuals/l6-en/)

When reporting an issue, include your custom firmware release, the steps that caused it, and any connected MIDI equipment or software.

### Credits

**Custom firmware project and documentation:** Josh Francis.

This work builds on contributions from:

- **[Thade O'Connor](https://github.com/thade/zoom-l6-firmware):** firmware patching toolchain, stereo AUX send, linked AUX limiters and browser patcher.
- **[philmillman/zoom-l6-companion](https://github.com/philmillman/zoom-l6-companion)** and **Magicking/L6-MassStorage:** File Transfer Mode message-sequence work, as credited by the upstream project.

The repository preserves the applicable copyright notices and license information.

### Independent, unofficial firmware

This project is **not affiliated with, endorsed by or supported by ZOOM Corporation**.

ZOOM, LiveTrak and L6 are trademarks of ZOOM Corporation.

### Licensing

The project's own source code and documentation are released under the **MIT License**. See the [repository license](https://github.com/Bubasis/zoom-livetrak-l6/blob/main/LICENSE) for its terms and warranty disclaimer.

That license does **not** cover ZOOM's original firmware. The browser patcher requires you to supply the supported official firmware file and generates the custom image locally.

### Companion software

A Mac editor and an MPC plugin are planned for a future release. Their availability and instructions will be published through the GitHub project.

[Back to contents](#contents)
