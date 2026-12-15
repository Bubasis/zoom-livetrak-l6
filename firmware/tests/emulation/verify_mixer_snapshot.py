#!/usr/bin/env python3
"""Read-only snapshot versus original L6 MIDI setters, ARM execution only."""
import sys,json,struct,random,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/firmware'),str(ROOT/'tools/device')]
from unicorn import UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn import arm_const as A
import build_stereo_only as build
from verify_stereo_aux import Rig
from verify_pad_protocol import IMAGE,BIAS
T=build.plan(ROOT/'src/capture/master/stereo-only.elf');P=T['pack'];N=P['names']
CONFIG=0x80440dc8;BUFFER=0x21020000;PACKET=BUFFER+256;MAIN=PACKET+256
class Probe(Rig):
 def __init__(self):
  super().__init__();self.events=[];self.sent=[];self.writes=[]
  j=P['jumps'];self.uc.mem_write(j['candidate_code_start'],P['code']);self.uc.mem_write(j['globals_start'],bytes(j['globals_end']-j['globals_start']))
  self.uc.mem_write(CONFIG+0x2310,b'\xff\xff')
  self.uc.mem_write(0x80629b60,b'\x02')
  # Apply DSP and panel operations are fixtures; real Main MIDI dispatch,
  # getters and setters execute and update native RAM settings.
  for at in [0x80002938,0x80002878,0x80002968,0x80002ac0,0x800028d8,0x80002918,0x80002928,
             0x80076950,0x800763d8,0x800076b8,0x80007a40,0x80007628,0x8003e700,0x8003eb98,0x8003de40,0x8003e288,
             0x80002388,0x80002ab8,0x80007e60,0x80020690]:self.stub(at)
  self.stub(0x80020ca0,self.post);self.stub(0x80031648,self.send)
 def stub(self,at,fn=None):
  def h(u,a,n,x):
   if fn:fn(u)
   u.reg_write(A.UC_ARM_REG_R0,0);u.reg_write(A.UC_ARM_REG_PC,u.reg_read(A.UC_ARM_REG_LR))
  self.uc.hook_add(UC_HOOK_CODE,h,begin=at,end=at)
 def post(self,u):self.events.append([u.reg_read(r) for r in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2]])
 def send(self,u):self.sent.append((self.raw(u.reg_read(A.UC_ARM_REG_R0),u.reg_read(A.UC_ARM_REG_R1)),u.reg_read(A.UC_ARM_REG_R2)))
 def values66(self):
  assert self.run(N['mix_values'],[BUFFER])==0
  return list(self.raw(BUFFER,66))
 def drain(self):
  while self.events:
   e=self.events.pop(0);self.uc.mem_write(MAIN,struct.pack('<5I',*e,0,0));self.run(N['mr_main_receive'],[MAIN])
 def parse(self,raw,length=None):
  self.uc.mem_write(PACKET,struct.pack('<I',len(raw) if length is None else length)+raw+bytes(20))
  return self.run(N['sa_query'],[PACKET])
request=lambda token:bytes([240,82,0,0,111,10,1,token,0,247])
results=[]
def passed(name,**kw):results.append(dict(name=name,passed=True,**kw))
p=Probe();expected=[0]*66;checks=0
for id in range(66):
 vals=[0,1,31,63,64,100,127] if id<54 else [0,63,64,127] if id!=64 else [0,25,26,50,51,76,77,101,102,127]
 for v in vals:
  try:p.run(0x8003d390,[id,v])
  except Exception as exc:raise RuntimeError(('stock MIDI setter',id,v,hex(p.uc.reg_read(A.UC_ARM_REG_PC)))) from exc
  expected[id]=v if id<54 else (0 if v<26 else 26 if v<51 else 51 if v<77 else 77 if v<102 else 102) if id==64 else (127 if v>63 else 0)
  got=p.values66();assert got==expected,(id,v,[(k,a,b) for k,(a,b) in enumerate(zip(got,expected)) if a!=b]);checks+=1
