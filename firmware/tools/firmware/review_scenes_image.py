import sys,json,struct,hashlib
from pathlib import Path
r=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(r/'tools/firmware'))
import build_stereo_only as custom
from build_simple_trial import assemble
from build_deployment_probe import validate
from capture_jump_patches import BIAS,SCATTER
from scatter_codec import expand
sha=lambda b:hashlib.sha256(b).hexdigest()
o=r/'build/controller-pages';image=(o/'L6.BIN').read_bytes();stock=(r/'Reference/L6_v1.10_E/L6.BIN').read_bytes()
elf=r/'src/capture/master/stereo-only.elf'
m=json.loads((o/'manifest.json').read_text());v=json.loads((o/'scene-verification-summary.json').read_text());c=json.loads((o/'offline-tests.json').read_text());l=json.loads((o/'aux-master-tests.json').read_text())
pad=json.loads((o/'pad-controls-tests.json').read_text());pages=json.loads((o/'pages-tests.json').read_text());snap=json.loads((o/'snapshot-tests.json').read_text());trans=json.loads((o/'transition-tests.json').read_text())
settings=json.loads((o/'pad-settings-tests.json').read_text())
scenes=json.loads((o/'scene-tests.json').read_text())
notifications=json.loads((o/'notification-tests.json').read_text())
checks={}
def check(name,result):
 checks[name]=bool(result)
 if not result:raise AssertionError(name)
check('stock_is_original_L6_1_10',sha(stock)=='64f1f36b8383176b5d841911fbf3c16205139a313ee88be906f313b1a98a33fb')
check('all_image_receipts_match',sha(image)==m['firmware_sha256']==v['firmware_sha256']==c['firmware_sha256'])
check('elf_receipts_match',sha(elf.read_bytes())==m['elf_sha256']==c['elf_sha256'])
check('affected_offline_groups_passed',v['passed'] and c['passed'] and l['passed'] and c['groups']==12 and l['groups']==7)
check('new_pad_and_shared_suites_match_image',all(q['passed'] and q['firmware_sha256']==sha(image) for q in (pad,pages,snap,trans)) and pad['groups']==8 and trans['transitions']==324)
check('settings_suite_matches_image',settings['passed'] and settings['groups']==7 and settings['firmware_sha256']==sha(image))
check('scene_suite_matches_image',scenes['passed'] and scenes['groups']==9 and scenes['firmware_sha256']==sha(image))
check('notification_suite_matches_image',notifications['passed'] and notifications['groups']==6 and notifications['firmware_sha256']==sha(image))
validate(image)
check('same_length',len(image)==len(stock)==3756544)
check('unchanged_header_and_empty_BOOT_descriptor',image[:0x1fc]==stock[:0x1fc] and image[0x20:0x24]==stock[0x20:0x24])
check('valid_checksum',struct.unpack_from('>I',image,0x1fc)[0]==sum(image[0x200:])&0xffffffff)
check('unchanged_MAIN_reset_handler',image[0x614:0x618]==stock[0x614:0x618])
check('unchanged_PANEL_resources_footer',image[0x2851f8:]==stock[0x2851f8:])
t=custom.plan(elf)
check('existing_ELF_reconstructs_image_exactly',assemble(stock,t)==image)
check('MAIN_and_DSP_patch_receipts_match',t['patches']==m['patches'] and t['DSP_patches']==m['DSP_patches'])
check('25_MAIN_sites_2_unchanged_limiter_sites',len(t['patches'])==25 and len(t['DSP_patches'])==2)
check('no_recording_chain_hooks',not any(n in t['pack']['names'] for n in ('mr_admit','mr_stop','mr_play','mr_worker_step','mr_chain_toggles')))
for at in [0x8000b158,0x80006918,0x80018316]:
 check('stock_record_or_pad_site_'+hex(at),image[at-BIAS:at-BIAS+4]==stock[at-BIAS:at-BIAS+4])
# Independently decode final packaged scatter records and input bounds.
records=[struct.unpack_from('<4I',image,at-BIAS) for at in range(0x800a691c,0x800a694c,16)]
check('actual_scatter_order_DSP_code_globals',[q[1] for q in records]==[SCATTER[1],t['pack']['names']['placement_code_start'],t['pack']['jumps']['globals_start']])
s,d,n,fn=records[0];decoded,used=expand(image[s-BIAS:],n)
check('packaged_DSP_matches_test_plan',decoded==t['pack']['dsp'])
s,d,n,fn=records[1];decoded,used=expand(image[s-BIAS:],n)
check('packaged_code_matches_test_ELF',decoded==t['pack']['code'])
check('packed_inputs_outside_overwritten_destinations',s>=t['pack']['jumps']['globals_end'])
check('no_new_sample_rate_hooks',set(q['adapter'] for q in t['patches'])=={'sa_balance','sa_mono_pan','sa_reset1','sa_reset2','sa_ramp','mr_main_receive','health_parser','startup_init_hook','startup_idle_hook','cp_select','cp_ring','cp_midi_hook','cp_reserved_clear','cp_draw','am_pad','am_reset','pc_mute_led','pc_pad_led','sc_save','sc_recall','sc_led'})
report=dict(passed=True,target='Original Zoom LiveTrak L6 / stock base 1.10',firmware_sha256=sha(image),elf_sha256=sha(elf.read_bytes()),bytes=len(image),checks=checks,
 conclusion='No new blocking issue found in final offline image review; image matches its source and the planned patch set.',
 limits=['No guarantee of update acceptance or recovery','Setup SysEx uses Editor port; controller CCs use Mixer Control port; plugin unchanged'],
 sd_card_accessed=False,device_accessed=False)
(o/'final-image-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
