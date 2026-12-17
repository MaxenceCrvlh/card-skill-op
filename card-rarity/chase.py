#!/usr/bin/env python3
"""Rarity Checker for card-rarity: spots the chase cards in a One Piece TCG set.
Standard library only.

    python3 chase.py tiers OP-01                     # how many cards in each rare tier (no prices)
    python3 chase.py set OP-01 --top 10              # the chase cards, ranked by market price
    python3 chase.py set OP-05 --tiers SEC "SP CARD" TR
    python3 chase.py ev OP-01 --rates rates.json --pack-price 4.99   # expected value per pack

Common flags: --dir DIR (the data folder, default cards; the cache lives in
DIR/cache), --json (machine output), --refresh (ignore the cache).

Data: the OPTCG API (https://optcgapi.com, free, no key, English cards).
  /api/allSets/                                  set names and ids ("OP-01", "OP15-EB04", ...)
  /api/sets/{set_id}/                            every card row in the set, with its market price
  /api/sets/filtered/?set_id={id}&rarity={tier} the cards in one rarity tier, priced
Set ids are matched loosely: OP01, op-01 and OP-01 all resolve to OP-01.
Rarity codes are One Piece's own: C, UC, R, SR, L, SEC, SP CARD, TR, P.
Responses are cached 7 days in DIR/cache/optcg/, with a short pause between
requests; the API asks not to be hammered (it runs on a personal VPS).

Price: the market price (USD, TCGplayer market) of the printing you ask for,
or manga first, else parallel, else regular. Market price is what recent sales
averaged, not what you would net after fees and postage.

Expected value per pack (ev): the sum over rarity tiers of
    (chance of that tier per pack) x (average market price of the cards in it).
Pull rates come from YOUR rates file. Nobody publishes official odds: the
example file holds community ESTIMATES with their source. EV counts only the
tiers in the file, so the commons and uncommons that fill the rest of the
pack are left out. Most packs hold none of the hits: the typical pack is worth
far less than the EV. Not financial advice.

Network: every call goes through http_get() (User-Agent card-skill-op/1.0, 20 s
timeout). On 403 or 429 the tool stops: no retries, no other user agents.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://optcgapi.com/api"
UA = "card-skill-op/1.0 (+https://github.com/MaxenceCrvlh/card-skill-op)"
TIMEOUT = 20
PAUSE = 0.6          # the API runs on a personal VPS: be a polite guest
RETRY_WAIT = 2.0     # one retry when the API answers 5xx
DAY = 86400
SET_TTL = 7 * DAY

# rarest first; the default tiers `set` looks at
CHASE_TIERS = ["SEC", "SP CARD", "TR", "L", "SR"]
VARIANT_ORDER = ("manga", "parallel", "regular")


class ChaseError(Exception):
    pass


class HttpError(Exception):
    def __init__(self, code, url, reason=""):
        if code:
            msg = "HTTP %s for %s" % (code, url)
        else:
            msg = "could not reach %s: %s" % (url, reason)
        Exception.__init__(self, msg)
        self.code = code
        self.url = url


# ---------------------------------------------------------------- network

def http_get(url, headers=None):
    """The one network call in this tool. GET url, return the body as bytes."""
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise HttpError(exc.code, url)
    except (urllib.error.URLError, OSError) as exc:
        raise HttpError(0, url, getattr(exc, "reason", exc))


_last_call = [0.0]


def cache_key(url):
    """optcgapi.com/api/sets/card/OP01-060/ -> sets_card_OP01-060.json (the same in every card tool)."""
    p = urllib.parse.urlparse(url)
    raw = p.path.replace("/api/", "", 1)
    if p.query:
        raw += "_" + urllib.parse.unquote(p.query)
    return re.sub(r"[^A-Za-z0-9.=-]+", "_", raw).strip("_") + ".json"


def _get_once_more(url):
    """http_get, with ONE more try after RETRY_WAIT seconds when the API is briefly down
    (5xx or no connection). Never for 403/429/404."""
    try:
        return http_get(url)
    except HttpError as exc:
        if exc.code and exc.code < 500:
            raise
        time.sleep(RETRY_WAIT)
        return http_get(url)


def fetch_json(url, cache_dir=None, ttl=SET_TTL, refresh=False):
    """GET JSON through the cache. Stops on 403/429. Falls back to a stale copy if the API is down."""
    path = os.path.join(cache_dir, "optcg", cache_key(url)) if cache_dir else None
    have = path and os.path.isfile(path)
    if have and not refresh and time.time() - os.path.getmtime(path) < ttl:
        with open(path, "rb") as fh:
            return json.loads(fh.read().decode("utf-8"))
    gap = time.time() - _last_call[0]
    if gap < PAUSE:
        time.sleep(PAUSE - gap)
    _last_call[0] = time.time()
    try:
        body = _get_once_more(url)
    except HttpError as exc:
        if exc.code in (403, 429):
            raise ChaseError("OPTCG API answered %s for %s. Stopping here (no retries around a "
                             "block). Wait a while and run it again." % (exc.code, url))
        if exc.code == 404:
            raise ChaseError("OPTCG API has nothing at %s (404). Check the id." % url)
        if have:
            sys.stderr.write("OPTCG API did not answer (%s); using the cached copy.\n" % exc)
            with open(path, "rb") as fh:
                return json.loads(fh.read().decode("utf-8"))
        raise ChaseError("OPTCG API did not answer (%s). Try again later." % exc)
    try:
        data = json.loads(body.decode("utf-8"))
    except ValueError:
        raise ChaseError("OPTCG API sent something that is not JSON for %s" % url)
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(body)
    return data


def set_list(cache_dir=None, refresh=False):
    """[{set_name, set_id}] from /api/allSets/."""
    data = fetch_json(API + "/allSets/", cache_dir, SET_TTL, refresh)
    return data if isinstance(data, list) else []


def resolve_set(set_id, cache_dir=None, refresh=False):
    """OP01 / op-01 / OP-01 -> the API's canonical id ("OP-01"). Raises on unknown sets."""
    want = re.sub(r"[^a-z0-9]", "", str(set_id).lower())
    for s in set_list(cache_dir, refresh):
        sid = s.get("set_id") or ""
        if re.sub(r"[^a-z0-9]", "", sid.lower()) == want:
            return s
    raise ChaseError("no One Piece set matches %r (run `chase.py tiers` against a known id; "
                     "the API lists them at /api/allSets/)" % set_id)


