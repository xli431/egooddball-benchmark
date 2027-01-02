"""Optional policy generation from a pinned local LeRobot ACT source file and weights."""
import os
import sys
import hashlib
import json
from pathlib import Path
os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', PYGAME_HIDE_SUPPORT_PROMPT='1')
import numpy as np
import gymnasium as gym
import gym_pusht
from types import SimpleNamespace as NS
from safetensors.torch import load_file
from collections.abc import Callable
OBS_IMAGES='observation.images'
OBS_STATE='observation.state'
ACTION='action'
OBS_ENV_STATE='observation.environment_state'
ACTConfig=NS
def check(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'Unexpected revision: {path}')
source=Path('upstream.txt')
check(source,'69301fff11cbb8f4ba7bfe473a55ba488c3d2f89c25ecdfe512347a93b4ad04f')
# Use the model definitions from the verified LeRobot 0.4.3 Apache-2.0 file.
# Tony Z. Zhao and The HuggingFace Inc. team, 2024. Local configuration replaces policy wrappers.
src=source.read_text()
exec(src[src.index('import math'):src.index('from lerobot.policies.act.configuration_act')]+src[src.index('class ACT(nn.Module)'):])
torch.set_num_threads(2)
def setup():
 a=Path('act')
 for line in Path(__file__).with_name('act.sha256').read_text().splitlines():
  digest,name=line.split()
  check(Path(name),digest)
 cfg=NS(**json.load(open(a/'config.json')))
 cfg.robot_state_feature=NS(shape=[2]);cfg.action_feature=NS(shape=[2]);cfg.image_features={'observation.image':1};cfg.env_state_feature=None
 cfg.pretrained_backbone_weights=None
 model=ACT(cfg)
 print(model.load_state_dict({k.removeprefix('model.'):v for k,v in load_file(a/'model.safetensors').items()},strict=True),flush=True)
 model.eval()
 pre=load_file(next(a.glob('*pre*.safetensors')))
 post=load_file(next(a.glob('*post*.safetensors')))
 def normalize(x,k):
  return (x-pre[k+'.mean'])/(pre[k+'.std']+1e-8)
 @torch.inference_mode()
 def act(ob):
  x=torch.tensor(ob['pixels'],dtype=torch.float32).permute(2,0,1)/255
  s=torch.tensor(ob['agent_pos'],dtype=torch.float32)
  out=model({OBS_IMAGES:[normalize(x,'observation.image')[None]],OBS_STATE:normalize(s,OBS_STATE)[None]})[0][0]
  y=(out*post['action.std']+post['action.mean']).numpy()
  assert y.shape==(100,2) and np.isfinite(y).all()
  return y
 return act
def envmake():return gym.make('gym_pusht/PushT-v0',obs_type='pixels_agent_pos',render_mode='rgb_array')