passed('66 controls match original MIDI dispatch including thresholds and effect quantization',roundtrips=checks)
# randomized full mixer changes followed by a single query.
rnd=random.Random(24)
for _ in range(400):
 id=rnd.randrange(66);v=rnd.randrange(128);p.run(0x8003d390,[id,v])
 expected[id]=v if id<54 else (0 if v<26 else 26 if v<51 else 51 if v<77 else 77 if v<102 else 102) if id==64 else (127 if v>63 else 0)
assert p.values66()==expected
before=p.raw(CONFIG,0x3000);p.sent.clear();p.events.clear()
assert p.parse(request(19))==1 and not p.sent
# The parser buffer may be reused before Main; only copied token is kept.
p.uc.mem_write(PACKET,b'X'*40);p.drain()
reply,route=p.sent[-1];assert route==2 and reply==bytes([240,82,0,0,110,10,1,19,0,66]+expected+[247])
assert p.raw(CONFIG,0x3000)==before
passed('single coherent Main snapshot, copied request token and unchanged mixer settings',reply_bytes=len(reply))
# Watch actual ARM writes during queries; only output/stack/control-service memory may change.
writes=[]
h=p.uc.hook_add(UC_HOOK_MEM_WRITE,lambda u,kind,at,n,v,x:writes.append((at,n)))
for _ in range(50):assert p.parse(request(20))==1;p.drain()
p.uc.hook_del(h)
assert not any(CONFIG<=a<CONFIG+0x3000 for a,n in writes)
assert all(route==2 and b[4:7]==bytes([110,10,1]) for b,route in p.sent)
passed('repeated queries write no mixer settings and emit only snapshot SysEx',queries=50)
# Closed session and malformed payload do nothing; no queued custom request.
p.sent.clear();p.events.clear();valid=request(30)
for length in list(range(10))+[11,500,0xffffffff]:assert p.parse(valid,length)==0
for offset in range(10):
 for value in [0,1,2,3,10,126,127,128,247,255]:
  raw=bytearray(valid);raw[offset]=value
  good=raw[:7]==valid[:7] and raw[7]<127 and raw[8]==0 and raw[9]==247
  # kind9/op0 remains a valid existing stereo command, so exclude it.
  if not good:assert p.parse(raw)==0,(offset,value)
for session in [0,1,3,255]:
 p.uc.mem_write(0x80629b60,bytes([session]));assert p.parse(valid)==0
p.uc.mem_write(0x80629b60,b'\x02');assert not p.events and not p.sent
# Close after enqueue; Main discards without reading/sending.
assert p.parse(valid)==1;p.uc.mem_write(0x80629b60,b'\x00');p.drain();assert not p.sent
p.uc.mem_write(0x80629b60,b'\x02')
passed('malformed requests and disconnected sessions cannot obtain a snapshot')
# Corrupt stored value produces an error, never a byte with bit7 set.
p.uc.mem_write(CONFIG+2,b'\xff');assert p.parse(request(31))==1;p.drain()
assert p.sent[-1]==(bytes([240,82,0,0,110,10,1,31,3,0,247]),2)
passed('out-of-range native state returns a bounded error without unsafe payload')
# Only the compiled extension changes, not extra patch sites or stock update regions.
assert len(T['patches'])==25 and len(T['DSP_patches'])==2
image=(ROOT/'build/controller-pages/L6.BIN').read_bytes()
assert image[:0x1fc]==IMAGE[:0x1fc] and image[0x2851f8:]==IMAGE[0x2851f8:]
passed('same patch sites and preserved update header and resource regions')
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256(image).hexdigest(),
 limitations=['ARM emulation; actual USB and control positions need hardware comparison',
 'DSP applies and panel outputs intercepted in setter roundtrips; getters/setting writes are real stock instructions',
 'Snapshot covers66 stock CC-mapped controls; effect parameters and AUX send points remain in stock139-byte config read'])
(ROOT/'build/controller-pages/snapshot-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,groups=len(results))))
