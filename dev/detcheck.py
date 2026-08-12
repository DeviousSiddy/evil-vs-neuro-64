import sys
sys.path.insert(0, '.')
import numpy as np
from sm64_env import SM64_ENV

env_seed = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
actions = [env_seed.action_space('mario_0').sample() for _ in range(30)]
env_seed.close()

def run(tag):
    env = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
    obs, infos = env.reset()
    acts = []
    for a in actions:
        obs, rew, term, trunc, infos = env.step({'mario_0': a})
        st = infos['mario_0']
        img = obs['mario_0']
        acts.append((int(a), st['pos'], st['vel'], st['heightAboveGround'], st['health'], st['died'], int(img.sum())))
    env.close()
    return acts

a1 = run('A')
a2 = run('B')

same = all(x == y for x, y in zip(a1, a2))
print('trajectories identical:', same)
if not same:
    for i, (x, y) in enumerate(zip(a1, a2)):
        if x != y:
            print('first diff at step', i)
            print('  A:', x)
            print('  B:', y)
            break
else:
    print('A sample:', a1[0])
