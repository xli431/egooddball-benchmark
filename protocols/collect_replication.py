"""Collect a new ACT / PushT simulation audit. Adapter supplies a policy and a gym factory."""
import csv
import numpy as np


def collect(policy, make, out):
    env = make()
    try:
        with open(out, 'x', newline='') as handle:
            w = csv.writer(handle, lineterminator='\n')
            w.writerow(['seed','split','length','failure','samples'])
            for seed in range(714000,715024):
                obs, _ = env.reset(seed=seed)
                samples = []
                for t in range(150):
                    if t % 10 == 0:
                        chunk = policy(obs)
                        pos = obs['agent_pos']
                        delta = np.linalg.norm(chunk[0] - pos)
                        motion = np.linalg.norm(chunk[9] - chunk[0])
                        assert np.isfinite([delta,motion]).all()
                        samples.append(f'{round(float(delta)*10)}:{round(float(motion)*10)}')
                    obs, _, done, trunc, info = env.step(np.clip(chunk[t%10], 0, 512))
                    if done or trunc:
                        break
                w.writerow([seed, 'CAL' if seed < 714384 else 'TEST', t+1,
                            int(not info['is_success']), ' '.join(samples)])
                handle.flush()
    finally:
        env.close()


if __name__ == '__main__':
    from runtime import setup, envmake
    import sys
    collect(setup(), envmake, sys.argv[1])
