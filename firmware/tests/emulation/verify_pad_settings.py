#!/usr/bin/env python3
"""Current settings-layer contract, native parameter writes and reset preservation."""
from pad_settings_fixture import *
DEFAULT_CC=bytes([*range(20,32),*range(33,38),*range(39,64),*range(85,91),*range(107,113)])

results=[]
def passed(name):results.append(name)
p=Probe();p.run(N['pc_refresh']);assert p.led(44)==(0,0) and p.led(45)==(0,0) and p.led(46)==(2,0)
p.key(1,1);assert p.led(45)==(16,0) and p.flag('pc_edit')==1;p.key(1,0);assert p.led(45)==(0,0)
# Global toggle redraws current-page mode LED immediately, no page exit needed.
p.main([3,0x4c364354,0,0,0]);assert p.led(12)==(16,1)
p.tap(2);assert p.led(12)==(16,0) and p.led(46)==(2,0)
p.tap(2);assert p.led(12)==(16,1) and p.led(46)==(16,1)
p.tap(2);p.main([3,0x4c364354,0,0,0]);assert p.flag('pc_saved')==1
passed('idle pad LEDs and immediate selected-page feedback across global controller toggle')
# AUX routing cue takes precedence while normal selected view; editor remains exclusive.
for pg,expected in [(4,(2,0)),(5,(2,0))]:
 p.uc.mem_write(CFG+0x2310,bytes([pg]));p.run(0x80007668,[pg,1]);assert p.led(pg+12)==expected
p.key(1,1);assert p.led(16)==(16,0) and p.led(17)==(0,0)
p.main([0,0,17,0,0]);assert p.led(16)==(0,0) and p.led(17)==(16,0)
p.key(1,0);assert p.led(17)==(2,0)
p.run(N['sa_set'],[0]);assert p.led(17)==(16,0)
passed('persistent stereo AUX1 blink/AUX2 dim indication, exclusive AUX point editor restored')
# Both mono and stereo output gains use physical pot in custom mode; native mode bypasses it.
p=Probe();pad=p.f(B+0x60b4);master=p.f(B+0x6214)
for stereo in [0,1]:
 p.run(N['sa_set'],[stereo]);p.run(0x80002b98,[64,1]);gain=p.factor() if hasattr(p,'factor') else p.values(0x8008d918+4*63,1)[0]/p.values(0x8008d918,1)[0]
 assert p.values(B+0x6218,2)==(-h.f32(gain),-h.f32(gain)) and p.f(B+0x60b4)==pad and p.f(B+0x6214)==master
p.query(1);p.run(0x80002b98,[64,1]);assert p.f(B+0x60b4)==p.values(0x8008d918+4*63,1)[0] and p.values(B+0x6218,2)==(-1,-1)
passed('knob ownership is pad-mode-only; custom mono/stereo AUX master and native pad volume')
# All ten effect fields use native limits/storage; rings 3 and 4 dark and no MIDI controller messages.
p=Probe();p.run(0x800324e8,[CFG]);p.uc.mem_write(N['cp_mode'],b'\x01'+bytes(8));before=p.raw(N['cp_value'],54)
p.key(0,1);assert p.flag('pc_edit')==2
for fx in range(5):
 p.uc.mem_write(CFG+0xe0,bytes([fx]));p.tick(25)
 for ch in range(2,4):assert p.raw(LED+2*(48+9*ch),18)==bytes(18)
 for param in range(2):
  lo=p.run(0x80005eb0,[fx,param,1]);hi=p.run(0x80005eb0,[fx,param,2]);assert hi>lo
  p.run(0x8003f570,[fx,param,lo]);p.main([0,1,35+param,1,0]);assert p.run(0x80006128,[fx,param,0])==lo+1
  p.main([0,1,35+param,255,0]);assert p.run(0x80006128,[fx,param,0])==lo
  p.main([0,1,35+param,255,0]);assert p.run(0x80006128,[fx,param,0])==lo
  p.run(0x8003f570,[fx,param,hi]);p.main([0,1,35+param,1,0]);assert p.run(0x80006128,[fx,param,0])==hi
 for ch in range(2,6):p.main([0,1,35+ch,5,0])
