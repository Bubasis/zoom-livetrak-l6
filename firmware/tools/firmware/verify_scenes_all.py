#!/usr/bin/env python3
"""Sequential local build/tests. Does not import device access libraries."""
import os,subprocess,sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/controller-pages';OUT.mkdir(parents=True,exist_ok=True)
ENV=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/p) for p in ('tools/firmware','tools/device')))
summary=OUT/'scene-verification-summary.json'
summary.write_text(json.dumps(dict(passed=False,status='running'))+'\n')
steps=['tools/firmware/build_stereo_only.py','tests/emulation/verify_scenes.py','tests/emulation/verify_notifications.py','tests/emulation/verify_pad_settings.py','tests/emulation/verify_pad_controls.py','tests/emulation/verify_aux_master.py','tests/emulation/verify_stereo_only.py',
       'tests/emulation/verify_mixer_snapshot.py','tests/emulation/verify_controller_pages.py','tests/emulation/verify_page_transition.py']
for step in steps:
    run=subprocess.run([sys.executable,str(ROOT/step)],cwd=ROOT,env=ENV,capture_output=True,text=True)
    (OUT/(Path(step).stem+'.log')).write_text(run.stdout+run.stderr)
    print(run.stdout,end='',flush=True)
    if run.returncode:
        summary.write_text(json.dumps(dict(passed=False,failed_step=step,returncode=run.returncode))+'\n')
        print(run.stderr,file=sys.stderr);raise SystemExit(run.returncode)
notifications=json.loads((OUT/'notification-tests.json').read_text())
scene=json.loads((OUT/'scene-tests.json').read_text())
settings=json.loads((OUT/'pad-settings-tests.json').read_text())
pad=json.loads((OUT/'pad-controls-tests.json').read_text())
aux=json.loads((OUT/'aux-master-tests.json').read_text())
transitions=json.loads((OUT/'transition-tests.json').read_text())
controller=json.loads((OUT/'pages-tests.json').read_text())
control=json.loads((OUT/'offline-tests.json').read_text())
snapshot=json.loads((OUT/'snapshot-tests.json').read_text())
manifest=json.loads((OUT/'manifest.json').read_text())
sha=hashlib.sha256((OUT/'L6.BIN').read_bytes()).hexdigest()
assert notifications['passed'] and notifications['firmware_sha256']==sha and scene['passed'] and scene['firmware_sha256']==sha and settings['passed'] and settings['firmware_sha256']==sha and pad['passed'] and aux['passed'] and pad['firmware_sha256']==sha==aux['firmware_sha256'] and transitions['passed'] and transitions['firmware_sha256']==sha and snapshot['passed'] and snapshot['firmware_sha256']==sha and control['passed'] and controller['passed'] and controller['firmware_sha256']==sha and sha==control['firmware_sha256']==manifest['firmware_sha256']
result=dict(passed=True,firmware_sha256=sha,notification_groups=notifications['groups'],scene_groups=scene['groups'],settings_groups=settings['groups'],pad_groups=pad['groups'],aux_groups=aux['groups'],control_groups=control['groups'],snapshot_groups=snapshot['groups'],controller_groups=controller['groups'],transition_cases=transitions['transitions'],
  hardware_accessed=False,hardware_qualified=False)
summary.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
