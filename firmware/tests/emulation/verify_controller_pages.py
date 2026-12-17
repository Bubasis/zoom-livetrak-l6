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
CONFIG=0x8032ddc8;PACKET=0x21020000;MAIN=PACKET+256;RECV=PACKET+512;LED=0x8051639c
class Probe(Rig):
 def __init__(self,patched=True):
  super().__init__();self.events=[];self.sent=[];self.applies=[];self.keys={};self.patched=patched;self.saves=[]
  j=P['jumps'];self.uc.mem_write(j['candidate_code_start'],P['code']);self.uc.mem_write(j['globals_start'],bytes(j['globals_end']-j['globals_start']))
  if patched:
   for p in T['patches']:
    if p['adapter'] in ['cp_select','cp_ring','cp_midi_hook','health_parser','cp_reserved_clear','cp_draw']:self.uc.mem_write(p['site'],bytes.fromhex(p['patch']))
  # RTOS receive/locks and DSP apply are fixtures. Original native setters,
  # getters, pan/ring maps, full ring writer and select writer execute.
  for at in [0x80078010,0x80077a98,0x80020a40]:self.stub(at)
  self.uc.hook_add(UC_HOOK_CODE,lambda u,a,n,x:self.saves.append(a),begin=0x80006b48,end=0x80006b48)
  for addr in [0x80002900,0x800029f0,0x80002b50,0x80002960,0x800029a0,0x800029b0,0x8003fd90]:self.stub(addr)
  self.stub(0x800029c0,lambda u:self.applies.append([u.reg_read(r) for r in [A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2,A.UC_ARM_REG_R3]]))
  self.stub(0x80021050,self.post);self.stub(0x80031b70,self.send)
  self.stub(0x800085a8,lambda u:u.reg_write(A.UC_ARM_REG_R0,self.keys.get(u.reg_read(A.UC_ARM_REG_R0),0)),return_value=None)
  self.uc.mem_write(0x80516b60,b'\x02');self.put(N['mr_state'],0x21010000);self.put(N['mr_main_ready'],1001)
  self.run(N['cp_init']);self.put(N['pc_loaded'],1);self.uc.mem_write(CONFIG+0x2310,b'\x00\x00');self.put(0x800e6060,10000)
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
   if p[0]==2 and 0x5c<=p[2]<0x5c+66:self.run(0x8003e8e0,[p[2]-0x5c,p[3]])
 def query(self,op=0,page=0,args=(),token=1):
  raw=bytes([240,82,0,0,111,11,2,token,op,page,*args,247]);self.uc.mem_write(PACKET,struct.pack('<I',len(raw))+raw)
  self.run(0x800305c8,[PACKET]);self.drain();b=self.sent[-1][0]
  assert b[:8]==bytes([240,82,0,0,110,11,2,token]) and b[-1]==247
  assert len(b)==(65 if op==3 else 182) if page==127 else len(b)==30
  return b
 def midi(self,ch,cc,val):
  self.uc.mem_write(RECV,struct.pack('<I',3)+bytes([176+ch,cc,val]));self.run(0x8002f868,[RECV]);self.drain()
 def turn(self,ch,delta):
  p=self.main([0,1,35+ch,delta&255,0])
  if p[0]==0:
   self.uc.mem_write(STACK,bytes(4));self.run(0x8003f1d8,[ch,self.raw(CONFIG+0x2310,1)[0],0,delta&255])
 def rings(self):return self.raw(LED+48*2,108)
 def native(self):return self.raw(CONFIG,0x3000)
results=[]
def passed(name,**kw):results.append(dict(name=name,passed=True,**kw))

DEFAULT_CC=bytes([*range(20,32),*range(33,38),*range(39,64),*range(85,91),*range(107,113)])
p=Probe();s=Probe(False)
assert p.raw(N['cp_mode'],9)==bytes(9) and p.raw(N['cp_value'],54)==bytes(54)
assert p.raw(N['cp_cc'],54)==DEFAULT_CC
# Seed all native mixer families through the actual original MIDI dispatch.
for pg in range(9):
 for knob in range(6):p.run(0x8003e8e0,[pg*6+knob,20+pg*7+knob])
