# The World in One Day — 3 December 2026

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![Rank](https://make.fun/badge/news-image-20261203/samidyt/news-image-20261203-makefun/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![Reward](https://make.fun/badge/news-image-20261203/samidyt/news-image-20261203-makefun/reward.svg)](https://make.fun/bounty/news-image-20261203)

A program that sums up the world's news of Thursday 3 December 2026 in
one image: a newspaper front page drawn from `news.json` with an embedded
5x7 bitmap font — no system fonts, no network, no timestamps.

## The day's news

- **Lead:** more than 220 feared dead as a migrant boat sinks off Mauritania
- **Ukraine:** 25 killed in Russian strikes across Ukraine; German embassy in Kyiv damaged
- **Climate:** November, the first month ever 2° above pre-industrial levels
- **Middle East:** UN report says Israel committed war crimes in Lebanon
- **United States:** Trump urges Congress to back a $1.5 trillion military budget

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` (1024x1024 PNG, under 1 MiB). Runs are
byte-identical. Python 3.13, standard library only.

## License

MIT — see [LICENSE](LICENSE).
