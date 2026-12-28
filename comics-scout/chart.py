#!/usr/bin/env python3
"""
Price-dot chart for the comics scout (PNG, for the daily Gmail e-mail).

One row per book, price on a log axis. Every listing is one dot:
  - RED dot  = active offer (found in the latest run, at its current price),
  - GREY dot = past offer (an ad seen in an earlier run that is gone today, or an
               older price of an ad that is still active),
  - BLUE dashed tick = the book's alert limit (ALERT_LIMITS below).

Data comes from the scout's own history: the run documents kept in the Claude page's
database (collection "runs"), downloaded to a folder before this script runs.
No external database is used.

Usage:
  python3 chart.py out.png --run run.json --history DIR
      run.json = today's scout-data JSON ({"timestamp","items":[...]})
      DIR      = folder with the downloaded run documents (any *.json / *.jsonl files;
                 each document is a run object or {"id":..,"data":{run object}})
  python3 chart.py out.png --run run.json          # today's run only (no grey dots)
  python3 chart.py out.png --history DIR           # latest run in DIR is treated as "today"
Exit code 0 = chart written, 1 = no data. Prints one line: "Chart ready – …" or "Chart not made – …".
"""
import json, os, re, sys, unicodedata
from collections import defaultdict

from punisher import full_name

CAT_ORDER = ["Kolosální Conan", "Mighty Boys", "Banda", "Criminal", "Punisher", "Tales from the Crypt"]
RED, GREY, BLUE = "#e34948", "#b4b2a9", "#2a78d6"
INK, SEC, MUT, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"

# Alert limits (Kč): the blue dashed tick on a book's row. Edit here to change them.
ALERT_LIMITS = {
    "Kolosální Conan vol. 1": 30000,
    "Přístav Země / Zatmění – collector's": 2500,
    "Přístav Země / Zatmění – normal / not stated": 2500,
    "Trojka – collector's": 800,
    "Trojka – normal / not stated": 800,
}

SOLD_OUT = re.compile(r"vyprod|nedostupn|není skladem|neni skladem|sold out|out of stock", re.I)


def plain(t):
    return "".join(c for c in unicodedata.normalize("NFKD", str(t or "").lower()) if not unicodedata.combining(c))


def url_key(u):
    """Same normalisation as the Claude page: host without www + path without trailing slash + query, lower case."""
    m = re.match(r"^[a-z]+://([^/?#]+)([^?#]*)(\?[^#]*)?", str(u or "").strip(), re.I)
    if not m:
        return str(u or "").lower()
    host = m.group(1).lower()
    host = host[4:] if host.startswith("www.") else host
    return (host + m.group(2).rstrip("/") + (m.group(3) or "")).lower()


def book(cat, title):
    """One clean book name per listing – one chart row per book."""
    t = plain(title)
    if cat == "Criminal":
        if "kazdy je zlocinec" in t or re.search(r"criminal\s*1\b", t):
            return "Criminal 1: Každý je zločinec"
        if "nocni rozhodnuti" in t or re.search(r"criminal\s*[-–:]?\s*3\b", t):
            return "Criminal 3: Noční rozhodnutí"
        if "posledni z nevinnych" in t:
            return "Criminal: Poslední z nevinných"
        if re.search(r"deluxe edice\s*[-–]?\s*2|deluxe edice 2|edice - 2", t):
            return "Criminal – deluxe edice 2"
        if "deluxe" in t:
            return "Criminal – deluxe edice 1"
        return "Criminal – other / volume not stated"
    if cat == "Banda":
        if any(w in t for w in ("druha", "nakladacka")) or re.search(r"banda\D{0,12}2\b", t):
            return "Banda 2: Nakládačka"
        if any(w in t for w in ("prvni", "karty jsou rozdany")) or re.search(r"banda\D{0,12}1\b", t):
            return "Banda 1: Karty jsou rozdaný"
        m = re.search(r"banda\D{0,12}(\d+)\b", t)
        return f"Banda {m.group(1)}" if m else "Banda – other"
    if cat == "Kolosální Conan":
        if any(w in t for w in ("lovci", "temny elf", "komiksy", "bundle", "atd")):
            return "Kolosální Conan – bundle ads"
        return "Kolosální Conan vol. 1"
    if cat == "Mighty Boys":
        se = bool(re.search(r"sberatel|limit|\bse\b", t))
        if "trojka" in t:
            return "Trojka – collector's" if se else "Trojka – normal / not stated"
        return "Přístav Země / Zatmění – collector's" if se else "Přístav Země / Zatmění – normal / not stated"
    if cat == "Punisher":
        return full_name(title)   # None = not a Garth Ennis book, dropped in listings_of()
    if cat == "Tales from the Crypt":
        return "Tales from the Crypt"
    return "Other"


