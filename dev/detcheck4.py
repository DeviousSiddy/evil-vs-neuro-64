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

# full rows 0-12 cols 0-63 of frame 0, both, so we can see the HUD
print('=== frame 0, rows 0-11, cols 30-50 ===')
for row in range(12):
    la = ''.join('#' if np.all(f1[0][row,c] > 200) else ('+' if np.any(f1[0][row,c] > 100) else '.') for c in range(30, 51))
    lb = ''.join('#' if np.all(f2[0][row,c] > 200) else ('+' if np.any(f2[0][row,c] > 100) else '.') for c in range(30, 51))
    mark = '  <== DIFF' if la != lb else ''
    print(f'{row:2d} A[{la}] B[{lb}]{mark}')