def set_cards_url(set_id):
    return "%s/sets/%s/" % (API, urllib.parse.quote(set_id))


def tier_url(set_id, tier):
    return "%s/sets/filtered/?set_id=%s&rarity=%s" % (
        API, urllib.parse.quote(set_id), urllib.parse.quote(tier))


# ---------------------------------------------------------------- logic

def variant_of(row):
    """The printing a returned row is: manga, parallel or regular. Pure."""
    name = (row.get("card_name") or "").lower()
    if "manga" in name:
        return "manga"
    if "parallel" in name:
        return "parallel"
    return "regular"


def local_number(row):
    m = re.match(r"^[A-Z]+-?\d+-(\d+)$", str(row.get("card_set_id") or ""))
    return int(m.group(1)) if m else None


def priced_row(rows, prefer=None):
    """The row to price from a card's variant rows: the preferred printing, else
    manga, else parallel, else regular. Pure."""
    have = {}
    for r in rows or []:
        v = variant_of(r)
        if r.get("market_price") is not None:
            have.setdefault(v, r)
    for k in ([prefer] if prefer else []) + list(VARIANT_ORDER) + sorted(have):
        if k in have:
            return have[k]
    return None


def card_view(row):
    """One card dict for output from an OPTCG row. Pure."""
    return {"id": row.get("card_set_id"), "name": row.get("card_name"),
            "local_id": local_number(row), "rarity": row.get("rarity"),
            "variant": variant_of(row), "usd": row.get("market_price"),
            "updated": (row.get("date_scraped") or "")[:10]}


def rank_cards(cards, top=None):
    """Highest market price first; cards without a price go last."""
    out = sorted(cards, key=lambda c: (c.get("usd") is None, -(c.get("usd") or 0), c.get("id")))
    return out[:top] if top else out


def tier_average(cards):
    prices = [c["usd"] for c in cards if c.get("usd") is not None]
    if not prices:
        return None, 0
    return sum(prices) / len(prices), len(prices)


def chance_per_pack(rate):
    """A rates-file entry -> chance per pack (0..1) or None. {"one_in": 45} or {"per_pack": 0.022}."""
    if rate is None:
        return None
    if isinstance(rate, (int, float)):
        return float(rate) if rate < 1 else 1.0 / float(rate)
    if rate.get("per_pack") is not None:
        return float(rate["per_pack"])
    if rate.get("one_in"):
        return 1.0 / float(rate["one_in"])
    return None


