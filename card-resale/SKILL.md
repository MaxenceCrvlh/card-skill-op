---
name: card-resale
description: >-
  Resale. Scans the upcoming One Piece TCG drops every week and proposes the
  ones worth buying, sized to your budget, so /card-snipe can get the pack on
  release with your yes. Checks everything you hold against its price history
  with a trailing rule and says hold or sell now: it sells on the way down
  from the peak, after the high. Works out eBay and TCGplayer fees, drafts the
  listing and records the sale. Use when the user says "what should I buy this
  week", "is it time to sell", "resell this", "list my Shanks", "what will I
  net", "set up the Monday run", or "it sold".
argument-hint: "[weekly | peak ITEM | fees --price N | list ITEM | posted ITEM | sold ITEM]"
---

# card-resale

Resale is the loop: every Monday it reads the drops card-scout scored, writes
the ones worth buying into `cards/orders.json` as proposals, and checks each
thing you hold for a sell signal. It drafts the listing when it is time. It
never buys, lists or sells anything itself: /card-snipe asks your yes at the
store, and you press the last button on the marketplace.

`${CLAUDE_SKILL_DIR}` below is this skill's folder (where this SKILL.md lives).

```bash
python3 "${CLAUDE_SKILL_DIR}/resale.py" weekly                    # the Monday run
python3 "${CLAUDE_SKILL_DIR}/resale.py" peak OP01-120             # hold or sell, with the numbers
python3 "${CLAUDE_SKILL_DIR}/resale.py" fees --price 1532.80 --cost 1100 [--market tcgplayer]
python3 "${CLAUDE_SKILL_DIR}/resale.py" list OP01-120             # draft -> cards/listings/op01-120.json
python3 "${CLAUDE_SKILL_DIR}/resale.py" posted OP01-120           # after the user posted it
python3 "${CLAUDE_SKILL_DIR}/resale.py" sold OP01-120 --price 1532.80 --order-ref N [--fees 203.50]
```

Every command takes `--dir` (default `cards`), `--json` and `--today YYYY-MM-DD`.

Item ids: an OPTCG card id for a single (`OP01-120`, `OP01-121`), `sealed/<slug>`
for sealed product (`sealed/op19-booster-box`).

## What it reads and writes

| file | what |
| --- | --- |
| `cards/drops.json` | the drops and their `worth_it`, `score`, `why` (card-scout) |
| `cards/stock.json`, `cards/watch.json` | where a drop is sold and at what price (card-stock), if known |
| `cards/config.json` | `resale.*` (rule below), `budget.*`, `scout.horizon_days`, `scout.worth_it_score`, `ship.handling_days`; missing keys use the defaults shown |
| `cards/ledger.csv` | read for the budget; `sold` adds a `sell` and a `fee` row |
| `cards/orders.json` | `weekly` adds `proposed` orders, `from: card-resale` |
| `cards/collection.csv`, `cards/prices.csv` | what you hold and its price history (card-collect, card-price) |
| `cards/listings/<slug>.json` | `list` writes the draft; `posted` and `sold` update its status |
| `cards/cache/optcg/` | OPTCG API responses cached by card-collect (names, sets, rarities for listing titles) |
| `fees.json` (this folder) | the marketplace fees, with sources and the date checked |

It needs `../card-budget/budget.py` (folders side by side). If it is missing,
`weekly` says "run /card-budget" and stops before writing anything.

## The rules

**Weekly.** Drops with `worth_it` true that release between today and
today + `scout.horizon_days` (90). Quantity starts at
`budget.max_qty_per_product` (2), or the drop's `limit_per_customer` if lower,
and steps down until card-budget's `check_purchase` passes for the month of
the release, counting every open order (proposed, ready, confirmed) as spent.
A drop that already has an order is never proposed twice. Drops under the bar
are listed as WATCHING with their score.

