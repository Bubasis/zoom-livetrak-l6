#!/usr/bin/env python3
"""SOUND PAD stereo AUX master; actual ARM setters/filter/output gain stage."""
import sys,json,struct,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/firmware'),str(ROOT/'tools/device')]
import build_stereo_only as custom,build_master_ref,plan_master_ref
build_master_ref.build=custom.build;plan_master_ref.plan=custom.plan
import verify_stereo_aux_hooks as h
from unicorn import UC_HOOK_CODE
from unicorn import arm_const as A
B,C=h.B,h.C;P=h.PACK;N=h.NAMES;T=h.PLAN
f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
class Probe(h.Probe):
 def __init__(self,stereo=False):
  super().__init__(True,stereo=stereo);self.pot=127;self.sent=[]
  for p in T['patches']:
   if p['adapter'] in ['am_pad','am_reset']:self.uc.mem_write(p['site'],bytes.fromhex(p['patch']))
  h.stub(self,0x80076950,1);h.stub(self,0x800763d8,1)
  def pot(u,a,n,x):u.reg_write(A.UC_ARM_REG_R0,self.pot);u.reg_write(A.UC_ARM_REG_PC,u.reg_read(A.UC_ARM_REG_LR))
  self.uc.hook_add(UC_HOOK_CODE,pot,begin=0x800085e8,end=0x800085e8)
  for a,v in [(C+0x1e8,1),(C+0x1ec,1),(C+0x1f4,1),(C+0x1f8,1),(C+0x1dc,-1),(C+0x1e0,-1)]:self.floats(a,[v])
  self.floats(B+0x6218,[-1,-1]);self.floats(B+0x6214,[.75]);self.floats(B+0x60b4,[.25])
 def factor(self):self.run(N['am_factor']);return h.u2f(self.uc.reg_read(A.UC_ARM_REG_S0))
 def output(self):return self.values(B+0x6218,2)
results=[]
def passed(name,**kw):results.append(dict(name=name,passed=True,**kw))
p=Probe();p.uc.mem_write(N['pc_native'],struct.pack('<I',1));table=lambda v:p.values(0x8008c258+4*(127-v),1)[0]
for value in [0,1,16,32,64,87,100,126,127]:
 p.run(0x80002b08,[value,1]);assert p.f(B+0x60b4)==table(value) and p.output()==(-1,-1)
passed('native pad mode retains original SOUND PAD curve without touching AUX')
p.uc.mem_write(N['pc_native'],bytes(4));p.uc.mem_write(h.MODE,bytes([165,90]));pad=p.f(B+0x60b4);master=p.f(B+0x6214);last=-1
for value in range(128):
 before=len(p.requests);p.run(0x80002b08,[value,1]);gain=p.factor();expected=f32(table(value)/table(127))
 assert gain==expected and last<=gain<=1 and gain>=0;last=gain
 assert p.output()==(-gain,-gain) and p.f(B+0x60b4)==pad and p.f(B+0x6214)==master
 req=p.requests[before:];assert len(req)==2 and [(x[0],x[1],x[2]) for x in req]==[(B+0x6218,16,B+0x622c),(B+0x621c,16,B+0x6238)]
assert last==1 and table(0)==0
passed('all128positions share an attenuation-only curve and two matching16ms AUX ramps')
# Original scalar AUX gain stage on asymmetric stereo input blocks.
for value in [0,32,64,100,127]:
 p.run(0x80002b08,[value,1]);gain=p.factor()
 left=[float(1000+i*16) for i in range(64)];right=[v*2 for v in left]
 p.floats(B+0x35b8,left);p.floats(B+0x36b8,right);p.floats(B+0x33b8,[77]*128)
 p.uc.reg_write(A.UC_ARM_REG_R4,B);p.run(0x20226ce4,end=0x20227136)
 assert p.values(B+0x35b8,64)==tuple(f32(-gain*x) for x in left)
 assert p.values(B+0x36b8,64)==tuple(f32(-gain*x) for x in right)
 assert p.values(B+0x33b8,128)==tuple([77]*128)
passed('original DSP AUX gain stage scales both sides with preserved ratio and untouched MASTER blocks')
# Rerender/reset/recompute cannot bypass master factor; mono restores stock AUX.
p.run(0x80002b08,[64,1]);gain=p.factor();p.run(0x8000c648,[1]);assert p.output()==(-gain,-gain)
p.run(0x80002b58,[0]);assert p.output()==(-gain,-gain)
passed('native bulk recompute and reset gain requests retain knob attenuation')
q=Probe();q.pot=80;saves=[];h.stub(q,0x80006ab8,calls=saves)
pad=q.f(B+0x60b4);q.run(N['sa_set'],[1]);assert q.output()==(-q.factor(),-q.factor()) and q.f(B+0x60b4)==pad
q.pot=32;q.run(0x80002b08,[32,1]);pad=q.f(B+0x60b4);q.run(N['sa_set'],[0])
assert q.output()==(-q.factor(),-q.factor()) and q.f(B+0x60b4)==pad and len(saves)==2
# Unavailable worker always follows native pad path, even with stored stereo bytes.
q.uc.mem_write(h.MODE,bytes([165,90]));q.uc.mem_write(N['mr_state'],bytes(4));q.run(0x80002b08,[87,1]);assert q.f(B+0x60b4)==table(87)
passed('routing changes retain custom knob ownership; failed worker falls back to native')
# Status request is bounded and read-only.
p=Probe(stereo=True);p.uc.mem_write(0x80629b60,b'\x02');p.run(0x80002b08,[100,1]);events=[]
h.stub(p,0x80020ca0,calls=events)
def send(u,a,n,x):
 p.sent.append(p.raw(u.reg_read(A.UC_ARM_REG_R0),u.reg_read(A.UC_ARM_REG_R1)));u.reg_write(A.UC_ARM_REG_PC,u.reg_read(A.UC_ARM_REG_LR))
p.uc.hook_add(UC_HOOK_CODE,send,begin=0x80031648,end=0x80031648)
packet=0x21020000;raw=bytes([240,82,0,0,111,12,1,10,0,247]);p.uc.mem_write(packet,struct.pack('<I',10)+raw)
assert p.run(N['am_query'],[packet])==1 and events[-1][:3]==[3,0x4c36414d,10]
before=p.output();p.run(N['am_reply'],[10]);assert p.sent[-1]==bytes([240,82,0,0,110,12,1,10,0,1,100,247]) and p.output()==before
for length in [0,1,9,11,100,0xffffffff]:
 p.uc.mem_write(packet,struct.pack('<I',length)+raw);assert p.run(N['am_query'],[packet])==0
passed('SysEx knob-status request validates framing and changes no gains')
# Existing actual stereo ramp engine independently covers768sample movement.
passed('native AUX paired ramp engine still completes768samples',details=h.ramp_machinery())
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),limits=['ARM emulation and synthetic blocks; actual ADC/pot/audio/polarity need hardware qualification','Native ramp queue enqueue is intercepted except separate real ramp-engine check'])
(ROOT/'build/controller-pages/aux-master-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,groups=len(results))))
