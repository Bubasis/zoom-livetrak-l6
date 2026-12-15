#!/usr/bin/env python3
"""Compiled Main-owned pad controls with native getters, setter and LED writers.
ADC, RTOS, native pad playback, save requests are intercepted; no device access.
"""
import sys,json,struct,hashlib,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/firmware'),str(ROOT/'tools/device')]
import build_stereo_only as custom,build_master_ref,plan_master_ref
build_master_ref.build=custom.build;plan_master_ref.plan=custom.plan
import verify_stereo_aux_hooks as h
from unicorn import UC_HOOK_CODE
from unicorn import arm_const as A
N=h.NAMES;P=h.PACK;T=h.PLAN;B=h.B;C=h.C;CFG=0x80440dc8;LED=0x8062939c;MSG=0x21020000;PC_TICK=0x4c365054
class Probe(h.Probe):
 def __init__(self):
  super().__init__(True,stereo=True);self.pot=127;self.keys={};self.events=[];self.saves=[];self.sent=[];self.native_pads=[];self.stops=[]
  for p in T['patches']:self.uc.mem_write(p['site'],bytes.fromhex(p['patch']))
  for at in [0x80076950,0x800763d8,0x80020690,0x8001e4d8,0x80002890]:h.stub(self,at,1)
  self.stub(0x80006ab8,lambda u:self.saves.append(1))
  self.stub(0x80002d08,lambda u:self.stops.append(u.reg_read(A.UC_ARM_REG_R0)))
  self.stub(0x80002370,lambda u:None);self.stub(0x8003de40,lambda u:None)
  self.stub(0x800408b0,lambda u:self.native_pads.append(tuple(u.reg_read(reg) for reg in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2])))
  self.stub(0x80020ca0,self.post);self.stub(0x80031648,lambda u:self.sent.append(self.raw(u.reg_read(A.UC_ARM_REG_R0),u.reg_read(A.UC_ARM_REG_R1))))
  self.stub(0x80008478,lambda u:u.reg_write(A.UC_ARM_REG_R0,self.keys.get(u.reg_read(A.UC_ARM_REG_R0),0)))
  self.put(0x801f9050,10000);self.put(N['mr_main_ready'],1001);self.uc.mem_write(0x80629b60,b'\x02')
  self.run(N['cp_init']);self.uc.mem_write(CFG+0x2310,b'\x00\x00')
  for lane in [0,1,2,4,6,8]:self.uc.mem_write(CFG+21*lane+19,b'\x01\x01')
  for a,v in [(C+0x1e8,1),(C+0x1ec,1),(C+0x1f4,1),(C+0x1f8,1),(C+0x1dc,-1),(C+0x1e0,-1)]:self.floats(a,[v])
  self.main([3,0,0,0,0])
 def put(self,a,v):self.uc.mem_write(a,struct.pack('<I',v))
 def word(self,a):return struct.unpack('<I',self.raw(a,4))[0]
 def stub(self,at,fn):
  def hook(u,a,n,x):fn(u);u.reg_write(A.UC_ARM_REG_PC,u.reg_read(A.UC_ARM_REG_LR))
  self.uc.hook_add(UC_HOOK_CODE,hook,begin=at,end=at)
 def post(self,u):self.events.append([u.reg_read(reg) for reg in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2,A.UC_ARM_REG_R3]]+[self.word(u.reg_read(A.UC_ARM_REG_SP))])
 def main(self,p,dispatch=False):
  self.uc.mem_write(MSG,struct.pack('<5I',*p));self.run(N['mr_main_receive'],[MSG]);out=list(struct.unpack('<5I',self.raw(MSG,20)))
  if dispatch and out[0]==0:self.run(0x8002c9d8,[MSG])
  return out
 def drain(self):
  steps=0
  while self.events:
   steps+=1;assert steps<100;self.main(self.events.pop(0),True)
 def tick(self,dt=25):
  self.put(0x801f9050,self.word(0x801f9050)+dt);self.run(N['pc_poll']);self.drain()
 def key(self,i,on):
  self.keys[21+i]=on;out=self.main([0,0 if on else 1,21+i,0,0],True);self.drain();return out
 def tap(self,i):self.key(i,1);self.key(i,0)
 def flag(self,name):return self.word(N[name])
 def led(self,n):return tuple(self.raw(LED+2*n,2))
 def modes(self):return self.raw(N['cp_mode'],9)
 def chord(self):
  for i in range(4):self.key(i,1)
  self.tick(1999);self.tick(25)
  for i in range(4):self.key(i,0)
 def query(self,op):
  raw=bytes([240,82,0,0,111,13,1,3,op,247]);self.uc.mem_write(MSG,struct.pack('<I',len(raw))+raw)
  assert self.run(N['pc_query'],[MSG])==1;self.drain();return self.sent[-1]