def listings_of(run):
    """Priced, not-sold-out listings of one run, one per URL."""
    out, seen = [], set()
    for i in run.get("items") or []:
        if not i or not i.get("url"):
            continue
        if SOLD_OUT.search(" ".join(str(i.get(k) or "") for k in ("title", "price_text", "place"))):
            continue
        if re.search(r"agent[\s-]*strachu", str(i.get("title") or ""), re.I):  # Agent strachu is out of scope (title only)
            continue
        name = book(i.get("cat"), i.get("title"))
        if not name:
            continue
        k = url_key(i["url"])
        if k in seen:
            continue
        seen.add(k)
        p = i.get("price")
        if not isinstance(p, (int, float)) or p <= 0:
            continue
        out.append({"key": k, "cat": i.get("cat") or "Other", "book": name, "price": float(p)})
    return out


def _runs_in(obj):
    if isinstance(obj, list):
        for x in obj:
            yield from _runs_in(x)
    elif isinstance(obj, dict):
        if "items" in obj and "timestamp" in obj:
            yield obj
        else:
            for k in ("data", "documents", "docs", "items"):
                if k in obj:
                    yield from _runs_in(obj[k])


def load_history(d):
    runs = []
    paths = [d] if os.path.isfile(d) else [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs]
    for p in paths:
        try:
            txt = open(p, encoding="utf-8").read()
        except Exception:
            continue
        try:
            runs += list(_runs_in(json.loads(txt)))
        except Exception:
            for line in txt.splitlines():  # JSON Lines
                try:
                    runs += list(_runs_in(json.loads(line)))
                except Exception:
                    pass
    return runs


