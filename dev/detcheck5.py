import sys
sys.path.insert(0, '.')
import numpy as np
from sm64_env import SM64_ENV

env_seed = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
actions = [env_seed.action_space('mario_0').sample() for _ in range(10)]
env_seed.close()

# same process, two sequential episodes with identical actions
def run(env):
    obs, infos = env.reset()
    frames = []
    for a in actions:
        obs, rew, term, trunc, infos = env.step({'mario_0': a})
        frames.append(obs['mario_0'].copy())
    return frames

env = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
e1 = run(env)
e2 = run(env)
env.close()

for i, (x, y) in enumerate(zip(e1, e2)):
    if np.any(x != y):
        d = np.where(x != y)
        print('same-process diff at frame', i, 'num px:', len(d[0]))
        break
else:
    print('same-process: ALL FRAMES IDENTICAL')