assert p.raw(N['cp_value'],54)==before and not p.sent and not p.saves
# Native MIDI flags plus correct LED polarity; no AUX editor or controller toggle underneath.
p.uc.mem_write(CFG+0x31e,b'\x00');p.uc.mem_write(CFG+0x31f,b'\x00');p.run(N['pc_refresh']);assert p.led(45)==(16,1) and p.led(46)==(16,0)
p.tap(1);assert p.raw(CFG+0x31e,1)==b'\x01' and p.led(45)==(16,0) and p.flag('pc_edit')==2
p.tap(2);assert p.raw(CFG+0x31f,1)==b'\x01' and p.led(46)==(16,1) and p.raw(N['cp_mode'],9)==b'\x01'+bytes(8)
p.key(0,0);assert p.flag('pc_edit')==0 and len(p.saves)==3
passed('settings hold exposes2 native effect parameters across5 effects, tracks effect changes and isolates MIDI toggles')
# Compare Settings rings with the real native ring writer at the expected level.
p=Probe();p.key(0,1)
def setting(ch,delta,want):
 p.main([0,5,35+ch,delta&255,0])
 assert p.raw(CFG+0x66d+(5 if ch==5 else 6),1)==bytes([want+(16 if ch==5 else 0)])
 addr=LED+2*(48+9*ch);actual=p.raw(addr,18)
 p.run(N['cp_ring_original'],[ch,0,p.raw(0x800a2a38+want*127//112,1)[0]])
 assert actual==p.raw(addr,18)
for ch in (4,5):
 setting(ch,56,56);setting(ch,127,112);setting(ch,-128,0);setting(ch,127,112)
assert not p.saves
p.key(0,0);assert len(p.saves)==1
p.key(0,1)
for ch in (4,5):setting(ch,1,112)
p.key(0,0);assert len(p.saves)==1
passed('knob settings use native levels, clamp and save once on changed release')
# First Reset press only arms; releasing modifier cancels, including later nested release.
p=Probe();p.uc.mem_write(CFG+2,b'\x13');p.key(0,1);p.tap(3)
assert p.flag('pc_reset_armed')==1 and p.led(47)==(16,1) and p.raw(CFG+2,1)==b'\x13' and p.flag('pc_house')==0
p.key(0,0);assert not p.flag('pc_reset_armed') and p.raw(CFG+2,1)==b'\x13'
p.key(0,1);p.key(2,1);p.key(0,0);modes=p.modes();p.key(2,0);assert p.modes()==modes
passed('reset confirmation arms without resetting, modifier release cancels and consumes nested releases')
# Actual native mixer initializer + getters; captured defaults applied explicitly.
p=Probe();p.uc.mem_write(CFG,bytes([31])*0x306)
# Keep native Sound Pad/global note assignment regions and all scene slots as distinct sentinels.
pad_area=bytes((i*29+7)%256 for i in range(0xc34));p.uc.mem_write(CFG+0x798,pad_area)
notes=b'\x11\x22\x33\x44';p.uc.mem_write(CFG+0x329,notes)
scene_area=bytes((i*13+9)%256 for i in range(0x912));p.uc.mem_write(0x803309a0,scene_area);p.put(CFG+0x308,7)
p.uc.mem_write(N['cp_cc'],bytes([80+i%40 for i in range(54)]));p.uc.mem_write(N['cp_value'],bytes([99])*54);p.uc.mem_write(N['cp_mode'],bytes([1])*9)
p.put(N['pc_house'],1);p.run(0x80002b98,[90,1]);pad_gain=p.f(B+0x60b4);master_gain=p.f(B+0x6214)
p.key(0,1);setting(4,32,32);setting(5,45,45);p.tap(3);p.tap(3)
assert p.raw(CFG+0x672,2)==bytes([16,0])
assert p.flag('pc_reset_armed')==0 and p.flag('pc_house')==p.flag('pc_saved')==p.flag('pc_native')==0 and p.flag('pc_edit')==2
assert p.modes()==bytes(9) and p.raw(N['cp_cc'],54)==DEFAULT_CC and p.raw(N['cp_channel'],54)==bytes([15])*54 and p.raw(N['cp_value'],54)==bytes(54)
assert p.run(N['sa_mode'])==0
for ch,lane in enumerate([0,1,2,4,6,8]):
 for at,args,v in [(0x80006038,[lane,0],64),(0x80006038,[lane,1],64),(0x80006038,[lane,2],64),(0x80006020,[lane,1],64),(0x800060b8,[lane],64),(0x80005fd0,[lane],0),(0x80005fe0,[lane],0),(0x80005fa0,[lane,0],0),(0x80005fa0,[lane,1],0),(0x80005ff0,[lane,0],0),(0x80005f88,[lane,0],1),(0x80005f88,[lane,1],1)]:assert p.run(at,args)==v,(hex(at),args)
for fx,vals in enumerate([[40,50],[50,50],[90,30],[504,35],[504,50]]):
 for param,v in enumerate(vals):assert p.run(0x80006128,[fx,param,0])==v
assert p.raw(CFG+0x798,0xc34)==pad_area and p.raw(CFG+0x329,4)==notes and p.raw(0x803309a0,0x912)==scene_area and p.word(CFG+0x308)==7
assert p.f(B+0x60b4)==pad_gain and p.f(B+0x6214)==master_gain
assert p.raw(CFG+0x31d,3)==bytes(3) and p.raw(CFG+0x328,1)==b'\x00' and p.raw(CFG+0x30c,1)==b'\x01' and p.word(CFG+0x320)==0
base=json.loads((ROOT/'tests/fixtures/editor-reset-2026-11-06.json').read_text());cfg=bytes.fromhex(base['configuration']);assert p.raw(CFG+0x32d,66)==cfg[26:92]
p.key(0,0);assert p.flag('pc_edit')==0
passed('confirmed reset matches captured mixer/FX/MIDI defaults and custom defaults; preserves native pads, notes, files, scenes and physical gains')
# Recorder guard: no settings mutation when recording.
p=Probe();p.uc.mem_write(CFG+2,b'\x17');p.uc.mem_write(0x80465ebc,b'\x01');p.key(0,1);p.tap(3);p.tap(3);assert p.raw(CFG+2,1)==b'\x17' and not p.flag('pc_reset_armed')
# Native/custom chord continues working from settings layer, does not toggle MIDI or Reset.
p=Probe();p.run(0x800324e8,[CFG]);midi=p.raw(CFG+0x31d,3);p.chord();assert p.flag('pc_native')==1 and p.raw(CFG+0x31d,3)==midi;p.chord();assert p.flag('pc_native')==0
p.tick(1100);p.tap(2);assert p.led(46)==(2,0)
passed('recording guard and all-four mode switch leave settings-layer subactions suppressed')
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),hardware_accessed=False,limits=['Original getter/setter/initializer and LED code run; RTOS, ADC, audio reapply and FX DSP calls intercepted','Physical confirmation, audio and reboot persistence pending'])
(ROOT/'build/controller-pages/pad-settings-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
