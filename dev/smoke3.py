import sys
sys.path.insert(0, '.')
from sm64_env import SM64_ENV
print('import ok', flush=True)
env = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=128, IMG_HEIGHT=128, N_RENDER_COLUMNS=1, FRAME_SKIP=1)
print('env created', flush=True)
obs, infos = env.reset()
print('reset() ok', flush=True)
a = env.action_space('mario_0').sample()
for i in range(5):
    obs, rew, term, trunc, infos = env.step({k: a for k in env.agents})
    print('step', i, 'done; rew=', rew['mario_0'], 'term=', term['mario_0'], flush=True)
    img = obs['mario_0']
    print('  obs shape:', img.shape, 'dtype:', img.dtype, flush=True)
env.close()
print('SMOKE OK')
