#!/usr/bin/env python3
"""Emulate the actual stereo-only ELF and packaged startup; no device access."""
import sys,json,struct,hashlib,random
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'tools/firmware'),str(Path(__file__).resolve().parents[2]/'tools/device')]
import build_stereo_only as custom
import build_master_ref,plan_master_ref
build_master_ref.build=custom.build
plan_master_ref.plan=custom.plan
import verify_stereo_aux_hooks as hooks
from verify_stereo_aux import Rig
from unicorn import UC_HOOK_CODE
from unicorn import arm_const as A
from build_simple_trial import assemble
from verify_pad_protocol import ROOT,IMAGE,BIAS
from build_deployment_probe import digest

T=hooks.PLAN;P=T['pack'];N=P['names'];MODE=hooks.MODE
OUT=ROOT/'build/controller-pages';OUT.mkdir(parents=True,exist_ok=True)
(OUT/'offline-tests.json').unlink(missing_ok=True)
results=[]
def passed(name,**kw):results.append(dict(name=name,passed=True,**kw))
def word(p,a):return struct.unpack('<I',p.raw(a,4))[0]
def put(p,a,n):p.uc.mem_write(a,struct.pack('<I',n))
def stub(p,at,value=0,callback=None):
    def call(u,a,s,x):
        if callback:callback(u)
        u.reg_write(A.UC_ARM_REG_R0,value);u.reg_write(A.UC_ARM_REG_PC,u.reg_read(A.UC_ARM_REG_LR))
    p.uc.hook_add(UC_HOOK_CODE,call,begin=at,end=at)

def fresh():
    p=hooks.Probe(True,stereo=False);events=[];saves=[];replies=[]
    stub(p,0x80078010,1);stub(p,0x80077a98,1)
    stub(p,0x80006b48,callback=lambda u:saves.append(1))
    stub(p,0x80020a40)
    def post(u):events.append([u.reg_read(reg) for reg in (A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2)])
    stub(p,0x80021050,callback=post)
    def send(u):
        a,n,route=[u.reg_read(reg) for reg in (A.UC_ARM_REG_R0,A.UC_ARM_REG_R1,A.UC_ARM_REG_R2)]
        replies.append((p.raw(a,n),route))
    stub(p,0x80031b70,callback=send)
    p.uc.mem_write(0x80516b60,b'\x02')
    return p,events,saves,replies

# Exercise stock paths with this ELF, not upstream's combined build.
for name,fn in [('stock coefficient call paths',hooks.stock_facts),('768 sample ramp machinery',hooks.ramp_machinery),
                ('stereo setters and resets',hooks.prototype),('master rows unchanged',hooks.master_unchanged),
                ('physical hold switch, mono restoration, save request, busy refusal',hooks.switch)]:
    passed(name,details=fn())

p,events,saves,replies=fresh();packet=0x21020000;main=packet+0x100
request=lambda token,op:bytes([0xf0,0x52,0,0,0x6f,9,1,token,op,0xf7])
def parse(raw,n=None):
    p.uc.mem_write(packet,struct.pack('<I',len(raw) if n is None else n)+raw+bytes(32))
    return p.run(N['sa_query'],[packet])
def drain():
    while events:
        e=events.pop(0);p.uc.mem_write(main,struct.pack('<5I',*e,0,0));p.run(N['mr_main_receive'],[main])
def reply(token,status,mode):return bytes([0xf0,0x52,0,0,0x6e,9,1,token,status,mode,0xf7])
for token,op,mode in [(1,2,0),(2,1,1),(3,1,1),(4,2,1),(5,0,0),(6,0,0)]:
    assert parse(request(token,op))==1
    # Mutation deferred to Main; parser has no flash/mixer side effect.
    before=len(saves);drain();assert replies[-1]==(reply(token,0,mode),2)
assert len(saves)==2
passed('explicit MIDI Set/Query, deferred Main mutation and duplicate idempotence',save_requests=len(saves))

for address in (hooks.RECORDING,hooks.RECORDER_BUSY):
    put(p,address,1);assert parse(request(10,1))==1;drain();assert replies[-1][0]==reply(10,1,0)
    assert parse(request(11,2))==1;drain();assert replies[-1][0]==reply(11,0,0)
    # Already mono remains a no-op even while recording.
    assert parse(request(12,0))==1;drain();assert replies[-1][0]==reply(12,0,0);put(p,address,0)
