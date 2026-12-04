#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one JSON snapshot of Roblox game records (from /input/<id>.in in the
grader sandbox, or argv[1] / stdin when run locally) and writes a ranked
shortlist of at most 10 eligible game ids (visits < 25,000) to
/output/<id>.out (or argv[2] / stdout locally).

Signal design (fitted + validated on the kit's 12 public practice
snapshots; see GATE-CARD.md for the numbers):
  * sustained growth, not a single spike: log-linear slope of daily visits
    over the game's active window, with a spike-ratio term peaked at
    max/mean ~ 2.5 (a smooth exponential rise) and ~0 above 5 (one-day
    spike that fades);
  * staying power: favorites/visits ratio and average session length,
    both log-scaled and capped;
  * level: recent daily level (mean of last 3 days), capped at 1500 with a
    penalty above it (very big games never break out), plus the
    flat-projection gap log10((visits + 30*last3) / 100000) - how close
    the game already is to the 100k line at its current daily rate;
  * age window: games 7-60 days old score best; older games are penalised
    (their growth is a blip, not a launch);
  * launches (<= 4 days old) are scored on a separate branch: first-day
    level + favorites ratio + session length - their breakout rate is
    ~10%, so they only surface when the signal is strong;
  * week type: the snapshot's median and 75th percentile of
    log(last-7-days / first-7-days) over all games measure the platform
    drift (viral weeks drift up, no-breakout weeks drift down). The
    inclusion threshold moves with the drift, so a week where nothing
    broke out yields an empty list (worth 1.0) instead of forced picks.
  * the final score is the mean of three independently tuned parameter
    sets (an ensemble - it beat every single set on the practice set and
    was the most robust to +/-10% weight jitter).

