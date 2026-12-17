#!/usr/bin/env python3
"""Native scene storage/dispatch plus compiled companion records and pad controls.
No device access. RTOS/flash and unrelated FX are fixtures; native scene copy,
MIDI parser, sanitizer hook, LED writers and AUX recompute execute.
"""
from pad_settings_fixture import *
DEFAULT_CC=bytes([*range(20,32),*range(33,38),*range(39,64),*range(85,91),*range(107,113)])

RECORD=CFG+0x415;PERSIST=0x803309a0;SIZE=200
class SceneProbe(Probe):
 def __init__(self):
  super().__init__();self.applies=0
  self.run(0x800324e8,[CFG]);self.uc.mem_write(0x800e5bed,b'\x01')
  self.stub(0x80005e28,lambda u:u.reg_write(A.UC_ARM_REG_R0,1))
  self.stub(0x8000aab0,lambda u:None);self.stub(0x8000a8d8,lambda u:None);self.stub(0x80021230,lambda u:None)
  # Replace only the high-level audio reapply entry with the original bulk
  # coefficient recompute, whose gain requests pass through the real filter.
  def reapply(u,a,n,x):
   self.applies+=1;u.reg_write(A.UC_ARM_REG_R0,1);u.reg_write(A.UC_ARM_REG_PC,0x8000c989)
  self.uc.hook_add(UC_HOOK_CODE,reapply,begin=0x8003d600,end=0x8003d600)
 def scene(self,s,sub):
  self.keys[27+s]=0 if sub==1 else 1
  return self.main([0,sub,27+s,0,0],True)
 def tap_scene(self,s):self.scene(s,0);self.scene(s,1)
 def hold_scene(self,s):self.scene(s,0);self.scene(s,3);self.scene(s,1)
 def drain(self):
  steps=0
  while self.events:
   steps+=1;assert steps<100
   out=self.main(self.events.pop(0),True)
   if out[0]==2:self.uc.mem_write(MSG,struct.pack('<5I',*out));self.run(0x8002c8c0,[MSG])
 def profile(self,i):
  for ch,lane in enumerate([0,1,2,4,6,8]):self.uc.mem_write(CFG+0xd2+lane,bytes([20+i*10+ch]))
  self.uc.mem_write(CFG+0x328,bytes([i+1]));self.uc.mem_write(CFG+0x31e,bytes([i%2]));self.uc.mem_write(CFG+0x31f,bytes([(i+1)%2]))
  cc=bytes(k if k!=32 else 0 for k in range(1,67));self.uc.mem_write(CFG+0x32d,cc)
  self.uc.mem_write(N['cp_channel'],bytes([8+i])*54);self.uc.mem_write(N['cp_cc'],DEFAULT_CC)
  mask=[1,18,260][i];self.uc.mem_write(N['cp_mode'],bytes((mask>>k)&1 for k in range(9)));self.put(N['pc_saved'],[3,34,264][i])
  self.run(N['sa_set'],[i%2])
 def extras(self):return (self.raw(CFG+0x328,1),self.raw(CFG+0x31e,2),self.raw(CFG+0x32d,66),self.raw(N['cp_channel'],54),self.raw(N['cp_cc'],54),self.modes(),self.flag('pc_saved'),self.run(N['sa_mode']))
results=[]
def passed(s):results.append(s)
p=SceneProbe();saved=[]
p.run(N['cp_knob_edit'],[5,8]);knob_record=p.raw(CFG+0x66d,12)
for i in range(3):
 p.profile(i);mix=p.raw(CFG,0x306);extra=p.extras();p.hold_scene(i)
 rec=p.raw(RECORD+SIZE*i,SIZE)
 assert p.word(CFG+0x308)&(1<<i) and p.raw(PERSIST+0x306*i,0x306)==mix
 assert p.run(N['sc_record_valid'],[RECORD+SIZE*i,i])==1 and struct.unpack('<I',rec[196:])[0]==zlib.crc32(rec[:196])
 assert struct.unpack('<I',rec[8:12])[0]==zlib.crc32(mix) and p.raw(0x800e5bf1+i,1)==b'\x00'
 assert not p.flag('sc_armed')
 assert p.raw(CFG+0x66d,12)==knob_record
 saved.append((mix,extra,rec))