assert len(saves)==2
put(p,N['mr_state'],0)
assert parse(request(13,1))==1;drain();assert replies[-1][0]==reply(13,2,0)
assert parse(request(14,2))==1;drain();assert replies[-1][0]==reply(14,2,0)
put(p,N['mr_state'],hooks.STATE)
passed('busy mutation refusal, query while busy and unavailable-worker reply')

valid=request(20,1);baseline=(len(saves),len(replies),len(events),p.raw(MODE,2))
# Every truncated length, too long and corrupt framing/op/version/token.
for length in list(range(10))+[11,100,0xffffffff]:assert parse(valid,n=length)==0
for i in range(10):
    for v in [0,1,2,3,9,126,127,128,247,255]:
        raw=bytearray(valid);raw[i]=v
        good=(raw[:7]==valid[:7] and raw[7]<127 and raw[8]<=2 and raw[9]==247)
        if not good:assert parse(raw)==0,(i,v)
for session in [0,1,3,255]:
    p.uc.mem_write(0x80516b60,bytes([session]));assert parse(valid)==0
p.uc.mem_write(0x80516b60,b'\x02')
assert baseline==(len(saves),len(replies),len(events),p.raw(MODE,2))
# Disconnect after parse: queued message must not mutate hardware outside session.
assert parse(valid)==1;p.uc.mem_write(0x80516b60,b'\x00');drain();assert len(saves)==2
p.uc.mem_write(0x80516b60,b'\x02')
# Two requests copied before parser storage is overwritten.
assert parse(request(21,1))==1;assert parse(request(22,0))==1
p.uc.mem_write(packet,b'X'*40);drain()
assert replies[-2:]==[(reply(21,0,1),2),(reply(22,0,0),2)] and len(saves)==4
# Real-time bytes in reassembled frame are rejected; assembler removes valid MIDI real-time separately.
for i in range(10):
    malformed=valid[:i]+b'\xf8'+valid[i:];assert parse(malformed)==0
passed('malformed lengths/framing, session gate, copied queue values and ordered requests')

# An on-board toggle reports state, but does not echo incoming MIDI requests.
count=len(replies);p.run(N['sa_toggle']);assert replies[-1]==(reply(127,4,1),2) and len(replies)==count+1
p.uc.mem_write(0x80516b60,b'\x00');p.run(N['sa_toggle']);assert len(replies)==count+1
passed('on-board notification only during Editor session')

# Patched parser adapter: valid commands consumed; stock commands and unknown
# messages follow the original path with identical queued events and registers.
from verify_pad_protocol import Machine,request as pad_request,assignment
from unicorn.arm_const import UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11
saved=(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11)
def machine(patched):
    m=Machine()
    m.hooks[0x80078010]=lambda args:1
    m.hooks[0x80077a98]=lambda args:1
    m.uc.mem_map(0x20220000,0x10000)
    m.uc.mem_write(0x20220000,IMAGE[0x800aac08-BIAS:0x800aac08-BIAS+0xd6e4])
    if patched:
        m.uc.mem_write(N['placement_code_start'],P['code'])
        m.uc.mem_write(P['jumps']['globals_start'],bytes(T['globals_bytes']))
        q=next(q for q in T['patches'] if q['adapter']=='health_parser')
        m.uc.mem_write(q['site'],bytes.fromhex(q['patch']))
    for i,reg in enumerate(saved):m.uc.reg_write(reg,0xabc000+i)
    return m
for session in range(4):
    for raw in [bytes([0xf0,0x52,0,0,0x31,0xb,0xf7]),pad_request(0,0),pad_request(1,3,130),
                *(bytes([0xf0,0x52,0,0,0x31,sub,value,0xf7]) for sub in (0x1b,0x1c) for value in (0,1)),
                pad_request(2,1),assignment(0,0,'TEST.WAV'),bytes([0xf0,0x52,0,0,0x70,0xf7]),request(3,3)]:
        a,b=machine(False),machine(True)
        try: assert a.parse(raw,session)==b.parse(raw,session)
        except Exception as exc: raise RuntimeError((session,raw.hex(),hex(a.uc.reg_read(A.UC_ARM_REG_PC)),hex(b.uc.reg_read(A.UC_ARM_REG_PC)))) from exc
        assert a.uc.mem_read(0x80516b60,1)==b.uc.mem_read(0x80516b60,1)
        assert tuple(a.uc.reg_read(reg) for reg in saved)==tuple(b.uc.reg_read(reg) for reg in saved)