Deterministic: no randomness, ties broken by game id. Stdlib only.
Runs in ~0.05 s on a 340-game snapshot (cap is 2 s).
"""

import glob
import json
import math
import os
import sys

# ---------------------------------------------------------------------------
# Tuned parameters: three scorer parameter sets (ensemble members).
# Each set: weights for L (level), S (slope), K (spike peak), F (favorites
# ratio), E (session length), D (age), G (flat-projection gap), R (week
# drift), R2 (week p75 drift); bias for the main branch, biasL for launches.
# ---------------------------------------------------------------------------
PARAM_SETS = (
    {"wL": 0.48, "wS": 11.16, "wK": 2.33, "wF": 0.98, "wE": 0.92,
     "wD": 1.89, "wG": 3.62, "wR": 1.49, "wR2": 2.36,
     "bias": -0.38, "biasL": -3.68},
    {"wL": 0.78, "wS": 4.04, "wK": 2.36, "wF": 0.54, "wE": 0.62,
     "wD": 0.52, "wG": 2.84, "wR": 0.18, "wR2": 2.08,
     "bias": -1.25, "biasL": -3.56},
    {"wL": 1.04, "wS": 3.59, "wK": 1.91, "wF": 0.59, "wE": 0.44,
     "wD": 0.34, "wG": 1.92, "wR": 1.54, "wR2": 0.10,
     "bias": -2.42, "biasL": -3.87},
)

# Inclusion threshold: th = TH0 - TH1 * drift + TH2 * w75
TH0, TH1, TH2 = 0.39, 0.73, -0.14

ELIGIBLE_VISITS = 25000
BREAKOUT_LINE = 100000
MAX_PICKS = 10


def _log(x):
    return math.log(max(x, 1e-9))


def _log10(x):
    return math.log10(max(x, 1e-9))


def week_stats(games):
    """Median and 75th percentile of log(last-half / first-half daily)."""
    logs = []
    for g in games:
        d = g.get("daily_visits") or []
        n = len(d)
        if n < 2:
            continue
        h = n // 2
        first = sum(d[:h]) / max(h, 1)
        second = sum(d[h:]) / max(n - h, 1)
        logs.append(_log(max(second, 1.0) / max(first, 1.0)))
    if not logs:
        return 0.0, 0.0
    logs.sort()
    mid = len(logs) // 2
    median = logs[mid] if len(logs) % 2 else 0.5 * (logs[mid - 1] + logs[mid])
    p75 = logs[int(0.75 * (len(logs) - 1))]
    return median, p75


def game_features(g, drift, w75):
    """Per-game features used by the scorer."""
    d = g.get("daily_visits") or []
    n = len(d)
    visits = g.get("visits", 0) or 0
    days = g.get("days_since_release", 14) or 1
    days = max(int(days), 1)
    act = min(days, n) if n else 0
    active = d[-act:] if act > 0 else list(d)
    if not active:
        active = [0]
    mean_act = sum(active) / len(active)
    last3 = sum(d[-3:]) / 3.0 if n >= 3 else (sum(d) / n if n else 0.0)
    # log-linear slope of daily visits over the active window
    xs = list(range(len(active)))
    ys = [_log(x + 1.0) for x in active]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    slope = (sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
             if den > 0 else 0.0)
    spike = max(active) / max(mean_act, 1.0)
    favr = (g.get("favorites", 0) or 0) / max(visits, 1)
    sess = g.get("avg_session_min", 0) or 0
    gap = _log10(max((visits + 30.0 * last3) / BREAKOUT_LINE, 0.001))
    return {
        "last3": last3, "first_day": d[-1] if d else 0, "slope": slope,
        "spike": spike, "favr": favr, "sess": sess, "days": days,
        "visits": visits, "drift": drift, "w75": w75, "gap": gap,
    }


def score_one(f, p):
    """One ensemble member's score for one game's features."""
    days = f["days"]
    if days <= 4:  # launch branch: first-day level + staying power
        level = _log10(max(min(f["first_day"], 1500), 1))
        level -= 2.0 * max(0.0, _log10(max(f["first_day"], 1) / 1500.0))
        fav = min(max(_log(max(f["favr"], 0.002)), _log(0.002)), _log(0.12))
        ses = min(max(_log(max(f["sess"], 1.0)), _log(1.0)), _log(25.0))
        return (p["wL"] * level + p["wF"] * fav + p["wE"] * ses
                + p["wR"] * f["drift"] + p["wR2"] * f["w75"] + p["biasL"])
    level = _log10(max(min(f["last3"], 1500), 1))
    level -= 2.0 * max(0.0, _log10(max(f["last3"], 1) / 1500.0))
    slope = min(max(f["slope"], -0.2), 0.30)
    spike_peak = -abs(_log(max(f["spike"], 1.0) / 2.5))
    fav = min(max(_log(max(f["favr"], 0.002)), _log(0.002)), _log(0.12))
    ses = min(max(_log(max(f["sess"], 1.0)), _log(1.0)), _log(25.0))
    age = (-2.0 * max(0.0, _log(max(days, 1) / 60.0))
           - 0.5 * max(0.0, _log(10.0 / max(days, 1))))
    gap = min(max(f["gap"], -1.0), 0.0)
    return (p["wL"] * level + p["wS"] * slope + p["wK"] * spike_peak
            + p["wF"] * fav + p["wE"] * ses + p["wD"] * age
            + p["wG"] * gap + p["wR"] * f["drift"] + p["wR2"] * f["w75"]
            + p["bias"])


def rank(snapshot):
    games = snapshot.get("games") or []
    drift, w75 = week_stats(games)
    threshold = TH0 - TH1 * drift - TH2 * w75
    scored = []
    for g in games:
        if not isinstance(g, dict) or "id" not in g:
            continue  # a malformed record must not sink the whole run
        visits = g.get("visits", 0) or 0
        if visits >= ELIGIBLE_VISITS:
            continue
        f = game_features(g, drift, w75)
        if f["days"] > 4 and f["last3"] < 80:
            continue  # too small to reach 100k in 30 days
        if f["days"] <= 4 and f["first_day"] < 100:
            continue
        s = sum(score_one(f, p) for p in PARAM_SETS) / len(PARAM_SETS)
        if s >= threshold:
            scored.append((s, str(g["id"])))
    # highest score first; game id breaks ties deterministically
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _, gid in scored[:MAX_PICKS]]


def find_input():
    """Locate the snapshot: argv[1], /input/*.in, or stdin."""
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        return sys.argv[1], None
    ins = sorted(glob.glob("/input/*.in"))
    if ins:
        return ins[0], os.path.join(
            "/output", os.path.basename(ins[0])[:-3] + ".out")
    return None, None


def main():
    in_path, out_path = find_input()
    if in_path is None:
        raw = sys.stdin.buffer.read()
    else:
        with open(in_path, "rb") as fh:
            raw = fh.read()
    try:
        snapshot = json.loads(raw.decode("utf-8-sig"))
    except Exception:
        snapshot = {"games": []}
    ranked = rank(snapshot)
    answer = json.dumps({"ranked": ranked}, separators=(",", ":"))
    if len(sys.argv) > 2:
        out_path = sys.argv[2]
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(answer + "\n")
    else:
        sys.stdout.write(answer + "\n")


if __name__ == "__main__":
    main()
