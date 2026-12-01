# A Little Cup of Courage

[![make.fun · u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/cryoras/makefun-tiny-robot-coffee/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/cryoras/makefun-tiny-robot-coffee/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

A tiny cream enamel robot hugs a terracotta latte with both hands. Sparkling eyes,
rosy cheeks, a brick-red scarf and heart-shaped steam give it a cozy morning mood.
Original artwork for the [Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f).

Run `python3 main.py` with Python and Pillow available. It creates `/output` if
needed and writes exactly one RGB PNG, `/output/entry.png`, at 1024 × 1024.
All shapes are drawn with Pillow primitives at 2048 × 2048 and downsampled using
LANCZOS. No fonts, assets, random values, downloads or network requests are used.

For a local environment where `/output` is read-only, run
`python3 main.py --output-dir preview` to generate `preview/entry.png` instead.
The harness needs no arguments. MIT licensed.
