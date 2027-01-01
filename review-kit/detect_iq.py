"""Offline 1 Hz candidate generator for EgoOddball Video QC 0.7.
Python 3.11. Install dependencies listed in requirements-iq.txt.
Use --model-dir for a preloaded OWL-ViT snapshot. No frames are uploaded.
"""
import argparse, hashlib, json, math
from pathlib import Path
import cv2
import mediapipe as mp
import torch
from PIL import Image
from transformers import OwlViTForObjectDetection, OwlViTProcessor

REV = 'cbc355fb364588351c5d51c7f74465e8e7ec6f72'

def box(coords):
    return [round(max(0., min(1., float(n))), 6) for n in coords]

class Detector:
    def __init__(self, prompt, directory=None, near=False):
        self.near=near
        self.prompt = prompt
        self.hands = mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=2, min_detection_confidence=.5)
        src = directory or 'google/owlvit-base-patch32'
        args = dict(local_files_only=True) if directory else dict(revision=REV)
        self.proc = OwlViTProcessor.from_pretrained(src, **args)
        self.net = OwlViTForObjectDetection.from_pretrained(src, use_safetensors=True, **args).eval()
        self.model = 'local snapshot' if directory else REV
        self.weights = None
        if directory:
            with open(Path(directory)/'model.safetensors','rb') as f:
                self.weights = hashlib.file_digest(f,'sha256').hexdigest()

    @torch.inference_mode()
    def infer(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = frame.shape[:2]
        hands = []
        for hand in self.hands.process(rgb).multi_hand_landmarks or []:
            xs, ys = zip(*[(p.x,p.y) for p in hand.landmark])
            hands.append(box([min(xs),min(ys),max(xs),max(ys)]))
        x0,y0,x1,y1=0,0,w,h
        if self.near and hands:
            mx=sum(a+c for a,b,c,d in hands)*w/(2*len(hands))
            my=sum(b+d for a,b,c,d in hands)*h/(2*len(hands))
            size=round(.78*min(w,h))
            x0=max(0,min(w-size,round(mx-size/2)))
            y0=max(0,min(h-size,round(my-size/2)))
            x1,y1=x0+size,y0+size
        image = Image.fromarray(rgb[y0:y1,x0:x1])
        batch = self.proc(text=[[self.prompt]], images=image, return_tensors='pt')
        raw = self.net(**batch)
        result = self.proc.image_processor.post_process_object_detection(
            outputs=raw, target_sizes=torch.tensor([[y1-y0,x1-x0]]), threshold=.10)[0]
        obj = None
        if len(result['scores']):
            j = result['scores'].argmax()
            coords = (result['boxes'][j]+torch.tensor([x0,y0,x0,y0])) / torch.tensor([w,h,w,h])
            obj = dict(box=box(coords),score=float(result['scores'][j]))
        return dict(hands=hands, target=obj)

def scan(det, path):
    if path.stat().st_size > 60000000:
        raise ValueError('Use clips up to 60 MB')
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
        raise ValueError('Unreadable video')
    frames = []
    i = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if i/fps >= 300:
                raise ValueError('Use clips up to 5 minutes')
            if i == round(len(frames)*fps):
                frames.append(dict(t=len(frames), **det.infer(frame)))
            i += 1
    finally:
        cap.release()
    if fps < 1 or not frames:
        raise ValueError('Use constant frame rate clips of at least 1 fps')
    with path.open('rb') as f:
        return dict(name=path.name, sha256=hashlib.file_digest(f,'sha256').hexdigest(), duration=i/fps, frames=frames)

def main():
    ap = argparse.ArgumentParser(description='Screen human-hand and named-object presence. Use constant-rate RGB clips.')
    ap.add_argument('--target',required=True)
    ap.add_argument('--model-dir')
    ap.add_argument('--near-hands',action='store_true',help='Search near detected hands, full frame otherwise')
    ap.add_argument('--out',default='candidates.json')
    ap.add_argument('clips',nargs='+',type=Path)
    opts = ap.parse_args()
    if not opts.target.strip() or len(opts.target)>120 or len(opts.clips)>8:
        ap.error('Supply a short object phrase and 1–8 videos')
    torch.set_num_threads(4)
    detector=Detector(opts.target,opts.model_dir,opts.near_hands)
    report=dict(version='iq-candidates-0.7', target=opts.target, nearHands=opts.near_hands, model=detector.model, weights=detector.weights,
                hands='MediaPipe '+mp.__version__, handThreshold=.5, objectThreshold=.10, sampleHz=1,
                clips=[scan(detector,p) for p in opts.clips])
    with open(opts.out,'x',encoding='utf-8') as file:
        json.dump(report,file,allow_nan=False,indent=2)
if __name__=='__main__':
    main()