q,ev,_,_=fresh()
hp=next(q for q in T['patches'] if q['adapter']=='health_parser')
q.uc.mem_write(hp['site'],bytes.fromhex(hp['patch']))
q.uc.mem_write(packet,struct.pack('<I',10)+request(35,1))
for i,reg in enumerate(saved):q.uc.reg_write(reg,0xabc000+i)
q.run(0x800305c8,[packet]);assert ev==[[3,0x4c36534d,0x123]]
assert tuple(q.uc.reg_read(reg) for reg in saved)==tuple(0xabc000+i for i in range(len(saved)))
passed('actual parser adapter preserves stock commands, session changes and callee-saved registers')

# Startup failure is stock mono; publication follows successful task creation.
for first,created,handle,expected in [(1,1,123,2),(0,0,123,3),(0,1,0,3),(0,1,123,4)]:
    q,_,_,_=fresh();put(q,N['mr_state'],0);calls=[]
    def create(u):
        sp=u.reg_read(A.UC_ARM_REG_SP);ptr=word(q,sp+4)
        put(q,ptr,handle);calls.append((u.reg_read(A.UC_ARM_REG_R2),word(q,sp)))
    stub(q,0x80078320,created,create)
    q.run(N['startup_observe'],[0,first]);q.run(N['startup_register'])
    assert word(q,N['mr_startup_status'])==expected
    assert bool(word(q,N['mr_state']))==(expected==4)
    q.run(N['startup_register']);assert len(calls)==(first==0)
    if calls:assert calls==[(2048,1)]
passed('startup failure fallback, task stack/priority and one-time publication')

# Full package and original startup/scatter unpacking.
data=assemble(IMAGE,T);assert data[:0x1fc]==IMAGE[:0x1fc] and data[0x2851f8:]==IMAGE[0x2851f8:]
assert data[0x614:0x618]==IMAGE[0x614:0x618] and len(data)==len(IMAGE)
assert struct.unpack_from('>I',data,0x1fc)[0]==sum(data[0x200:])&0xffffffff
for at,length in [(0x8000b498,4),(0x800069a8,4),(0x800186c6,4)]:assert data[at-BIAS:at-BIAS+length]==IMAGE[at-BIAS:at-BIAS+length]
assert len(T['patches'])==25 and len(T['DSP_patches'])==2
for n in ['mr_admit','mr_stop','mr_play','mr_worker_step','mr_chain_toggles']:assert n not in N
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS
from capture_jump_patches import SCATTER
from plan_capture_packing import DECOMPRESS,ZERO
from scatter_codec import expand
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS);u.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_M7)
for a,n in ((0x80000000,0x1000000),(0x20000000,0x40000),(0x21000000,0x40000),(0x10000000,0x10000)):u.mem_map(a,n)
for a,n in ((0,0x1000),(0x81000000,0x1000000),(0x20210000,0x20000),(0xe000e000,0x1000)):u.mem_map(a,n)
u.mem_write(0x80001000,data[0x200:0xb74ec]);seen=[]
h=u.hook_add(UC_HOOK_CODE,lambda u,a,n,x:seen.append(a) or u.emu_stop(),begin=0x80069120,end=0x80069120)
u.emu_start(0x80001401,0x80069122,count=100000000);u.hook_del(h);assert seen==[0x80069120]
assert bytes(u.mem_read(N['placement_code_start'],len(P['code'])))==P['code']
assert bytes(u.mem_read(P['jumps']['globals_start'],T['globals_bytes']))==bytes(T['globals_bytes'])
for at in range(0x800a7fc0,0x800a8040,16):
    s,d,n,helper=struct.unpack_from('<4I',IMAGE,at-BIAS)
    expected=P['dsp'] if d==SCATTER[1] else bytes(n) if helper==ZERO else expand(IMAGE[s-BIAS:],n)[0] if helper==DECOMPRESS else IMAGE[s-BIAS:s-BIAS+n]
    assert bytes(u.mem_read(d,n))==expected,(hex(d),n)
passed('package bounds, unchanged recorder/pad hooks and original startup decompression',sha256=digest(data))

report=dict(passed=True,groups=len(results),results=results,elf_sha256=T['elf_sha256'],firmware_sha256=digest(data),
    limitations=['Main queue, flash save, task creation and MIDI send intercepted in control tests',
    'USB/DIN transport, real audio, reboot persistence and recovery not verified',
    'Only dedicated Editor-port protocol; no ordinary CC protocol or sound-pad remapping'])
(OUT/'offline-tests.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(passed=True,groups=len(results),firmware_sha256=digest(data))))
