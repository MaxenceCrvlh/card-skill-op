---
name: card-collect
description: >-
  Collection Keeper. Keeps your One Piece TCG binder and its value: every card
  and sealed product you own in cards/collection.csv, with what you paid. Looks
  cards up on the OPTCG API (name, set, rarity, printing), values the binder
  from the latest prices card-price recorded, shows gain and loss per item and in
  total, your top cards, and how much of a set you own. Unpriced items are
  listed, never guessed. Use when the user says "add this card", "what's my
  binder worth", "my collection", "how much am I up", "my top cards", "how much
  of Romance Dawn do I have", or "export my collection".
argument-hint: "[add ITEM --cost N | value | top 10 | set SET_ID]"
---

# card-collect

The Collection Keeper is the record of what you own. card-snipe adds what it
buys as `incoming`; you add the rest. Everything else in the pack reads this
file: card-price tracks the prices of what is in it, card-resale checks it for
sell signals, card-ship looks up names from it.

`${CLAUDE_SKILL_DIR}` below is this skill's folder (where this SKILL.md lives).

```bash
python3 "${CLAUDE_SKILL_DIR}/binder.py" add OP01-121 --cost 95 --bought-on 2026-04-18 --store eBay
python3 "${CLAUDE_SKILL_DIR}/binder.py" add sealed/op18-booster-box --qty 2 --cost 110 --name "OP-18 The Dominance of God Booster Box"
python3 "${CLAUDE_SKILL_DIR}/binder.py" add OP01-120 --cost 1400 --grade "PSA 10"
python3 "${CLAUDE_SKILL_DIR}/binder.py" list [--status held]
python3 "${CLAUDE_SKILL_DIR}/binder.py" value
python3 "${CLAUDE_SKILL_DIR}/binder.py" top 10 [--by gain]
python3 "${CLAUDE_SKILL_DIR}/binder.py" set OP-01 [--missing]
python3 "${CLAUDE_SKILL_DIR}/binder.py" export --csv binder.csv
```

Every command takes `--dir` (default `cards`), `--json` and `--today YYYY-MM-DD`.

## What it reads and writes

| file | what |
| --- | --- |
| `cards/collection.csv` | `item_id,name,kind,set,variant,qty,cost_each,bought_on,store,grade,status,sold_on,sold_price,note`; status `incoming`, `held`, `listed`, `sold` |
| `cards/prices.csv` | read only: the latest USD price per item (card-price writes it) |
| `cards/cache/` (`collect-*.json`) | OPTCG API card and set responses, kept 7 days |

## The rules

- **Ids.** An OPTCG card id for singles (`OP01-121`), `sealed/<slug>` for
  sealed product (`sealed/op18-booster-box`). Find a card's id with /card-rarity
  or on the OPTCG API / Bandai's card list at en.onepiece-cardgame.com/cardlist/.
- **Lookup.** `add` reads `https://optcgapi.com/api/sets/card/{id}` (free, no
  key) for the name, set, rarity and printing. The printing is named the way
  card-price prices it (`manga`, `parallel`, `regular`), the same names
  card-price uses; when a card has several, it asks for `--variant`.
  Sealed product has no free lookup: give `--name`.
- **Cost** is what you paid each, tax and shipping included.
- **Value** is the newest USD price in `cards/prices.csv`. When one day has
  several sources: `optcg-market`, then `ebay-sold`, then `user`. A graded
  card uses prices whose variant is its grade (`PSA 10`) and is flagged when it
  only has raw prices. Prices over 14 days old are flagged.
- **Gain** = (price - cost each) x qty. Sold rows count as realized gain
  (`sold_price` is per unit), before fees and postage.
- **Set completion** compares what you own (not sold) with the OPTCG API's card
  list for the set (`/sets/{set_id}/`). One Piece sets have no secret rares:
  a set's card count is its distinct card codes.
- **Network**: one door, a card-skill User-Agent, 20 s timeout, cached; it
  stops on HTTP 403 or 429 and never retries around a block. A failed fetch
  falls back to the cache when there is one.

## Steps

1. Adding: run `add` with the id and the cost. Read back what the OPTCG API says
   the card is and check it with the user (name, set, number, printing). Ask for
   the grade if it is slabbed.
2. Prices: run /card-price (`prices.py update`) so every card has a price
   today. Sealed product is priced by hand there, from sold listings.
3. `value` for the whole binder, `top 10` for the highlights. Say plainly what
   is unpriced and what is stale.
4. For a set the user is chasing: `set SET_ID --missing`.

## Example

A real run on 2026-12-16: four `add` commands looked the cards up on the OPTCG
API, then card-price recorded that day's real optcg-market (USD) prices. The
costs and purchase dates are made up for the example; the OP-18 booster box
price ($118.40) is the resale market card-scout found that day.

```
$ binder.py add OP01-121 --cost 95 --bought-on 2026-04-18 --store eBay
Added 1 x Yamato (Parallel) (Romance Dawn, OP01-121, SEC, parallel) at $95 each, held, bought 2026-04-18.

$ binder.py value
item                    name                            qty  cost each      price  (date, source)                     value                   gain
OP01-121                Yamato (Parallel)                1       $95  $100.13  2026-12-16 optcg-market       $100.13        +$5.13 (+5.4%)
OP01-120                Shanks (Manga)                   1    $1,400  $1,532.80  2026-12-16 optcg-market   $1,532.80     +$132.80 (+9.5%)
OP01-060                Doflamingo (Parallel)            1      $180    $200.90  2026-12-16 optcg-market     $200.90       +$20.90 (+11.6%)
sealed/op18-booster-box OP-18 Booster Box                2      $110    $118.40  2026-12-16 ebay-sold           $236.80       +$16.80 (+7.6%)

Priced: 4 rows, cost $1,885.00, value $2,070.63, gain +$185.63 (+9.8%)
Market prices are what copies trade for, not what you would get: fees and postage come off (resale.py fees). Not financial advice.

$ binder.py set OP-01
Romance Dawn (OP-01), released 2025-03-07 per en.onepiece-cardgame.com/products: you own 3 of the set's cards (the set count is its distinct card codes, OP01-001 and up).
Owned: 060 Doflamingo, 120 Shanks, 121 Yamato
Missing: the rest of the set, first 20 (--missing for all):
  001 Zoro, 002 Nami, 003 Usopp, ...
```

## What it never does

- Never guesses a price: no price in `cards/prices.csv` means "unpriced".
- Never marks anything sold: sales go through /card-resale (`resale.py sold`),
  which also writes the ledger.
- Never treats a raw card's price as a graded card's value without saying so.

## Fine print

Values are market prices (USD, TCGplayer market via the OPTCG API), or what
you entered: what copies traded for, not an offer and not what you would net.
Prices move every day. Not financial advice. One Piece card data from the
OPTCG API (optcgapi.com). One Piece and the One Piece Card Game are trademarks of
Eiichiro Oda / Shueisha / Toei Animation / Bandai Namco Entertainment. Not
affiliated with the OPTCG API, TCGplayer, Cardmarket, eBay or any store named.
