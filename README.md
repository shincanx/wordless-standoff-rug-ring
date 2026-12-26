# The Rug Ring

[![make.fun](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
[![rank](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/shincanx/wordless-standoff-rug-ring/rank.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
[![reward](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/shincanx/wordless-standoff-rug-ring/reward.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)

An entry for the [make.fun](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a) bounty
"Wordless Standoff: Robot Vacuum vs. One Stubborn Sock".

Seen from directly overhead, a round braided rug becomes a western duelling
ring on a wooden floor. A robot vacuum holds the bottom-left corner, side
brush splayed like a gunslinger's hovering hand, while one stubborn striped
sock stands its ground at the top-right. Their long shadows stretch toward
each other like drawn pistols and lint puffs drift between them like
tumbleweed. No words, no captions — just the standoff.

`main.py` is pure Python standard library: it rasterises the picture
procedurally at twice the final size, box-downscales it for clean edges,
and encodes a 1024x1024 PNG by hand with `zlib` + `struct`, writing it to
`$MAKEFUN_OUTPUT_DIR/entry.png` (falling back to `/output/entry.png`).