results=[]
def passed(s):results.append(s)
p=Probe();assert p.flag('pc_native')==0 and p.flag('pc_house')==0
p.run(N['pc_refresh']);assert p.led(44)==(0,0) and p.led(46)==(2,0)
p.run(N['sa_set'],[0]);assert p.run(N['sa_mode'])==0;p.run(N['sa_set'],[1]);assert p.run(N['sa_mode'])==1
passed('custom default and stereo routing set/query with off settings-modifier LED')
# Three separate mode pages, suspend/restore, then fresh selection while suspended.
for pg in [0,2,6]:p.main([3,0x4c364354,pg,0,0]) if pg==0 else None
p.uc.mem_write(N['cp_mode'],bytes([1,0,1,0,0,0,1,0,0]));p.run(N['pc_refresh']);assert p.led(46)==(16,1)
p.tap(2);assert p.modes()==bytes(9) and p.flag('pc_saved')==69
p.tap(2);assert p.modes()==bytes([1,0,1,0,0,0,1,0,0]);p.tap(2)
p.main([3,0x4c364354,0,0,0]);assert p.modes()==bytes([1,0,0,0,0,0,0,0,0]) and p.flag('pc_saved')==1
p.main([3,0x4c364354,0,0,0]);assert p.flag('pc_saved')==0
passed('controller suspend restores exact mask; manual page hold starts new mask including clear')
# House mute affects only AUX gains and maintains mute-state LED distinction.
p.run(0x80002b08,[100,1]);master=p.f(B+0x6214);native=p.raw(CFG,0x3000)
for i,lane in enumerate([0,1,2,4,6,8]):p.uc.mem_write(CFG+21*lane,bytes([i%2]))
p.tap(3);assert p.flag('pc_house')==1 and p.values(B+0x6218,2)==(0,0) and p.f(B+0x6214)==master
for i in range(6):assert p.led(i)==(16,0 if i%2 else 1)
assert p.led(47)==(16,1)
p.run(0x80002b08,[50,1]);p.run(0x8000c648,[1]);p.run(0x80002b58,[0]);assert p.values(B+0x6218,2)==(0,0)
for lane in [0,1,2,4,6,8]:p.uc.mem_write(CFG+21*lane,b'\x01')
p.run(N['pc_refresh']);assert all(p.led(i)==(16,0) for i in range(6)) and p.led(47)==(16,1)
p.tap(3);assert p.flag('pc_house')==0 and p.values(B+0x6218,2)[0]<0
passed('AUX-only house mute survives gain changes/reset, LEDs preserve actual channel mute state')
# Pre/post actual setter, independent AUX settings and no controller output.
p=Probe();before=p.raw(N['cp_value'],54);pg=p.raw(CFG+0x2310,1)
p.key(1,1);assert p.flag('pc_edit')==1 and p.led(16)==(16,0) and p.led(17)==(0,0)
for ch,lane in enumerate([0,1,2,4,6,8]):
 p.main([0,1,35+ch,255,0]);assert p.raw(CFG+21*lane+19,2)==b'\x00\x01'
p.main([0,0,17,0,0]);assert p.flag('pc_aux')==1 and p.led(17)==(16,0) and p.led(16)==(0,0)
for ch,lane in enumerate([0,1,2,4,6,8]):
 p.main([0,1,35+ch,255,0]);assert p.raw(CFG+21*lane+19,2)==b'\x00\x00'
 p.main([0,1,35+ch,1,0]);assert p.raw(CFG+21*lane+19,2)==b'\x00\x01'
