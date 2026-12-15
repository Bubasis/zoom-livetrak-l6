#!/usr/bin/env python3
"""Offline protocol and Main-path regressions; no device I/O."""
from verify_scenes import *
EVENT=lambda e,v:bytes([240,82,0,0,110,14,1,127,4,e,v,247])
results=[]
def check(s):results.append(s)
p=SceneProbe();p.hold_scene(0);p.sent.clear();p.tap_scene(0)
assert EVENT(1,0) not in p.sent
p.tap_scene(0);assert p.sent.count(EVENT(1,0))==1
p.sent.clear();p.tap_scene(2);assert not p.sent
p.hold_scene(0);assert not p.sent
check('scene event only after successful recall, not arm/save/empty slot')
# Native MIDI dispatcher uses the same recall hook; no dependence on old MIDI channel.
p.profile(1);p.hold_scene(1);p.uc.mem_write(CFG+0x328,b'\x00');p.uc.mem_write(CFG+0x31e,b'\x00');p.sent.clear()
p.uc.mem_write(MSG+0x200,struct.pack('<I',2)+bytes([192,1]));p.run(0x8002f490,[MSG+0x200]);p.drain()
assert p.sent.count(EVENT(1,1))==1 and p.raw(CFG+0x328,1)==b'\x02'
check('MIDI Program Change sends scene event after restored channel/settings')
p=SceneProbe();p.sent.clear();p.tap(3);assert p.sent==[EVENT(2,1)]
p.tick();assert p.sent==[EVENT(2,1)]
p.tap(3);assert p.sent==[EVENT(2,1),EVENT(2,0)]
p.tap(3);p.sent.clear();p.query(1);assert EVENT(2,0) in p.sent
p=SceneProbe();p.tap(3);p.sent.clear();p.key(0,1);p.tap(3);p.tap(3);p.key(0,0)
assert p.sent.count(EVENT(2,0))==1
check('AUX Mute on/off immediate, no idle duplicates; pad-mode and Reset clears notify')
p=SceneProbe();p.uc.mem_write(0x80629b60,b'\x00');p.sent.clear();p.tap(3);assert not p.sent
p.hold_scene(0);p.tap_scene(0);p.tap_scene(0);assert not p.sent
check('notifications suppressed outside Editor session')
def select(p,op,mask=0):
 raw=bytes([240,82,0,0,111,15,1,5,op]+([] if op==0 else [mask&127,mask>>7])+[247])
 p.uc.mem_write(MSG,struct.pack('<I',len(raw))+raw);assert p.run(N['pc_query'],[MSG])==1;p.drain();return p.sent[-1]
p=SceneProbe();values=p.raw(N['cp_value'],54);mix=p.raw(CFG,0x306);saves=len(p.saves)
assert select(p,1,15)==bytes([240,82,0,0,110,15,1,5,0,0,0,15,0,247])
assert p.modes()==bytes(9) and p.flag('pc_saved')==15
p.tap(2);assert p.modes()==bytes([1]*4+[0]*5)
assert select(p,1,260)==bytes([240,82,0,0,110,15,1,5,0,4,2,4,2,247])
assert p.modes()==bytes([0,0,1,0,0,0,0,0,1])
p.tap(2);assert p.modes()==bytes(9) and p.flag('pc_saved')==260
assert select(p,0)[9:13]==bytes([0,0,4,2])
select(p,1,511);p.tap(2);assert p.modes()==bytes([1]*9)
select(p,1,0);assert p.modes()==bytes(9) and p.flag('pc_saved')==0
assert p.raw(N['cp_value'],54)==values and p.raw(CFG,0x306)==mix and len(p.saves)==saves
check('selection query/set preserves mixer view, updates active view, supports empty/all masks; no mixer/value/flash writes')
for raw in [bytes([240,82,0,0,111,15,1,127,0,247]),bytes([240,82,0,0,111,15,1,1,1,0,4,247]),bytes([240,82,0,0,111,15,1,1,1,128,0,247]),bytes([240,82,0,0,111,15,1,1,2,247])]:
 before=p.modes(),p.flag('pc_saved');p.uc.mem_write(MSG,struct.pack('<I',len(raw))+raw);assert not p.run(N['pc_query'],[MSG]);assert (p.modes(),p.flag('pc_saved'))==before
check('malformed mask/op/token rejected without mutation')
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),hardware_accessed=False)
(ROOT/'build/controller-pages/notification-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
