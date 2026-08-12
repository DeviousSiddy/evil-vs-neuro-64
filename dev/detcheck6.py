import sys
sys.path.insert(0, '.')
import numpy as np
from sm64_env import SM64_ENV

env_seed = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
actions = [env_seed.action_space('mario_0').sample() for _ in range(10)]
env_seed.close()

def run(env):
    obs, infos = env.reset(random_moves=0)
    frames = []
    for a in actions:
        obs, rew, term, trunc, infos = env.step({'mario_0': a})
        frames.append(obs['mario_0'].copy())
    return frames

env = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=64, IMG_HEIGHT=64, N_RENDER_COLUMNS=1, FRAME_SKIP=4)
e1 = run(env)
e2 = run(env)
env.close()

same = all(np.array_equal(x, y) for x, y in zip(e1, e2))
print('clean-reset, same process, identical pixels:', same)
