"""Recompute held-out scores from the UCI UR3 CobotOps CSV and released CoreSense checkpoint."""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

def export(source, model_dir, output):
    root = Path(model_dir).resolve()
    assert hashlib.sha256((root/'weights.npz').read_bytes()).hexdigest() == 'ac3b4ec7d85b66c49238fffe4dc35a4186def37e9bf95924d6b976cf07c2c4fe'
    sys.path.insert(0,str(root))
    from ur3_monitor import score, CONFIG
    groups = defaultdict(list)
    with open(source,encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            r = {k.strip(): v.strip() or 'nan' for k,v in row.items()}
            cycle=int(float(r['cycle']))
            if cycle in CONFIG['test_cycles']:
                groups[cycle].append(r)
    assert len(groups)==36
    cols=['tool_current','all_currents','physical_multimodal']
    with open(output,'x',newline='') as handle:
        w=csv.writer(handle,lineterminator='\n')
        w.writerow(['target','cycle','row','label']+cols+[c+'_alarm' for c in cols])
        for target in ['Robot_ProtectiveStop','grip_lost']:
            for c,rows in sorted(groups.items()):
                values=[score(rows,target,k) for k in cols]
                for i,r in enumerate(rows):
                    label=r[target].lower()
                    if label=='nan':
                        continue
                    y={'true':1,'false':0,'0.0':0,'1.0':1,'0':0,'1':1}[label]
                    w.writerow([target,c,i,y]+[float(v['score'][i]) for v in values]+
                               [int(v['flag'][i]) for v in values])

if __name__=='__main__':
    export(*sys.argv[1:])
