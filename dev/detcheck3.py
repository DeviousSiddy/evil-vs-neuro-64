import sys
sys.path.insert(0, '.')
import numpy as np
from sm64_env import SM64_ENV

env_seed = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
actions = [env_seed.action_space('mario_0').sample() for _ in range(10)]
env_seed.close()

def run(tag):
    env = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
    obs, infos = env.reset()
    frames = []
    for a in actions:
        obs, rew, term, trunc, infos = env.step({'mario_0': a})
        frames.append(obs['mario_0'].copy())
    env.close()
    return frames

f1 = run('A')
f2 = run('B')

for i, (x, y) in enumerate(zip(f1, f2)):
    diff = np.where(x != y)
    if len(diff[0]) > 0:
        print('frame', i)
        ys, xs = diff[0], diff[1]
        for yy, xx in zip(ys[:6], xs[:6]):
            print(f'  px({yy},{xx}) A={x[yy,xx].tolist()} B={y[yy,xx].tolist()}')
        break
