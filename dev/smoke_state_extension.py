import sys, time
sys.path.insert(0, "/home/devioussiddy/sm64/env")
import sm64_env

env = sm64_env.SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=128, IMG_HEIGHT=128, N_RENDER_COLUMNS=1, FRAME_SKIP=1)
obs, infos = env.reset(random_moves=0)
a = env.agents[0]

# run a handful of frames so Mario actually moves and enemies become active
for i in range(30):
    obs, rew, term, trunc, infos = env.step({a: env.action_space(a).sample()})

info = infos[a]
print("=== step 30, infos for", a, "===")
print("coins        :", info["coins"])
print("action       :", hex(info["action"]))
print("level        :", info["level"])
print("enemies      :")
for e in info["enemies"]:
    print("  enemy      :", e)
print("health       :", info["health"])
print("pos          :", info["pos"])

# sanity assertions
assert isinstance(info["coins"], int) and info["coins"] >= 0, "coins bad"
assert isinstance(info["action"], int), "action bad"
lv = info["level"]
assert isinstance(lv["levelNum"], int) and isinstance(lv["areaIndex"], int) and isinstance(lv["actNum"], int), "level bad"
enemies = info["enemies"]
assert isinstance(enemies, list), "enemies bad"
print("\nPASS: extended GAME_STATE_STRUCT fields populated correctly (nearest-hostile count = %d)" % len(enemies))