passed('all3 physical hold saves native scene and CRC-bound companion before native save request; release never arms/recalls')
p.run(N['cp_knob_edit'],[4,44]);knob_record=p.raw(CFG+0x66d,12)
# Recall restores agreed extras; excludes House Mute,pad mode/pad data and controller values.
pad_data=bytes((i*7+31)%256 for i in range(0xc34));p.uc.mem_write(CFG+0x798,pad_data);notes=b'\x01\x02\x03\x04';p.uc.mem_write(CFG+0x329,notes)
for native in [0,1]:
 p.query(native)
 for house in [0,1]:
  p.put(N['pc_house'],house);p.run(N['am_refresh'],[1])
  for slot in range(3):
   values=bytes((k+slot*9)%128 for k in range(54));p.uc.mem_write(N['cp_value'],values)
   p.uc.mem_write(CFG+2,b'\x11');p.uc.mem_write(CFG+0x32d,bytes([0])*66)
   before_native=p.raw(CFG+0x391+120,12);p.requests.clear();p.tap_scene(slot)
   assert p.flag('sc_armed')==slot+1 and p.raw(CFG+2,1)==b'\x11' and p.led(29+slot)==(16,1)
   p.tap_scene(slot);assert not p.flag('sc_armed') and p.raw(CFG,0x306)==saved[slot][0] and p.extras()==saved[slot][1]
   assert p.raw(CFG+0x66d,12)==knob_record
   assert p.flag('pc_native')==native and p.flag('pc_house')==house and p.raw(CFG+0x391+120,12)==before_native
   assert p.raw(CFG+0x798,0xc34)==pad_data and p.raw(CFG+0x329,4)==notes and p.raw(N['cp_value'],54)==values
   assert p.led(29+slot)==(16,0)
   if house:
    assert p.values(B+0x6218,2)==(0,0)
    assert all(abs(q[3])==0 for q in p.requests if q[0] in [B+0x6218,B+0x621c])