def expected_value(tiers, rates):
    """tiers: {tier: [priced card dicts]}; rates: {tier: entry}. Pure.
    -> {"rows": [...], "ev": float, "left_out": [tier names without a rate or a price]}"""
    rows, total, left = [], 0.0, []
    for tier, rate in rates.items():
        p = chance_per_pack(rate)
        cards = tiers.get(tier) or []
        avg, priced = tier_average(cards)
        row = {"tier": tier, "cards": len(cards), "priced": priced, "avg_usd": avg,
               "chance": p, "one_in": (1.0 / p) if p else None, "ev_usd": None}
        if p is None:
            left.append("%s (no published rate)" % tier)
        elif avg is None:
            left.append("%s (no cards with a price)" % tier)
        else:
            row["ev_usd"] = p * avg
            total += row["ev_usd"]
        rows.append(row)
    return {"rows": rows, "ev": total, "left_out": left}


# ---------------------------------------------------------------- fetching a set

def load_set(set_id, cache_dir, refresh=False):
    s = resolve_set(set_id, cache_dir, refresh)
    cards = fetch_json(set_cards_url(s["set_id"]), cache_dir, SET_TTL, refresh)
    return {"id": s["set_id"], "name": s.get("set_name") or s["set_id"],
            "release": "", "cards": len(cards) if isinstance(cards, list) else None}


def tier_members(set_id, tier, cache_dir, refresh=False):
    """The filtered endpoint answers 404 when the set simply has no card of that
    rarity (One Piece sets only carry some of the tiers), which means an empty tier."""
    try:
        data = fetch_json(tier_url(set_id, tier), cache_dir, SET_TTL, refresh)
    except ChaseError as exc:
        if "(404)" in str(exc):
            return []
        raise
    return [card_view(r) for r in data if isinstance(r, dict)]


def scan_set(set_id, tiers, cache_dir, refresh=False, prices=True):
    info = load_set(set_id, cache_dir, refresh)
    found = {}
    for tier in tiers:
        members = tier_members(info["id"], tier, cache_dir, refresh)
        if members:
            found[tier] = members if prices else [
                {"id": m["id"], "name": m["name"], "local_id": m["local_id"]} for m in members]
    return info, found


# ---------------------------------------------------------------- output

def _money(x):
    return "" if x is None else "{:,.2f}".format(x)


def header(info):
    return "%s (%s): %s card rows on the API" % (
        info["name"], info["id"], info["cards"] if info["cards"] is not None else "?")


def render_set(info, found, top):
    cards = [c for cs in found.values() for c in cs]
    ranked = rank_cards(cards, top)
    dates = sorted(set(c["updated"] for c in cards if c.get("updated")))
    lines = [header(info),
             "Rare tiers on the API: " + (", ".join("%s %d" % (t, len(c)) for t, c in found.items())
                                         or "none of the tiers asked for"),
             "Top %d by market price (USD), via the OPTCG API%s" % (
                 len(ranked), ", prices scraped %s" % dates[-1] if dates else ""), ""]
    lines.append("  %2s  %-13s %-30s %-8s %-10s %10s" % ("#", "card", "name", "rarity",
                                                         "printing", "market $"))
    for i, c in enumerate(ranked, 1):
        lines.append("  %2d  %-13s %-30s %-8s %-10s %10s" % (
            i, c["id"], (c["name"] or "")[:30], (c["rarity"] or "")[:8],
            c["variant"], _money(c["usd"]) or "no price"))
    lines.append("")
    lines.append("Market price is the recent sales average on TCGplayer, not what you net after "
                 "fees. Check the live listing before you buy or sell.")
    return "\n".join(lines) + "\n"


