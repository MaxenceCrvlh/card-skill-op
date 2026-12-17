---
name: card-price
description: >-
  Price Tracker. Charts every card's price over time. Once a day it records
  the TCGplayer market price in USD for every card in your collection and
  watchlist into cards/prices.csv; it takes sealed product prices you read
  from sold listings; it shows the history with a sparkline, draws a clean SVG
  chart and lists the biggest movers. Use when the user says "track my cards",
  "what's my Yamato worth now", "price history", "chart this card", "what
  moved this week", "add this sold price", "how much is an OP-19 booster
  box going for", or on a daily schedule.
argument-hint: "[update | add | show | chart | movers] [item id]"
---

# card-price

The Price Tracker keeps one price history for everything the user owns or
watches, in `cards/prices.csv`, so other skills can read it: `/card-resale`
uses it for its trailing sell rule, `/card-collect` for what the binder is
worth, `/card-scout` for the premium a product sells at over MSRP.

`${CLAUDE_SKILL_DIR}` below is this skill's folder (where this SKILL.md lives).

```bash
python3 "${CLAUDE_SKILL_DIR}/prices.py" update                     # every card in collection + watchlist
python3 "${CLAUDE_SKILL_DIR}/prices.py" update OP01-060 OP01-121   # just these
python3 "${CLAUDE_SKILL_DIR}/prices.py" add sealed/op19-booster-box 77.52 --name "OP-19 Booster Box" \
    --kind sealed --source ebay-sold [--date 2026-12-16]
python3 "${CLAUDE_SKILL_DIR}/prices.py" show OP01-120
python3 "${CLAUDE_SKILL_DIR}/prices.py" chart OP01-120 --svg shanks.svg
python3 "${CLAUDE_SKILL_DIR}/prices.py" movers --days 7
```

Every command takes `--dir` (default `cards`), `--today YYYY-MM-DD` and `--json`.

## What it reads and writes

| file | what |
| --- | --- |
| `cards/prices.csv` | `date,item_id,name,kind,variant,source,price_usd,price_eur`, one row per item per day per source |
| `cards/collection.csv` | the cards to track (`/card-collect` keeps it; sold ones are skipped) |
| `cards/watchlist.txt` | more card ids, one per line, an optional variant after it, `#` for notes |
| `cards/cache/optcg/` | OPTCG API card responses (reused for 6 hours by `update`, 24 by `show`) |

Item ids: an OPTCG card id for a single (`OP01-120`, `OP01-121`), `sealed/<slug>`
for sealed product (`sealed/op19-booster-box`). Sources: `optcg-market` comes
from the OPTCG API; anything you add yourself says where it came from
(`ebay-sold`, `tcgplayer-sold`, `user`). There is no EUR feed: `price_eur`
stays empty unless you add your own rows with `add --eur`.

## Setup

Nothing to install. To watch cards you do not own, create `cards/watchlist.txt`:

```
# cards I want
OP01-121
OP01-120          # Shanks (Parallel) (Manga) (Alternate Art)
OP01-060 parallel
```

Card ids come from `/card-rarity` or the OPTCG API
(`https://optcgapi.com/api/sets/filtered/?card_name=yamato`).

## Steps

1. **Daily: `update`.** For each card it takes the market price of the manga
   printing if there is one, else parallel, else regular (a variant named in the
   collection or the watchlist wins), from
   `https://optcgapi.com/api/sets/card/{id}/`, which returns one row per
   printing. A card that already has today's row is skipped, so running it
   twice adds nothing. If the API answers 429 or 403 it stops, keeps the rows
   it already has, and says so.
2. **Sealed product: `add`.** No free API prices sealed boxes. Read sold listings in the user's
   browser (Claude in Chrome): eBay sold listings or TCGplayer's sales history for that exact
   product, in English, sealed. Use three or more recent sales, leave out lots and damaged boxes,
   and add the median with `--source ebay-sold` (or `tcgplayer-sold`) and `--date` of the sales.
   Several rows on one day are averaged into one point.
3. **`show ITEM`.** The rows, a sparkline, first, last, high, low and how far it sits under its
   high. With under 7 days of history it also prints the API's own 13-day price history
   (`Day1..Day13_Market_Price` from `/api/sets/card/twoweeks/{id}/`) as a quick trend.
4. **`chart ITEM --svg file.svg`.** A plain line chart with dollar and date labels. Needs two
   days or more.
5. **`movers --days 7`.** The biggest percent changes: the latest price against the last price on
   or before seven days ago. Items without a price that old are listed separately.

## Worked example (real output, 16 December 2026)

`update`, with the watchlist above:

```
  OP01-121    Yamato                        parallel          $100.13
  OP01-120    Shanks                        manga            $1,532.80
  OP01-060    Doflamingo                    parallel          $200.90
3 row(s) added to cards/prices.csv for 2026-12-16.
```

`show OP01-120` on day one:

```
  Quick trend (OPTCG API 13-day history, USD, manga):
    Day1 market $1,410.00 ... Day13 market $1,532.80   rising over 13 days
    All printings today: manga $1,532.80, parallel $70.43, regular $4.18
```

Sealed: the OP-18 "The Dominance of God" booster box (released 2026-11-20)
sold for a median $77.52 on eBay on 2026-12-15. Added with `add ... --source
ebay-sold --date`, then `movers --days 30`:

```
    -12.4%  sealed/op18-booster-box  OP-18 Booster Box $88.49 (2026-11-20) -> $77.52 (2026-12-15)
```

and `chart sealed/op18-booster-box --svg op18-box.svg` draws that line. Say what it shows:
the box is drifting down from its opening-week price but still holds real value.

## What it never does

- It never makes up a price. No price on the OPTCG API means no row, and sealed prices come only from
  listings the user or Claude actually read, with the source named.
- It never edits or deletes past rows. A wrong row is fixed by hand in the CSV, with the user.
- It never sells, lists or buys. Selling is `/card-resale`, and only after the user's yes.
- It never works around a 403 or 429.

## Fine print

- Prices are recent sales averages (TCGplayer market). They are not what you net after marketplace fees, postage and
  grading, and they do not predict the next price. Not financial advice.
- The OPTCG API (https://optcgapi.com) is a free community API, no key needed, English cards, USD market prices
  refreshed about once a day. There is no EUR feed; euro prices are not converted.
- One Piece and the One Piece Card Game are trademarks of Eiichiro Oda / Shueisha / Toei Animation / Bandai Namco Entertainment. Not affiliated with the OPTCG API, TCGplayer, Cardmarket, eBay or any store named.