**Peak (the trailing rule).** From `cards/prices.csv`, one source (the one
with the most points, usually `optcg-market`, the OPTCG API's USD market price)
and only prices since you bought it:

- SELL when the latest price is at least cost x (1 + `min_gain_pct`/100)
  (default +30%), AND it has fallen at least `trail_pct` (default 8%) from its
  running high, AND there are at least `min_points` (default 4) prices.
- Otherwise HOLD, with the high so far and the trigger price.
- Items held `max_hold_days` (default 365) or longer are flagged for review.

**The peak is only known afterwards.** Nobody knows a price was the top until
it falls. This rule sells on the way down, `trail_pct` under the high, so it
always sells below the top. A price that drops straight through your floor
does not trigger it: that call is yours.

**Fees** (`fees.json`, checked 2026-12-02, check current). eBay US, no Store,
trading cards: 13.25% of the total sale (item, shipping and the buyer's sales
tax) up to $7,500, 2.35% above, plus $0.40 per order ($0.30 at $10 or less),
https://www.ebay.com/help/selling/fees-credits-invoices/selling-fees?id=4822.
TCGplayer Level 1-4 seller: 10.75% of the subtotal, capped at $75 per
product, plus 2.5% of the order total + $0.30,
https://help.tcgplayer.com/hc/en-us/articles/201357836-TCGplayer-Fees.

## Schedule the Monday run

Set it up once as a recurring task: in the user's Claude app, a scheduled
task, or `/schedule` in Claude Code. Every Monday at 8:00 AM, with a prompt like:

> Run /card-scout to refresh the drops, /card-price to update prices, then
> /card-resale weekly. For each new proposal run /card-stock to find where it
> is sold and /card-snipe to plan it. Send me the report. Do not buy, list or
> sell anything.

A scheduled run has nobody to say yes, so it only proposes and reports.

## Steps

1. Run `weekly` and give the user the report in plain words: what is worth
   buying and why (the drop's `why`), what to hold, what to sell now.
2. For each proposal: /card-stock to find stores, then /card-snipe
   (`snipe.py plan --from-order ID`). Buying happens there, with a yes for
   that exact order.
3. For a SELL: `fees --price P --cost C` to show what they would net on eBay
   and TCGplayer. Ask whether they want to sell. Not a recommendation.
4. If yes: `list ITEM` and show the draft. The user adds their own photos and
   sets the condition. Claude may fill the listing form in the user's own
   browser and stops at the last button: the user presses it, or types yes
   for this exact listing (item, price, marketplace). Then `posted ITEM`.
5. When it sells: `sold ITEM --price P --order-ref N` (use `--fees` with the
   real invoice when known), then /card-ship: `ship.py log`.

## Example

A real run on 2026-12-07 (Monday) with card-scout's drops and an example
binder. The 2026-12-02 prices are real OPTCG API market prices in USD
(Shanks OP01-120 manga $1,532.80, Yamato OP01-121 parallel $100.13); every
earlier price is made-up example history, and so are the costs. card-scout
scored nothing over 75 this week:

```
WORTH BUYING: 0 new proposals in cards/orders.json (nothing is bought until you say yes)
  none this week
WATCHING (upcoming, scored under your 75-point bar by card-scout)
  OP-19 Booster Box (36 packs), releases 2027-03-05: score 43
  EB-06 Special Booster, releases 2027-01-29: score 30
  ST-38 Starter Deck, releases 2026-12-18: score 12

SELL NOW (the trailing rule fired)
  OP01-120 Shanks (manga): $1,532.80 on 2026-12-02, high $1,890.00 on 2026-10-20, down 18.9%; cost $1,100, +39.3%
     next: resale.py fees --price 1532.80, then resale.py list OP01-120
HOLD
  ... (Yamato OP01-121 parallel and Doflamingo OP01-060 parallel: only 2 price points each, the rule needs 4)
  OP01-121 Yamato (parallel): $100.13 on 2026-12-02 (+43.0%), high so far $100.13, trigger $92.12, floor $91.00
     high so far $100.13 (2026-12-02); it sells if the price falls to $92.12 (8% under the high)
CHECK
  OP01-001: held 645 days, past your 365-day max_hold_days: review it (sell, or keep it and say why)
```

The same run with the test drops file, where one score is set by hand,
shows what a proposal looks like (it lands in `cards/orders.json` as `proposed`):

```
  1. ST-38 Starter Deck, releases 2026-12-18 (o-2026-12-18-1)
     2 x $11.99 (store not checked yet: run /card-stock), budget PASS: $25.90 incl. tax, $274.10 left that month
```

What the manga Shanks would net (`fees --price 1532.80 --cost 1100`):

```
  final value fee, 13.25% of $1,532.80                          $203.10
  per-order fee (order over $10)                                  $0.40
  you get                                                     $1,329.30
  profit on $1,100 cost, before postage (+20.8%)                $229.30
Same sale on TCGplayer: fees $113.62, you get $1,419.18.
```

The draft (`list OP01-120`): title (43/80) "Shanks 120 Romance Dawn SEC
One Piece TCG", condition "Ungraded (set the card condition after you look
at it)", shipping "bubble mailer, tracked package service, signature
confirmation" (eBay protects orders of $750 or more only with signature
confirmation), status `draft`.

## What it never does

- Never buys, lists or sells. Proposals go through /card-snipe and a yes;
  listings go up only when the user presses the button or says yes for that listing.
- Never runs a purchase or a listing from a scheduled task.
- Never promises a price, a peak or a profit, and never calls a sale a recommendation.
- Never types passwords, card numbers or one-time codes.

## Fine print

Not financial advice. Prices fall too: sealed product can fall below retail,
and a card that ran up can fall back. The trailing rule cannot see the future;
it only reacts to prices already recorded. Market price is what copies traded
for (OPTCG API market price, USD, TCGplayer market), not what you will net:
fees and postage come off, and your own invoice wins over `fees.json`. There is
no euro feed for One Piece cards here; USD only. One Piece and the One Piece
Card Game are trademarks of Eiichiro Oda / Shueisha / Toei Animation / Bandai
Namco Entertainment. Not affiliated with the OPTCG API, TCGplayer, Cardmarket,
eBay or any store named.