def render_ev(info, result, rates_doc, pack_price):
    lines = ["Expected value per pack: %s (%s)" % (info["name"], info["id"]),
             "Pull rates: %s" % (rates_doc.get("label") or "from your rates file"),
             "Source: %s" % (rates_doc.get("source") or "not given"),
             "Prices: OPTCG API market price (USD), average of every card in the tier", ""]
    lines.append("  %-10s %5s %6s %10s %7s %10s" % ("tier", "cards", "priced", "avg $", "1 in",
                                                    "EV $/pack"))
    for r in result["rows"]:
        lines.append("  %-10s %5d %6d %10s %7s %10s" % (
            r["tier"][:10], r["cards"], r["priced"], _money(r["avg_usd"]),
            "%.0f" % r["one_in"] if r["one_in"] else "?",
            "%.3f" % r["ev_usd"] if r["ev_usd"] is not None else "left out"))
    lines.append("  %-10s %41s" % ("total (these tiers only)", "%.2f" % result["ev"]))
    lines.append("")
    if pack_price:
        lines.append("Pack price %s: the hits average $%.2f a pack, %.0f%% of what you pay." % (
            "$%.2f" % pack_price, result["ev"], 100.0 * result["ev"] / pack_price))
    if result["left_out"]:
        lines.append("Left out: " + "; ".join(result["left_out"]))
    lines.append("This is an average over many packs. Most packs hold none of these cards, and "
                 "market price is not what you net after fees. Not financial advice.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main

def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dir", default="cards", help="data folder (default cards)")
    common.add_argument("--json", action="store_true", help="machine output")
    common.add_argument("--refresh", action="store_true", help="ignore the cache")
    ap = argparse.ArgumentParser(description="Rarity Checker: the chase cards in a set.")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("tiers", parents=[common], help="cards per rare tier, no prices")
    p.add_argument("set_id")
    p.add_argument("--tiers", nargs="+", default=CHASE_TIERS)

    p = sub.add_parser("set", parents=[common], help="the chase cards ranked by market price")
    p.add_argument("set_id")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--tiers", nargs="+", default=CHASE_TIERS,
                   help="One Piece rarity codes (default: SEC, SP CARD, TR, L, SR)")

    p = sub.add_parser("ev", parents=[common], help="expected value per pack")
    p.add_argument("set_id")
    p.add_argument("--rates", required=True, help="pull-rate file (see rates.example.json)")
    p.add_argument("--pack-price", type=float, default=None, help="what one pack costs you")
    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return 2
    try:
        return run(args)
    except ChaseError as exc:
        sys.stderr.write("chase: %s\n" % exc)
        return 1


def run(args):
    cache_dir = os.path.join(args.dir, "cache")
    if args.cmd == "tiers":
        info, found = scan_set(args.set_id, args.tiers, cache_dir, args.refresh, prices=False)
        counts = dict((t, len(c)) for t, c in found.items())
        if args.json:
            print(json.dumps({"set": info, "tiers": counts}, indent=2, ensure_ascii=False))
        else:
            print(header(info))
            for t, n in counts.items():
                print("  %-10s %3d cards" % (t, n))
        return 0

    if args.cmd == "set":
        info, found = scan_set(args.set_id, args.tiers, cache_dir, args.refresh)
        if args.json:
            cards = [c for cs in found.values() for c in cs]
            print(json.dumps({"set": info, "tiers": dict((t, len(c)) for t, c in found.items()),
                              "top": rank_cards(cards, args.top)}, indent=2, ensure_ascii=False))
        else:
            sys.stdout.write(render_set(info, found, args.top))
        return 0

    # ev
    with open(args.rates, encoding="utf-8") as fh:
        try:
            rates_doc = json.load(fh)
        except ValueError as exc:
            raise ChaseError("%s is not valid JSON: %s" % (args.rates, exc))
    rates = rates_doc.get("rates") or {}
    if not rates:
        raise ChaseError("%s has no \"rates\" (see rates.example.json)" % args.rates)
    info = load_set(args.set_id, cache_dir, args.refresh)
    if rates_doc.get("set") and re.sub(r"[^a-z0-9]", "", str(rates_doc["set"]).lower()) != \
            re.sub(r"[^a-z0-9]", "", str(info["id"]).lower()):
        sys.stderr.write("note: %s holds rates for %s, not %s. Pull rates differ by set.\n" % (
            args.rates, rates_doc["set"], info["id"]))
    info, found = scan_set(args.set_id, list(rates), cache_dir, args.refresh)
    result = expected_value(found, rates)
    if args.json:
        out = dict(result, set=info, pack_price=args.pack_price, source=rates_doc.get("source"))
        if args.pack_price:
            out["ev_pct_of_pack_price"] = 100.0 * result["ev"] / args.pack_price
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        sys.stdout.write(render_ev(info, result, rates_doc, args.pack_price))
    return 0


if __name__ == "__main__":
    sys.exit(main())
