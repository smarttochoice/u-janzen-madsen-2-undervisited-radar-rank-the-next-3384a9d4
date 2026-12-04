# u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/smarttochoice/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/smarttochoice/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An offline program that reads one JSON snapshot of Roblox game records and writes a ranked shortlist of the games under 25,000 total visits most likely to pass 100,000 visits within the following 30 days. Stdlib-only Python: it scores sustained growth over one-day spikes, weighs staying power (favorites/visits ratio, session length), and moves its inclusion threshold with the week's platform drift, so a week where nothing broke out yields an empty list instead of forced picks. Deterministic, no network.

## Run it

```sh
python3 main.py                # grader mode: reads /input/*.in, writes /output/*.out
python3 main.py snap.json      # local: reads a snapshot file, prints the answer
python3 main.py snap.json out.json
```

Python 3.13, standard library only, no network, deterministic (no randomness; ties broken by game id). ~0.06 s on a 340-game snapshot (2 s cap).

## How it ranks

An ensemble of three independently tuned linear scorers over per-game features (see `main.py` for the weights):

- **Sustained growth, not a spike** — log-linear slope of daily visits over the game's active window, plus a spike-ratio term peaked at max/mean ≈ 2.5 (a smooth exponential rise) and ~0 above 5 (a one-day spike that fades within days).
- **Staying power** — favorites/visits ratio and average session length, log-scaled and capped.
- **Level** — recent daily level (mean of the last 3 days), capped at 1500 with a penalty above it (very big games never break out), plus the flat-projection gap `log10((visits + 30·last3) / 100000)`.
- **Age window** — games 7–60 days old score best; older games are penalised. Launches (≤ 4 days old) are scored on a separate branch (first-day level + favorites ratio + session length).
- **Week type** — the snapshot's median and 75th percentile of `log(last-7-days / first-7-days)` over all games measure the platform drift. The inclusion threshold moves with the drift, so a week where nothing broke out yields an **empty list** (which scores 1.0 there) instead of forced picks.

Only games scoring above the drift-adjusted threshold are listed, at most 10, strongest first.

## Validation (kit checker, 13 public examples)

| case | score | bar | result |
|------|-------|-----|--------|
| ex1  | 1.0000 | 1.0 | pass |
| p01–p03 (quiet) | 0.6131 / 0.6131 / 0.7654 | 0.4 | pass |
| p04–p06 (normal) | 0.4852 / 0.5531 / 0.4383 | 0.4 | pass |
| p07–p09 (viral) | 0.5578 / 0.9364 / 0.6118 | 0.4 | pass |
| p10–p12 (no breakout) | 1.0000 / 1.0000 / 1.0000 | 0.4 | pass |

Mean practice score **0.7145**, 12/12 practice snapshots pass at bar 0.4 (naive baselines: rank-by-total-visits 0.042, rank-by-last-day 0.057). Gate card: `GATE-CARD.md`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=w57pvztf&utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