native=p.native();s.uc.mem_write(CONFIG,native)
for pg in range(9):
 p.uc.mem_write(CONFIG+0x2310,bytes([pg]));s.uc.mem_write(CONFIG+0x2310,bytes([pg]))
 p.run(0x800412f8,[pg]);s.run(0x800412f8,[pg]);assert p.rings()==s.rings(),pg
 p.query(1,pg,[1]);assert p.raw(LED+2*(12+pg),2)==bytes([16,1])
 before=p.native();applies=len(p.applies);p.sent.clear()
 for knob in range(6):p.turn(knob,knob+1)
 assert p.native()==before and len(p.applies)==applies
 assert p.raw(N['cp_value']+6*pg,6)==bytes(range(1,7))
 assert [x for x in p.sent if x[1]==1]==[(bytes([191,DEFAULT_CC[pg*6+k],k+1]),1) for k in range(6)]
 p.query(1,pg,[0]);assert p.raw(LED+2*(12+pg),2)==bytes([16,0]);assert p.rings()==s.rings()
passed('all9page rings/toggles and54physical controller outputs leave mixer untouched')
# Incoming feedback while page inactive; no visible ring or native changes.
for pg in range(9):
 p.uc.mem_write(CONFIG+0x2310,bytes([pg]));p.query(1,pg,[0]);ring=p.rings();before=p.native();p.sent.clear()
 for knob in range(6):p.midi(15,DEFAULT_CC[pg*6+knob],11+knob*20)
 assert p.rings()==ring and p.native()==before and not p.sent
 p.query(1,pg,[1]);assert p.raw(N['cp_value']+6*pg,6)==bytes([11,31,51,71,91,111])
 p.query(1,pg,[0])
passed('all54inactive controller values accept feedback without echo or native changes')
# All requested information is readable in page and aggregate forms.
b=p.query(0,127);assert b[10:19]==bytes(9) and b[19:73]==bytes([15]*54) and b[73:127]==DEFAULT_CC and b[127:181]==bytes([11,31,51,71,91,111]*9)
v=p.query(3,127);assert v[10:64]==bytes([11,31,51,71,91,111]*9)
for pg in range(9):
 b=p.query(0,pg);assert b[9]==pg and b[10]==0 and b[11:17]==bytes([15]*6) and b[17:23]==DEFAULT_CC[6*pg:6*pg+6] and b[23:29]==v[10+6*pg:16+6*pg]
passed('perpage andaggregate SysEx report9modes54assignments54values')
# Persistent remap must invoke stock save once, same assignment is no-op.
pre=p.native();assert p.query(2,8,[5,14,99])[8]==0;assert len(p.saves)==1
assert p.query(2,8,[5,14,99])[8]==0 and len(p.saves)==1
store=CONFIG+0x391;record=p.raw(store,120);assert p.run(N['cp_record_valid'],[store])==1
assert struct.unpack_from('<I',record,116)[0]==zlib.crc32(record[:116])
# Native save copied the owned bytes into the stock persistent image.
assert p.raw(0x803309a0+0xfa9,120)==record
changed={i for i,(a,b) in enumerate(zip(pre,p.native())) if a!=b};assert changed and all(0x391<=i<0x409 for i in changed)
# Simulate persisted bytes passing through the actual patched stock clear call.
area=0x21030000
p.uc.mem_write(area,record+b'X'*(1023-120));p.run(N['cp_reserved_clear'],[area,0,1023]);assert p.raw(area,120)==record and p.raw(area+120,903)==bytes(903)
# First Main request after a reboot loads assignments, modes/values reset0.
p.run(N['cp_init']);assert p.raw(N['cp_value'],54)==bytes(54) and p.raw(N['cp_mode'],9)==bytes(9)
p.uc.mem_write(store,p.raw(area,120));b=p.query(0,8);assert b[16]==14 and b[22]==99 and b[10]==0 and b[23:29]==bytes(6)
assert p.raw(CONFIG,0x391)==pre[:0x391]
# Invalid/truncated/unknown record cannot survive stock sanitation.
for k in [0,4,5,7,8,62,115,119]:
 bad=bytearray(record);bad[k]^=1;p.uc.mem_write(area,bytes(bad)+b'X'*903);p.run(N['cp_reserved_clear'],[area,0,1023]);assert p.raw(area,1023)==bytes(1023)
