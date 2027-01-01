"""Build local, self-contained review packets for short, integer-FPS CFR MP4 clips."""
import argparse, json, base64, hashlib, random
from pathlib import Path
import cv2

def digest(x):
    return hashlib.sha256(x).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--task',required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('clips',nargs='+',type=Path)
    args=p.parse_args()
    if sum(f.stat().st_size for f in args.clips)>80000000 or not args.task.strip():
        p.error('Provide a task and at most 80 MB per packet')
    media={}
    for f in args.clips:
        raw=f.read_bytes()
        key=digest(raw)
        if key in media: p.error('Duplicate clip')
        cap=cv2.VideoCapture(str(f))
        rate=cap.get(cv2.CAP_PROP_FPS)
        if rate<1 or not rate.is_integer(): p.error('Use integer FPS')
        stills=[]
        i=0
        while True:
            ok,frame=cap.read()
            if not ok: break
            if i%rate==0:
                ok,jpg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,97])
                assert ok
                stills.append(base64.b64encode(jpg).decode())
            i+=1
        if not i or i%rate or i!=round(cap.get(cv2.CAP_PROP_FRAME_COUNT)):
            p.error('Need fully decodable whole seconds')
        cap.release()
        media[key]=dict(video=base64.b64encode(raw).decode(),frames=stills)
    manifest=dict(protocol='TQ-0.8-dev1',task=args.task,clips={k:len(v['frames']) for k,v in media.items()})
    template=Path(__file__).with_name('review.html').read_text()
    manifest['template']=digest(template.encode())
    manifest['id']=digest(json.dumps(manifest,sort_keys=True).encode())
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    for r in 'AB':
        keys=list(media)
        random.Random(8051+ord(r)).shuffle(keys)
        payload=json.dumps(dict(manifest=manifest,reviewer=r,keys=keys,media=media)).replace('<',r'\u003c')
        (args.out/f'Review-{r}.html').write_text(template.replace('/*PACKET*/null',payload))
if __name__=='__main__': main()
