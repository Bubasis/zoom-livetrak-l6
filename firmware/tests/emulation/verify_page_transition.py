#!/usr/bin/env python3
"""HIGH controller integration: real compiled hooks and native EQ/LED routines."""
import sys,struct,json,hashlib,random,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/firmware'),str(ROOT/'tools/device')]
from unicorn import UC_HOOK_CODE
from unicorn import arm_const as A
from verify_stereo_aux import Rig,STACK
from verify_pad_protocol import IMAGE,BIAS
import build_stereo_only as build
T=build.plan(ROOT/'src/capture/master/stereo-only.elf');P=T['pack'];N=P['names']
CONFIG=0x80440dc8;PACKET=0x21020000;MAIN=PACKET+256;RECV=PACKET+512;LED=0x8062939c
class Probe(Rig):
 def __init__(self,patched=True):
  super().__init__();self.events=[];self.sent=[];self.applies=[];self.keys={};self.patched=patched;self.saves=[]
  j=P['jumps'];self.uc.mem_write(j['candidate_code_start'],P['code']);self.uc.mem_write(j['globals_start'],bytes(j['globals_end']-j['globals_start']))
  if patched:
   for p in T['patches']:
    if p['adapter'] in ['cp_select','cp_ring','cp_midi_hook','health_parser','cp_reserved_clear','cp_draw']:self.uc.mem_write(p['site'],bytes.fromhex(p['patch']))
  # RTOS receive/locks and DSP apply are fixtures. Original native setters,
  # getters, pan/ring maps, full ring writer and select writer execute.
  for at in [0x80076950,0x800763d8,0x80020690]:self.stub(at)
  self.uc.hook_add(UC_HOOK_CODE,lambda u,a,n,x:self.saves.append(a),begin=0x80006ab8,end=0x80006ab8)
  for addr in [0x80002878,0x80002968,0x80002ac0,0x800028d8,0x80002918,0x80002928,0x8003e840]:self.stub(addr)
  self.stub(0x80002938,lambda u:self.applies.append([u.reg_read(r) for r in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2,A.UC_ARM_REG_R3]]))
  self.stub(0x80020ca0,self.post);self.stub(0x80031648,self.send)
  self.stub(0x80008478,lambda u:u.reg_write(A.UC_ARM_REG_R0,self.keys.get(u.reg_read(A.UC_ARM_REG_R0),0)),return_value=None)
  self.uc.mem_write(0x80629b60,b'\x02');self.put(N['mr_state'],0x21010000);self.put(N['mr_main_ready'],1001)
  self.run(N['cp_init']);self.put(N['pc_loaded'],1);self.uc.mem_write(CONFIG+0x2310,b'\x00\x00');self.put(0x801f9050,10000)
  # Distinct native HIGH values make accidental bank copying obvious.
  for ch,lane in enumerate([0,1,2,4,6,8]):self.uc.mem_write(CONFIG+21*lane+2,bytes([10+15*ch]))
 def put(self,a,v):self.uc.mem_write(a,struct.pack('<I',v))
 def word(self,a):return struct.unpack('<I',self.raw(a,4))[0]
 def stub(self,a,fn=None,return_value=0):
  def h(u,pc,n,x):
   if fn:fn(u)
   if return_value is not None:u.reg_write(A.UC_ARM_REG_R0,return_value)
   u.reg_write(A.UC_ARM_REG_PC,u.reg_read(A.UC_ARM_REG_LR))
  self.uc.hook_add(UC_HOOK_CODE,h,begin=a,end=a)
 def post(self,u):
  self.events.append([u.reg_read(r) for r in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2,A.UC_ARM_REG_R3]]+[self.word(u.reg_read(A.UC_ARM_REG_SP))])
 def send(self,u):self.sent.append((self.raw(u.reg_read(A.UC_ARM_REG_R0),u.reg_read(A.UC_ARM_REG_R1)),u.reg_read(A.UC_ARM_REG_R2)))
 def main(self,p):
  self.uc.mem_write(MAIN,struct.pack('<5I',*p));self.run(N['mr_main_receive'],[MAIN]);return list(struct.unpack('<5I',self.raw(MAIN,20)))
 def drain(self):
  while self.events:
   p=self.main(self.events.pop(0))
   if p[0]==2 and 0x5c<=p[2]<0x5c+66:self.run(0x8003d390,[p[2]-0x5c,p[3]])
 def query(self,op=0,page=0,args=(),token=1):
  raw=bytes([240,82,0,0,111,11,2,token,op,page,*args,247]);self.uc.mem_write(PACKET,struct.pack('<I',len(raw))+raw)
  self.run(0x800301f0,[PACKET]);self.drain();b=self.sent[-1][0]
  assert b[:8]==bytes([240,82,0,0,110,11,2,token]) and b[-1]==247
  assert len(b)==(65 if op==3 else 182) if page==127 else len(b)==30
  return b
 def midi(self,ch,cc,val):
  self.uc.mem_write(RECV,struct.pack('<I',3)+bytes([176+ch,cc,val]));self.run(0x8002f490,[RECV]);self.drain()
 def turn(self,ch,delta):
  p=self.main([0,1,35+ch,delta&255,0])
  if p[0]==0:
   self.uc.mem_write(STACK,bytes(4));self.run(0x8003dc88,[ch,self.raw(CONFIG+0x2310,1)[0],0,delta&255])
 def rings(self):return self.raw(LED+48*2,108)
 def native(self):return self.raw(CONFIG,0x3000)
