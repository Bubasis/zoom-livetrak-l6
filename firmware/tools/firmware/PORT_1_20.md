# LiveTrak L6 2.0.0 port audit

The build targets Zoom 1.20 only. The historical addresses in
[the relocation map](stock_map_1_20.json) are for audit. Code addresses are
runtime addresses, including the Thumb bit on function pointers. File offsets
and structure offsets are labelled separately.

## Method

Verified both input hashes. Both images have 0x395200 bytes, load MAIN at
0x80001000 from offset 0x200 and have identical headers through 0x1fb and
identical PANEL bytes. The final eight bytes also mirror the new MAIN length
and version. The port preserves the stock 1.20 footer.

Matched unique Thumb neighborhoods with MOVW/MOVT immediates and long
branch displacements masked, then checked disassembly, register use, branch
targets and exact displaced bytes with Capstone. A signature ending at an
entry identifies its predecessor. It alone cannot prove body equivalence.
Paired MOVW/MOVT users identify RAM bases independently. For example the tick
word moved by -0x112ff0, CONFIG by -0x113000 and the panel base by -0x112ba0.
The mute adapter now replays MOVW r6,0x3840. The limiter mode load forms
0x8032e0d5. The 25 MAIN and two DSP spans have byte guards.

## Changed stock behavior

* Input detection changed before the audio reapply function. At 0x8003bff2
  the old code kept the last result in r4 and used it for both indices 4
  and 5 at 0x8003c014–0x8003c030. At 0x8003d54a and 0x8003d566 the new code
  maps each index separately and calls 0x800062e8 to read CONFIG+0x2314
  indexed by lane. Leave those calls intact. The separate stereo flag getter
  at 0x80006060 still uses a 21-byte stride and offset 0x12. Balance still
  maps channel to 2+2*channel and branches to 0x8000ceb0. The custom AUX
  filter follows stock pan factors as before.
* The Editor 0x31 subcommand bound rose from 0x14 to 0x1c. Cases 0x1b
  and 0x1c post events 0x37 and 0x38. Main routes them to 0x8000a378 with
  modes 1 and 2, consistent with the new SD test. The custom 0x6f parser
  passes these through via the same eight-register push and 0x800305cc.
  The parser comparison includes both new commands. Stock pad queries now
  start at 0x3a/0x3e/0x42/0x46. Ordinary MIDI also posts renumbered events
  (e.g. 0x9e to 0xa0), and Main accepts up to 0xa6 instead of 0xa4.
  Native messages stay in the native parser/dispatcher pair.
* Native pad dispatch at 0x80041e00 now delegates checks to 0x8004ce80.
  That code and the play/record requests consult state at 0x800e2f0c via
  0x80008508. Record and play prologues changed, including r7 saves and
  a call in the play span. The offline specs describe the new instructions.
  The release installs no recorder or playback hooks. Historical fixture
  ELFs and their adapter sources are absent here, so their execution and
  any replay across the new call remain unqualified.
* No layout change found in the save, sanitizer or native scene paths.
  SAVE copies 0x306-byte mixes and CONFIG+0x308 for 0x488 bytes to persistent
  offset 0xf20. The 0x3ff-byte clear still starts at persistent +0xfa9,
  corresponding to CONFIG+0x391. Keep the existing record boundaries and
  two switch pairs. Physical flash persistence remains untested.
* DSP address arithmetic changed (e.g. near 0x202218c2 and the output
  buffers near 0x20229d78). Use the complete new DSP copy. Only the two
  12-byte limiter spans differ after expansion. Both moved by eight bytes
  and retain VLDR, BL and VCMP with the same encodings.

## Placement and limits

The eight stock records start at 0x800a7fc0. The fifth starts at 0x800a8000.
The extended table ends at 0x800a8060, before the first source at 0x800a8080.
The DSP source is [0x800aac08, 0x800b82ec). It is consumed first through
0x800b395e. The code stream at [0x800b3960, 0x800b6e42) expands into
[0x800aae88, 0x800aea5c), then globals at [0x800b2200, 0x800b2488) are
zeroed. Both outputs lie entirely within consumed input. The first four
records and final three zero records remain byte-identical to stock 1.20.
The last zero record ignores its source. Host expansion reproduced the ELF
and 24 changed DSP bytes. No matching MOVW/MOVT references or aligned data
pointers into these outputs were found in the scanned stock code and
initialized scatter data. Two apparent MAIN words at 0x80069fe8 and
0x80069ff4 decode as stores. Static scans cannot exclude indirect access.

The separate offline FF interval starts at 0x800b8300 and ends at 0x800e2400.
Offline BSS proposals follow the new BSS end 0x8084d4f8. Neither placement
is used by the release. The USB probe's original zero gap shrank to six
bytes, so its eight-byte diagnostic uses the checked gap after a return at
0x8000e420. No hardware, cards, audio timing or recovery were tested.