def build(runs, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter
    from matplotlib.lines import Line2D
    import math

    by_ts = {}
    for r in runs:
        by_ts[str(r["timestamp"])] = r  # same timestamp twice -> keep one
    stamps = sorted(by_ts)
    if not stamps:
        return None
    latest = stamps[-1]
    cur = listings_of(by_ts[latest])
    active = {(l["key"], l["price"]) for l in cur}
    act, past, cat_of, seen = defaultdict(list), defaultdict(list), {}, set()
    for l in cur:
        act[l["book"]].append(l["price"])
        cat_of[l["book"]] = l["cat"]
    for ts in stamps[:-1]:
        for l in listings_of(by_ts[ts]):
            k = (l["key"], l["price"])
            if k in active or k in seen:   # still active at this price, or already drawn
                continue
            seen.add(k)
            past[l["book"]].append(l["price"])
            cat_of.setdefault(l["book"], l["cat"])
    books = sorted(set(act) | set(past),
                   key=lambda b: (CAT_ORDER.index(cat_of[b]) if cat_of[b] in CAT_ORDER else 99, b.lower()))
    if not books:
        return None

    allp = [p for v in act.values() for p in v] + [p for v in past.values() for p in v] + \
           [v for b, v in ALERT_LIMITS.items() if b in books]
    lo = 10 ** (math.floor(math.log10(min(allp) * 0.8) * 2) / 2)
    hi = max(allp) * 1.6

    fig_h = 2.0 + 0.62 * len(books)
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(13, fig_h), dpi=150)
    fig.subplots_adjust(left=0.33, right=0.97, top=1 - 1.25 / fig_h, bottom=0.85 / fig_h)
    ax.set_xscale("log")
    ax.set_xlim(lo, hi)
    ax.set_ylim(len(books) - 0.4, -0.6)
    ticks = [t for t in (100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000) if lo <= t <= hi]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:g}k" if v >= 1000 else f"{v:g}"))
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="x", colors=MUT, labelsize=12, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_yticks(range(len(books)))
    ax.set_yticklabels(books, fontsize=13, color=SEC)
    ax.set_xlabel("Asking price (Kč, log scale)", color=MUT, fontsize=12)

    def dots(y, vals, color, z):
        # dots at (almost) the same price are stacked slightly up/down so each one stays visible
        groups = []
        for v in sorted(vals):
            if groups and v / groups[-1][0] < 1.03:
                groups[-1].append(v)
            else:
                groups.append([v])
        for g in groups:
            n = len(g)
            for j, v in enumerate(g):
                off = (j - (n - 1) / 2) * min(0.15, 0.34 / max(n - 1, 1))
                ax.scatter([v], [y + off], s=60, color=color, edgecolors="white", linewidths=0.8, zorder=z)

    prev = None
    for i, b in enumerate(books):
        c = cat_of[b]
        if c != prev and i > 0:
            ax.axhline(i - 0.5, color=MUT, lw=0.5, ls=(0, (2, 3)))
        if c != prev:
            ax.text(-0.49, i - 0.30, c.upper(), transform=ax.get_yaxis_transform(), fontsize=10, weight="bold", color=MUT, ha="left")
        prev = c
        lim = ALERT_LIMITS.get(b)
        if lim:
            ax.plot([lim] * 2, [i - 0.42, i + 0.42], color=BLUE, lw=1.6, ls=(0, (3, 2)), zorder=2)
        if past.get(b):
            dots(i - 0.12 if act.get(b) else i, past[b], GREY, 3)
        if act.get(b):
            dots(i + 0.12 if past.get(b) else i, act[b], RED, 4)
        mx = max(act.get(b, []) + past.get(b, []))
        lab = " · ".join(x for x in (f"{len(act[b])} active" if act.get(b) else "",
                                     f"{len(past[b])} past" if past.get(b) else "") if x)
        ax.text(mx * 1.08, i, lab, va="center", fontsize=11, color=SEC, zorder=6)

    date = latest[:10]
    fig.text(0.015, 1 - 0.20 / fig_h, f"Comics scout – offers by price – {date}", fontsize=17, color=INK, weight="bold", va="top")
    handles = [Line2D([], [], marker="o", ls="", color=RED, markeredgecolor="white", markersize=10, label="Active offer (today)"),
               Line2D([], [], marker="o", ls="", color=GREY, markeredgecolor="white", markersize=10,
                      label=f"Past offer (no longer active, {len(stamps) - 1} earlier runs)"),
               Line2D([], [], color=BLUE, ls=(0, (3, 2)), lw=1.6, label="Alert limit")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 1 - 0.58 / fig_h), ncol=3, frameon=False, fontsize=12,
               labelcolor=SEC, handlelength=1.4)
    fig.text(0.015, 0.15 / fig_h, "One dot = one listing · grey also shows an older price of an ad that is still active · listings without a price not shown",
             fontsize=10, color=MUT)
    fig.savefig(out, facecolor="white")
    return len(books), sum(len(v) for v in act.values()), sum(len(v) for v in past.values())


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        print(__doc__); sys.exit(1)
    out, args = sys.argv[1], sys.argv[2:]
    try:
        runs, src = [], []
        if "--history" in args:
            h = load_history(args[args.index("--history") + 1])
            runs += h
            src.append(f"{len(h)} runs from history")
        if "--run" in args:
            runs.append(json.load(open(args[args.index("--run") + 1], encoding="utf-8")))
            src.append("today's run")
        res = build(runs, out) if runs else None
    except Exception as e:
        print(f"Chart not made – {type(e).__name__}: {str(e)[:200]}"); sys.exit(1)
    if not res:
        print("Chart not made – no priced listings."); sys.exit(1)
    books, n_act, n_past = res
    print(f"Chart ready – {out}: {books} books, {n_act} active offers (red), {n_past} past offers (grey) ({', '.join(src)}).")


if __name__ == "__main__":
    main()