# A correct CRC alone is insufficient: unsupported fields/duplicates are rejected.
for kind in ['channel','duplicate','version']:
 bad=bytearray(record)
 if kind=='channel':bad[8]=16
 elif kind=='duplicate':bad[9]=bad[8];bad[63]=bad[62]
 else:bad[4]=2
 struct.pack_into('<I',bad,116,zlib.crc32(bad[:116]))
 p.uc.mem_write(area,bytes(bad)+b'X'*903);p.run(N['cp_reserved_clear'],[area,0,1023]);assert p.raw(area,1023)==bytes(1023)
passed('CRC assignments survive sanitation/copy/reboot model; native state unchanged; invalid records cleared')
# Stock sanitizer's original CALL/return context, including following clears.
# Enter at call site with r7=root and matching original frame; stop immediately after.
root=0x21028000;p.uc.mem_write(root+0xfa9,record+b'X'*903)
p.run(0x8002bd82,[root+0xfa9,0,1023],end=0x8002bd86)
assert p.raw(root+0xfa9,120)==record and p.raw(root+0xfa9+120,903)==bytes(903)
passed('actual patched reserved-clear call preserves return ABI and bounded owned region')
# Page holds are independent, and AUX pair is reserved for existing stereo.
p=Probe();p.main([2,0,0,0,0]);tick=20000
for pg in range(9):
 p.uc.mem_write(CONFIG+0x2310,bytes([pg]));p.keys={pg+12:1}
 for now in range(tick,tick+1525,25):p.put(0x800e6060,now);p.run(N['cp_poll']);p.drain()
 assert p.raw(N['cp_mode']+pg,1)==b'\x01'
 for now in range(tick+1525,tick+2025,25):p.put(0x800e6060,now);p.run(N['cp_poll']);p.drain()
 assert p.raw(N['cp_mode']+pg,1)==b'\x01'
 p.keys={}
 for now in range(tick+2050,tick+2125,25):p.put(0x800e6060,now);p.run(N['cp_poll']);p.drain()
 p.keys={pg+12:1}
 for now in range(tick+2150,tick+3675,25):p.put(0x800e6060,now);p.run(N['cp_poll']);p.drain()
 assert p.raw(N['cp_mode']+pg,1)==b'\x00'
 p.keys={}
 for now in range(tick+3700,tick+3800,25):p.put(0x800e6060,now);p.run(N['cp_poll']);p.drain()
 tick+=4000
p.uc.mem_write(CONFIG+0x2310,b'\x04');p.keys={16:1,17:1}
for now in range(tick,tick+3000,25):p.put(0x800e6060,now);p.run(N['cp_poll']);p.drain()
assert p.raw(N['cp_mode'],9)==bytes(9)
passed('all9holds enter/exit once perhold and AUX1+AUX2 never toggles controller mode')
# Cross-page duplicates rejected; native overlap rejected without save.
assert p.query(2,1,[0,15,20])[8]==3
p.uc.mem_write(CONFIG+0x32d,b'\x01');assert p.query(2,1,[0,0,1])[8]==3
assert not p.saves
# Malformed/truncated schema2 never queues a request or edits config.
p.events.clear();raw=bytes([240,82,0,0,111,11,2,11,0,0,247]);before=p.native()
for length in list(range(11))+[12,13,14,15,0xffffffff]:
 p.uc.mem_write(PACKET,struct.pack('<I',length)+raw+bytes(30));assert p.run(N['cp_query'],[PACKET])==0
for slot in [9,10,128,255]:
 bad=bytearray(raw);bad[9]=slot;p.uc.mem_write(PACKET,struct.pack('<I',11)+bad);assert p.run(N['cp_query'],[PACKET])==0
assert not p.events and p.native()==before
passed('crosspage conflicts and malformed schema2 do not save or mutate')
# Command 10 through the actual Editor parser, queue and Main dispatcher.
def knobs(args=(),status=0,expected=None):
 raw=bytes([240,82,0,0,111,16,1,42,int(bool(args)),*args,247])
 p.uc.mem_write(PACKET,struct.pack('<I',len(raw))+raw)
 count=len(p.sent);p.run(0x800305c8,[PACKET]);p.drain()
 assert p.sent[count:]==[(bytes([240,82,0,0,110,16,1,42,status,*(args if expected is None else expected),247]),2)]
