#!/usr/bin/env python3
"""Builds the firmware image from source and the stock L6 v1.20 image. Never accesses a device."""
import json,subprocess,sys,os
from pathlib import Path
from build_deployment_probe import ROOT,SOURCE,STOCK_SHA,digest,validate
from capture_jump_patches import symbols
from capture_source_reuse_layout import CODE_INTERVAL
from plan_capture_hooks import make_patch
from plan_capture_startup import SPECS,make_patch as startup_patch
from plan_capture_transitions import RECEIVERS,receive_patch
from plan_master_ref import STEREO_SPECS,LINK_SPECS,link_patch
from plan_simple_capture import QUERY_SPEC,reuse_packing,interior_branches
from plan_capture_packing import report as packing_report
from build_simple_trial import assemble

def build(**ignored):
    out=ROOT/'src/capture/master/stereo-only.elf'
    env=dict(os.environ)
    env.setdefault('ZIG_LOCAL_CACHE_DIR',str(ROOT/'.zig-cache/local'))
    env.setdefault('ZIG_GLOBAL_CACHE_DIR',str(ROOT/'.zig-cache/global'))
    subprocess.run([sys.executable,'-m','ziglang','cc','-target','thumb-freestanding-eabihf',
      '-mcpu=cortex_m7+fp_armv8d16sp','-mfpu=fpv5-d16','-mfloat-abi=hard','-Os','-g',
      '-ffreestanding','-fno-builtin','-fno-stack-protector','-nostdlib','-Wall','-Wextra','-Werror',
      '-ffunction-sections','-fdata-sections','-DAUX_LINK','-DHEALTH_QUERY_CALLBACK=sa_query',
      '-Wl,-T,tests/fixtures/capture_source_reuse.ld','-Wl,-e,mr_worker_entry','-Wl,--gc-sections','-Wl,-u,health_parser',
      'src/capture/master/scenes.c','src/capture/master/scenes.S','src/capture/master/pad_controls.c','src/capture/master/pad_controls.S','src/capture/master/aux_master.c','src/capture/master/high_controller.c','src/capture/master/high_controller.S','src/capture/master/stereo_service.c','src/capture/master/mixer_state.c','src/capture/master/stereo_hooks.S',
      'src/capture/master/stereo_aux.c','src/capture/master/panel.c',
      'src/diagnostics/health_hooks.S','-o',str(out)],cwd=ROOT,env=env,check=True)
    return out

def plan(elf=None,**ignored):
    elf=elf or build();stock=SOURCE.read_bytes();assert digest(stock)==STOCK_SHA;validate(stock)
    n=symbols(elf);dsp=[link_patch(stock,s,n[s['adapter']]) for s in LINK_SPECS]
    p=reuse_packing(elf,dsp=False,dsp_patches=dsp);p['names']=n;at=dict(code_interval=CODE_INTERVAL)
    patches=[startup_patch(stock,s,n[s['adapter']],**at) for s in SPECS]
    query=dict(QUERY_SPEC,purpose='stereo control protocol on the dedicated Editor parser')
    patches.append(make_patch(stock,query,n['health_parser'],**at))
    patches += [make_patch(stock,s,n[s['adapter']],**at) for s in STEREO_SPECS]
    patches += [receive_patch(stock,site,old,n['mr_main_receive'],adapter='mr_main_receive',**at) for site,old in RECEIVERS]
    controller_specs=[dict(site=0x8003ebf0,original="70b50446",adapter="sc_save",resume=0x8003ebf4,purpose="scene extension or LED policy"),dict(site=0x8003e7d8,original="b0b50446",adapter="sc_recall",resume=0x8003e7dc,purpose="scene extension or LED policy"),dict(site=0x80007da8,original="f0b581b0",adapter="sc_led",resume=0x80007dac,purpose="scene extension or LED policy"),dict(site=0x80007ad0,original="70b543f64006",adapter="pc_mute_led",resume=0x80007ad6,purpose="AUX house mute indication"),dict(site=0x80007d20,original="f0b581b0",adapter="pc_pad_led",resume=0x80007d24,purpose="custom or native pad indications"),dict(site=0x80002be8,original='0af0eabf',adapter='am_reset',resume=0x80002bec,purpose='retain AUX attenuation after native full reset'),dict(site=0x80002b98,original='0af0eabf',adapter='am_pad',resume=0x80002b9c,purpose='SOUND PAD pot to stereo AUX master'),dict(site=0x800412f8,original='082888bf7047',adapter='cp_draw',resume=0x800412fe,purpose='destination-page context during native full redraw'),dict(site=0x8002bd82,original='d5f704fd',adapter='cp_reserved_clear',resume=0x8002bd86,purpose='preserve valid assignment record during stock reserved clear'),dict(site=0x80007748,original='2de9f041',adapter='cp_ring',resume=0x8000774c,purpose='controller ring routing'),
      dict(site=0x80007668,original='082888bf',adapter='cp_select',resume=0x8000766c,purpose='HIGH controller mode LED'),
      dict(site=0x8002f868,original='f0b581b0',adapter='cp_midi_hook',resume=0x8002f86c,purpose='independent controller MIDI reception')]
    patches += [receive_patch(stock,s['site'],s['original'],n[s['adapter']],adapter=s['adapter'],original_callee=0x8000178e,**at) if s['adapter']=='cp_reserved_clear' else make_patch(stock,s,n[s['adapter']],**at) for s in controller_specs]
    patches.sort(key=lambda s:s['site'])
    assert not any(a['site']+len(bytes.fromhex(a['patch']))>b['site'] for a,b in zip(patches,patches[1:]))
    assert not interior_branches(stock,patches+dsp)
    forbidden={'mr_admit','mr_stop','mr_play','mr_worker_step','mr_chain_toggles','mq_flash_reads'}
    assert not forbidden.intersection(n)
    return dict(pack=p,patches=patches,DSP_patches=dsp,packing=packing_report(p),
      elf_sha256=digest(elf.read_bytes()),code_bytes=len(p['code']),globals_bytes=p['jumps']['globals_end']-p['jumps']['globals_start'])

def main():
    elf=build();t=plan(elf);data=assemble(SOURCE.read_bytes(),t)
    out=ROOT/'build/controller-pages';out.mkdir(parents=True,exist_ok=True)
    (out/'L6.BIN').write_bytes(data)
    report={k:v for k,v in t.items() if k!='pack'}
    report.update(status='release build',stock_sha256=STOCK_SHA,
      firmware_sha256=digest(data),elf_sha256=digest(elf.read_bytes()),
      upstream_commit='e2123354a52ff43e90cb2b4aeabec755cf4c1971',
      features=['scene recall and AUX Mute notifications','controller selection preserving mixer view','stereo AUX','linked AUX limiters','AUX1+AUX2 hold','Editor MIDI set/query','read-only 66-control mixer snapshot','nine controller pages and persistent remote assignments','SOUND PAD AUX master in custom mode, both mono and stereo','four physical pad controls with native fallback and persistent mode','held effect and MIDI settings layer','confirmed reset preserving native Sound Pads','persistent stereo AUX selected-page indication','extended scenes with physical two-press recall and modifier erase','AUX stereo brightness and controller blinking','AUX pre/post opposite ring endpoints'],
      excluded=['recording chain','history files','pad anchors','sample-rate changes'],
      )
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'SHA256SUMS').write_text(digest(data)+'  L6.BIN\n')
    print(json.dumps({k:report[k] for k in ('status','firmware_sha256','code_bytes','globals_bytes')}))
if __name__=='__main__':main()