p=Probe();stock=Probe(False)
p.stub(0x8001e4d8);stock.stub(0x8001e4d8)
for pg in range(9):
 for k in range(6):
  p.uc.mem_write(N['cp_value']+6*pg+k,bytes([(pg*13+k*17)%128]))
  p.run(0x8003d390,[pg*6+k,15+pg*8+k])
stock.uc.mem_write(CONFIG,p.native());cases=0
for source in range(9):
 for dest in range(9):
  for source_controller in [0,1]:
   for dest_controller in [0,1]:
    modes=bytearray(9);modes[source]=source_controller;modes[dest]=dest_controller
    p.uc.mem_write(N['cp_mode'],bytes(modes));p.uc.mem_write(CONFIG+0x2310,bytes([source]))
    p.run(0x8003fda8,[source]);native=p.raw(CONFIG,0x306)
    if dest_controller:
     for k in range(6):
      value=p.raw(N['cp_value']+6*dest+k,1)[0];pattern=p.raw(0x800a1378+value,1)[0]
      stock.run(0x800076b8,[k,0,pattern])
    else:stock.run(0x8003fda8,[dest])
    expected=stock.rings()
    p.run(0x8003dd20,[dest]);first=p.rings()
    assert first==expected,('first press',source,dest,source_controller,dest_controller)
    assert p.word(N['cp_render_page'])==0 and p.raw(CONFIG+0x2310,1)==bytes([dest])
    p.run(0x8003dd20,[dest]);assert p.rings()==first,('second press differs',source,dest)
    assert p.raw(CONFIG,0x306)==native
    cases+=1
# A direct renderer call with old VIEW is also correct without changing VIEW.
p.uc.mem_write(CONFIG+0x2310,b'\x04');p.uc.mem_write(N['cp_mode'],bytes(9));p.uc.mem_write(N['cp_mode']+4,b'\x01')
p.run(0x8003fda8,[8]);stock.run(0x8003fda8,[8]);assert p.rings()==stock.rings() and p.raw(CONFIG+0x2310,1)==b'\x04'
# Invalid arguments remain no-ops and do not leave a render context behind.
before=p.rings()
for bad in [9,255,0xffffffff]:p.run(0x8003fda8,[bad]);assert p.rings()==before and p.word(N['cp_render_page'])==0
report=dict(passed=True,transitions=cases,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),
 cases=['all81page pairs in all4source/destination mode combinations','first press matches destination bank and second press is identical','native mixer controls unchanged','explicit redraw context restored; invalid page no-op'],
 limitations=['ARM emulation; actual panel display still needs physical confirmation','RTOS locks and DSP applies use fixtures; original page selector and LED writer execute'])
(ROOT/'build/controller-pages/transition-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,transitions=cases)))