assert p.raw(N['cp_value'],54)==before and not p.sent
p.key(1,0);assert not p.flag('pc_edit') and p.raw(CFG+0x2310,1)==pg
passed('held AUX editor edits all12 real send points independently and restores page without CC output')
# Persistent mode and chord: no stereo/controller/mute toggles or native triggers.
p=Probe();p.tap(3);assert p.flag('pc_house')==1;stereo=p.run(N['sa_mode']);p.chord()
assert p.flag('pc_native')==1 and p.flag('pc_house')==0 and p.run(N['sa_mode'])==stereo and not p.native_pads
assert p.stops==[0,1,2,3]
store=CFG+0x391+120;record=p.raw(store,12);assert struct.unpack('<I',record[8:])[0]==zlib.crc32(record[:8])
assert p.run(N['pc_record_valid'],[store])==1
p.tick(1100);p.tap(0);assert p.native_pads==[(0,0,1),(0,0,0)]
p.native_pads.clear();p.key(1,1);p.tick(125);assert p.native_pads==[(1,0,1)];p.key(1,0);assert p.native_pads[-1]==(1,0,0)
p.native_pads.clear();p.chord();assert p.flag('pc_native')==0 and not p.native_pads
passed('all-four 2second chord switches both ways without individual actions; native tap/hold replay original dispatcher')
# Physical key release can precede queued release events; keep chord suppression latched.
p=Probe()
for i in range(4):p.key(i,1)
p.tick(2025);assert p.flag('pc_native')==1
p.keys={};p.tick(25)
for i in range(4):p.key(i,0)
assert not p.native_pads and p.run(N['sa_mode'])==1 and p.flag('pc_house')==0
# Native mode restores the original pot curve and removes AUX pot attenuation.
p.tick(1100);p.run(0x80002b08,[64,1]);native_gain=p.values(0x8008c258+4*(127-64),1)[0]
assert p.f(B+0x60b4)==native_gain and p.values(B+0x6218,2)==(-1,-1)
# Native pad LED requests are remembered under custom indications, restored afterward.
p=Probe();p.run(0x80007c90,[0,1,13]);p.query(1);p.tick(1100);assert p.led(44)==(13,0),p.led(44)
p.query(0);p.tick(1100);assert p.led(44)==(0,0)
# Mono AUX House Mute must still silence both independent outputs.
p.run(N['sa_set'],[0]);assert p.run(N['sa_mode'])==0;p.tap(3);assert p.values(B+0x6218,2)==(0,0)
p.tap(3);assert p.values(B+0x6218,2)==(-1,-1)
passed('queued chord releases remain suppressed, native LED/pot restoration and mono AUX mute')
# Reboot/load retains native choice but no mute/controller/saved mask.
p=Probe();assert p.query(1)[8:11]==bytes([0,1,0]);record=p.raw(store,12)
p.run(N['cp_init']);p.uc.mem_write(store,record);p.main([3,0,0,0,0]);assert p.flag('pc_native')==1 and p.flag('pc_house')==p.flag('pc_saved')==0 and p.modes()==bytes(9)
# Sanitizer preserves independent valid record even absent assignment record.
base=CFG+0x391;p.uc.mem_write(base,bytes([77])*120+record+bytes([88])*(1023-132));p.run(N['cp_reserved_clear'],[base,0,1023]);assert p.raw(base,1023)==bytes(120)+record+bytes(1023-132)
p.uc.mem_write(store+4,b'\x03');p.run(N['cp_reserved_clear'],[base,0,1023]);assert p.raw(base,1023)==bytes(1023)
passed('native selection CRC survives reserved sanitizer/load; corrupted record clears; transient states reset')
# Protocol rejects invalid framing and does not set House Mute.
p=Probe();b=p.query(2);assert len(b)==16 and b[8:11]==bytes([0,0,0]);assert p.query(1)[9]==1 and p.query(0)[9]==0
for op in [3,127]:
 raw=bytes([240,82,0,0,111,13,1,3,op,247]);p.uc.mem_write(MSG,struct.pack('<I',len(raw))+raw);assert p.run(N['pc_query'],[MSG])==0
passed('mode SysEx set/query is bounded and exposes native mode plus active/remembered masks')
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),hardware_accessed=False,limits=['Native playback/audio, actual key timing and LED visibility require hardware trial','RTOS and ADC intercepted; original AUX getter/setter, CRC, native dispatch and LED writers execute'])
(ROOT/'build/controller-pages/pad-controls-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
