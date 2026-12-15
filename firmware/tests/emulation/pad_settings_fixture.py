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
N=h.NAMES;P=h.PACK;T=h.PLAN;B=h.B;C=h.C;CFG=0x8032ddc8;LED=0x8051639c;MSG=0x21020000;PC_TICK=0x4c365054
class Probe(h.Probe):
 def __init__(self):
  super().__init__(True,stereo=True);self.pot=127;self.keys={};self.events=[];self.saves=[];self.sent=[];self.native_pads=[];self.stops=[]
  for p in T['patches']:self.uc.mem_write(p['site'],bytes.fromhex(p['patch']))
  for at in [0x80078010,0x80077a98,0x80020a40,0x8001e888,0x80002918]:h.stub(self,at,1)
  self.stub(0x80006b48,lambda u:self.saves.append(1))
  self.stub(0x80002d98,lambda u:self.stops.append(u.reg_read(A.UC_ARM_REG_R0)))
  self.stub(0x80002370,lambda u:None);self.stub(0x8003f390,lambda u:None);self.stub(0x8003d600,lambda u:None)
  self.stub(0x80041e00,lambda u:self.native_pads.append(tuple(u.reg_read(reg) for reg in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2])))
  self.stub(0x80021050,self.post);self.stub(0x80031b70,lambda u:self.sent.append(self.raw(u.reg_read(A.UC_ARM_REG_R0),u.reg_read(A.UC_ARM_REG_R1))))
  self.stub(0x800085a8,lambda u:u.reg_write(A.UC_ARM_REG_R0,self.keys.get(u.reg_read(A.UC_ARM_REG_R0),0)))
  self.put(0x800e6060,10000);self.put(N['mr_main_ready'],1001);self.uc.mem_write(0x80516b60,b'\x02')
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
  if dispatch and out[0]==0:self.run(0x8002cdb0,[MSG])
  return out
 def drain(self):
  steps=0
  while self.events:
   steps+=1;assert steps<100;self.main(self.events.pop(0),True)
 def tick(self,dt=25):
  self.put(0x800e6060,self.word(0x800e6060)+dt);self.run(N['pc_poll']);self.drain()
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
