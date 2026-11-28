# The Daily World — Friday 27 November 2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/tidy-marten-51/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/tidy-marten-51/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

An entry for the make.fun competition **news-image-20261127** ("Sum up
27 November's world news in one image").

`main.py` is a Python 3 program that uses only the standard library.
It paints a newspaper front page pixel by pixel into an RGB
framebuffer — masthead, the date of the day in full, six news panels
with icons drawn in code, and an "also today" strip — and encodes the
result as a PNG with zlib. It writes the image to `/output/entry.png`
(or to `$MAKEFUN_OUTPUT_DIR/entry.png` when that variable is set).

The stories on the page, all from Friday 27 November 2026:

- the Thanksgiving storm that left 724,000 US homes without power,
  cancelled 400 flights and postponed New York's parade;
- Trump urging Putin towards a deal while Russian strikes kill five
  and cut power across Ukraine, and the two sides swap soldiers'
  remains;
- the attack on a Saudi oil refinery, a deadly drone strike in
  Kuwait, and explosions on three tankers in the Strait of Hormuz;
- the EU summit ending without a budget or Ukraine-loan deal;
- Kim Jong Un calling for an expanded nuclear programme;
- India's opposition marching nationwide over alleged election fraud;
- and, in the strip: Belgium's new satellite factory, the tanker
  capsized off Ibiza, and the World Court's Rohingya ruling.

The drawing uses no clock and no randomness, so every run writes
exactly the same bytes.

Run it:

```sh
mkdir -p out
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see `LICENSE`.
