import sys
sys.path.insert(0, '.')
from sm64_env import SM64_ENV
print('import ok')
env = SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=128, IMG_HEIGHT=128, N_RENDER_COLUMNS=1, FRAME_SKIP=1)
print('env created')
env.reset()
obs, rew, term, trunc, info = env.last()
print('last() ok; term=', term)
a = env.action_space('mario_0').sample()
for i in range(5):
    env.step({k: a for k in env.agents})
    print('step', i, 'done')
env.close()
print('SMOKE OK')
