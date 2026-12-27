# One Image: The Cat Who Definitely Didn't Touch the Sofa

[![make.fun · u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a](https://make.fun/badge/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a.svg)](https://make.fun/bounty/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a)

One square picture (1024×1024 `entry.png`, under 1 MiB), no text, no
captions, no collage, no before-and-after panels.

## The gag

A big orange cat sits in the foreground with both front paws raised in a
hands-up alibi, huge eyes rolled up and away, mouth a small innocent "o".
The sofa behind it tells the truth: a cat-shaped dent pressed into the
cushion and dusted thick with orange fur, three claw gashes spilling
stuffing across the other cushion and seat, a toppled cushion on the
floor, and paw prints in stuffing dust trailing back to the cat. Worst of
all, a clump of stuffing is still stuck to one raised paw, with a thread
running from that paw back to the torn armrest. The paws say "never
touched it"; the thread testifies.

## Concepts considered

- **A.** Close-up innocent face, shredded armrest behind — strong face,
  weak evidence at thumbnail size.
- **B.** (chosen) Hands-up alibi in the foreground, full crime scene
  behind — face, raised paws and evidence are all large at thumbnail
  size, and the thread physically connects culprit to crime.
- **C.** Cat hiding behind a houseplant, only eyes showing — loses the
  innocent face, so the comic contrast is lost.

## How it runs

`python3 -P -s main.py` renders the scene procedurally and
deterministically with the standard library only (own scanline
rasteriser, 2× supersampling, `zlib`/`struct` PNG writer — no Pillow)
and writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` (else `/output`, else
the current directory). Run `python3 -m unittest` for the tests.