passed('12recalls restore mixer/stereo/MIDI/controller selections and assignments while preserving both House Mute states, pad modes, all pad data and controller values')
# Arming expiry/moving to another scene; no dirty blinking.
p=SceneProbe();p.hold_scene(0);p.hold_scene(1);p.tap_scene(0);assert p.flag('sc_armed')==1
p.tick(5025);assert p.flag('sc_armed')==0 and p.led(29)==(2,0)
p.tap_scene(0);p.tap_scene(1);assert p.flag('sc_armed')==2
p.uc.mem_write(CFG+2,b'\x02');p.run(0x80041228,[]);assert p.led(30)==(16,1)
p.tap_scene(1);p.uc.mem_write(CFG+2,b'\x04');p.run(0x80041228,[]);assert p.led(30)==(16,0)
p.tap_scene(0);p.hold_scene(0);assert not p.flag('sc_armed') and p.led(29)==(16,0)
passed('5second arming timeout, switching armed slot, hold supersedes armed recall, dirty native LED writes cannot reintroduce blinking')
# Erase current scene is logical availability removal without touching current state/audio.
p=SceneProbe();p.profile(0);p.hold_scene(0);p.profile(1);p.hold_scene(1);p.put(N['pc_house'],1);p.run(N['am_refresh'],[1])
mix=p.raw(CFG,0x306);extra=p.extras();modes=p.modes();gains=p.values(B+0x6218,2);other=p.raw(RECORD+SIZE,SIZE);applies=p.applies
p.key(0,1);p.tap_scene(0);p.key(0,0)
assert not (p.word(CFG+0x308)&1) and p.led(29)==(0,0) and p.raw(RECORD,SIZE)==bytes(SIZE)
assert p.raw(CFG,0x306)==mix and p.extras()==extra and p.flag('pc_house')==1 and p.modes()==modes and p.values(B+0x6218,2)==gains and p.applies==applies and p.raw(RECORD+SIZE,SIZE)==other
p.tap_scene(0);assert not p.flag('sc_armed') and p.raw(CFG,0x306)==mix
p.hold_scene(0);assert p.word(CFG+0x308)&1 and p.run(N['sc_record_valid'],[RECORD,0])==1
passed('modifier+scene erase clears only targeted slot and companion; empty tap is inert, hold saves again; House Mute and mix unchanged')
# MIDI Program Change routes through actual native parser/category2 immediately.
p=SceneProbe();p.profile(0);p.hold_scene(0);p.uc.mem_write(CFG+2,b'\x13');p.uc.mem_write(CFG+0x31e,b'\x00')
raw=bytes([0xc0|p.raw(CFG+0x328,1)[0],0]);pkt=MSG+0x200;p.uc.mem_write(pkt,struct.pack('<I',len(raw))+raw)
p.run(0x8002f868,[pkt]);p.drain();assert p.raw(CFG,0x306)==p.raw(PERSIST,0x306) and not p.flag('sc_armed')
passed('single native MIDI Program Change recalls immediately through real MIDI parser and category2 dispatcher')
# Global save/load model and sanitizer preserve3 independent records, not transient modes.
p=SceneProbe()
for i in range(3):p.profile(i);p.hold_scene(i)
p.run(N['cp_knob_edit'],[5,38]);p.run(N['cp_knob_edit'],[4,72])
p.query(1);p.put(N['pc_house'],1);p.run(0x8002c198,[CFG+0x308]);image=p.raw(PERSIST,0x17c4)
q=SceneProbe();q.uc.mem_write(PERSIST,image);q.run(0x8002baa0,[PERSIST]);q.run(0x8002bf48,[CFG+0x308]);q.run(N['cp_init']);q.main([3,0,0,0,0])
assert q.raw(CFG+0x66d,12)==p.raw(CFG+0x66d,12) and q.raw(CFG+0x672,2)==bytes([54,72])
assert q.flag('pc_native')==1 and q.flag('pc_house')==0 and q.modes()==bytes(9) and q.flag('pc_saved')==0
for i in range(3):assert q.run(N['sc_record_valid'],[RECORD+SIZE*i,i])==1
q.run(0x8003e7d8,[2]);assert q.modes()==bytes([0,0,1,0,0,0,0,0,1]) and q.flag('pc_native')==1 and not q.flag('pc_house')
passed('native global copy/load plus modified sanitizer preserve all3 scene extensions while boot resets transient modes and House Mute')
# Corrupt/unknown/mismatched records are ignored independently; no invented defaults.
p=SceneProbe();p.profile(0);p.hold_scene(0);good=p.raw(RECORD,SIZE)
for at in [0,4,5,6,12,13,14,15,16,82,136,191,193,194,196]:
 bad=bytearray(good);bad[at]=255
 if at!=196:struct.pack_into('<I',bad,196,zlib.crc32(bad[:196]))
 p.uc.mem_write(RECORD,bytes(bad));assert p.run(N['sc_record_valid'],[RECORD,0])==0,at
 p.profile(2);before=p.extras();p.run(0x8003e7d8,[0]);assert p.extras()==before