p=Probe();legacy=p.query(0,127);knobs(expected=(0,0))
knobs((8,27));knobs((8,27));knobs((113,1),3,(8,27));knobs((0,127),3,(8,27))
assert len(p.saves)==1 and p.query(0,127)==legacy
for session,version,token,body in [(1,1,42,[1,0,0]),(2,1,127,[0]),(2,2,42,[0]),(2,1,42,[2]),(2,1,42,[1,0])]:
 p.uc.mem_write(0x80516b60,bytes([session]))
 raw=bytes([240,82,0,0,111,16,version,token,*body,247])
 p.uc.mem_write(PACKET,struct.pack('<I',len(raw))+raw)
 assert not p.run(N['sa_query'],[PACKET]) and not p.events
knobs(expected=(8,27));assert len(p.saves)==1
record=p.raw(CONFIG+0x66d,12)
assert record[:8]==b'L6KN'+bytes([1,24,27,0]) and struct.unpack('<I',record[8:])[0]==zlib.crc32(record[:8])
persistent=0x803309a0+0xfa9
assert p.raw(persistent+732,12)==record
p.run(N['cp_reserved_clear'],[persistent,0,1023])
p.uc.mem_write(store,p.raw(persistent,1023));p.run(N['cp_init']);knobs(expected=(8,27))
bad=bytearray(record);bad[5]^=1
p.uc.mem_write(store+732,bytes(bad));p.run(N['cp_init']);knobs(expected=(0,0))
p.run(N['cp_reserved_clear'],[store,0,1023]);assert p.raw(store+732,12)==bytes(12)
knobs((112,112))
# Run the unpatched stock global initializer, including its +0x89 clear.
p.run(0x8002c2f0,[CONFIG+0x308]);assert p.raw(store,1023)==bytes(1023)
p.run(N['cp_init']);knobs(expected=(0,0))
passed('knob Editor protocol, unchanged bank reply, native save, sanitation, reboot and factory clear')

p=Probe();p.query(1,0,[1]);p.sent.clear()
for delta in [1,2,-1,127,1,-128,-1,3]:p.turn(0,delta)
assert p.sent==[(bytes([191,20,v]),1) for v in [1,3,2,127,0,3]]
knobs((8,0))
for k in range(1,61):
 p.turn(1,1);assert p.raw(N['cp_value']+1,1)==bytes([3*k//2])
p.turn(1,1);p.turn(1,-1);assert p.raw(N['cp_value']+1,1)==bytes([90])
for start,direction,end in [(126,1,127),(1,-1,0)]:
 p.midi(15,22,start);p.turn(2,direction)
 assert p.raw(N['cp_value']+2,1)==bytes([end]) and p.raw(N['remainder16']+2,1)==bytes(1)
knobs((112,0));p.turn(3,1);p.turn(3,6);assert p.raw(N['cp_value']+3,1)==bytes([40])
passed('legacy exact CCs, fractional averaging, reversal, endpoint residuals and scaled multi-count cap')
p=Probe();p.query(1,0,[1]);knobs((0,112))
def timed_turn(t,ch,want):
 p.put(0x800e6060,t);p.turn(ch,1)
 assert p.raw(N['cp_value']+ch,1)==bytes([want]),(t,ch,want)
timed_turn(0,0,1);timed_turn(10,0,9);timed_turn(25,0,17)
timed_turn(82,1,1);timed_turn(85,0,22);timed_turn(87,1,9)
timed_turn(205,0,23);timed_turn(326,0,24)
knobs((112,112));timed_turn(327,0,56)
knobs((0,0));timed_turn(328,0,57)
knobs((0,56));timed_turn(0xfffffff8,2,1);timed_turn(4,2,5);timed_turn(14,2,10)
passed('per-knob ramp, first event, fast and slow boundaries, interpolation, cap and tick wrap')
report=dict(passed=True,groups=len(results),results=results,firmware_sha256=hashlib.sha256((ROOT/'build/controller-pages/L6.BIN').read_bytes()).hexdigest(),limits=['ARM emulation; physical save/powercycle and USB still needed','DSP/RTOS fixtures; no flash erase/program emulated in reboot model'])
(ROOT/'build/controller-pages/pages-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,groups=len(results))))