p.uc.mem_write(RECORD,good);p.uc.mem_write(PERSIST+8,b'\x22');p.profile(2);before=p.extras();p.run(0x8003e7d8,[0]);assert p.extras()==before
p.uc.mem_write(RECORD,bytes(SIZE));p.profile(1);before=p.extras();p.run(0x8003e7d8,[0]);assert p.extras()==before
passed('invalid version/slot/ranges/CCs/CRC and changed native payload safely fall back to native scene scope; legacy scene extras untouched')
# Custom Reset preserves saved native scenes and all companion records.
p=SceneProbe();p.profile(1);p.hold_scene(1);comp=p.raw(RECORD,600);native=p.raw(PERSIST,0x912)
p.run(N['pc_reset']);assert p.raw(RECORD,600)==comp and p.raw(PERSIST,0x912)==native
p.put(N['pc_house'],1);p.run(N['am_refresh'],[1]);p.run(0x8003e7d8,[1]);assert p.flag('pc_house')==1 and p.values(B+0x6218,2)==(0,0)
passed('custom reset leaves saved native scenes and companion records intact; later recall still preserves House Mute')
# Ring endpoints and AUX brightness/blink convey independent stereo/controller states.
p=SceneProbe();p.key(1,1)
for ch,lane in enumerate([0,1,2,4,6,8]):
 for post in [0,1]:
  p.uc.mem_write(CFG+21*lane+19,bytes([post]));p.run(0x800412f8,[0]);levels=p.raw(LED+2*(48+9*ch),18)
  assert levels==b''.join(bytes([16 if i==(8 if post else 0) else 0,0]) for i in range(9))
p.key(1,0)
for stereo in [0,1]:
 p.run(N['sa_set'],[stereo])
 for page in [4,5]:
  for controller in [0,1]:
   p.uc.mem_write(N['cp_mode']+page,bytes([controller]));p.run(0x80007668,[page,1]);assert p.led(12+page)==(2 if stereo else 16,controller)
passed('all6 pre/post displays use opposite physical ring endpoints; AUX1/AUX2 brightness and blink encode stereo and controller independently')
# Exercise the stock persistent copy and sanitizer on each fresh boot.
def reboot(source):
 source.run(0x8002c198,[CFG+0x308])
 probe=SceneProbe()
 probe.uc.mem_write(PERSIST,source.raw(PERSIST,0x17c4))
 probe.run(0x8002baa0,[PERSIST]);probe.run(0x8002bf48,[CFG+0x308])
 probe.run(N['cp_init']);probe.saves.clear()
 probe.main([3,0,0,0,0])
 return probe

live=CFG+0x391
old=bytes(range(20,74))
custom_cc=old[:-1]+bytes([99])
for customised in (False,True):
 p=SceneProbe()
 for i in range(3):
  p.profile(i)
  p.uc.mem_write(N['cp_channel'],bytes([15])*54)
  p.uc.mem_write(N['cp_cc'],custom_cc if i==1 else old)
  p.hold_scene(i)
 scene=p.raw(RECORD+SIZE,SIZE)
 if customised:p.uc.mem_write(N['cp_channel']+53,bytes([14]))
 p.run(N['cp_store_assignments'])
 original=p.raw(live,120)
 q=reboot(p)
 assert q.saves==[1]
 assert q.run(N['cp_record_valid'],[live])==1
 assert q.raw(live+62,54)==q.raw(N['cp_cc'],54)==(old if customised else DEFAULT_CC)
 assert q.raw(live+8,54)==q.raw(N['cp_channel'],54)==original[8:62]
 if customised:assert q.raw(live,120)==original
 for i in range(3):
  addr=RECORD+SIZE*i
  assert q.run(N['sc_record_valid'],[addr,i])==1
  assert q.raw(addr+136,54)==(custom_cc if i==1 else DEFAULT_CC)
 assert q.raw(RECORD+SIZE,SIZE)==scene
 r=reboot(q)
 assert not r.saves and r.raw(live,120)==q.raw(live,120)
 assert r.raw(RECORD,3*SIZE)==q.raw(RECORD,3*SIZE)
passed('old live and scene defaults migrate with one save, single-pair edits survive and reboot is idle')
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),hardware_accessed=False,limits=['ARM emulation; flash writes/actual powercycle and physical panel timing pending','High-level audio reapply replaced by native bulk coefficient recompute, not full audio callback','Controller values excluded by design; native Sound Pad settings and operating mode preserved'])
(ROOT/'build/controller-pages/scene-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
