# The Card skill — One Piece TCG

11 Claude skills that find the rarest One Piece Card Game drops, track where they're in stock, line up your order the second they release, and resell at the peak. Nothing is bought or sold without your yes.

Free, MIT, no signup, no API key. The tools are plain Python that read public
data: card prices from the OPTCG API (TCGplayer market, USD), Bandai's official
English site, store pages, and your own files.

One finds the rarest upcoming One Piece card drops. Another finds where they're
available. One gets them on release for you: it is on the page before the drop,
fills the cart, and stops at the last button for your yes. And the craziest one
is the resale skill. Every week it scans the upcoming drops, lines up the ones
worth buying, watches what you hold, and tells you when to sell: on the way
down from the peak, with the listing already drafted.

And nothing is bought, listed or sold until you say yes. No bots: no CAPTCHA
tricks, no queue tricks, one account, the store's limits.

## Install

Paste this into Claude:

```
https://github.com/MaxenceCrvlh/card-skill-op

install skill
```

Or as a plugin, in Claude Code:

```
/plugin marketplace add MaxenceCrvlh/card-skill-op
/plugin install card-skill-op@card-skill-op
```

Claude Code namespaces plugin skills, so installed as a plugin they show up as
`/card-skill-op:card-scout` and so on. Copy the folders instead if you want plain
`/card-scout`:

```bash
git clone https://github.com/MaxenceCrvlh/card-skill-op.git
cp -r card-skill-op/card-* ~/.claude/skills/
```

Project-local instead of global: copy the same folders into your repo's
`.claude/skills/`. No Claude Code at all? Paste any single `SKILL.md` at the
top of a chat and it runs as a mode. You lose the Python tools, but the method
works.

The tools need Python 3.8 or newer. Nothing to pip install. Your rules live in
`cards/config.json`: copy `card-budget/config.example.json` there and make every
number yours. Buying and selling in a store happens in your own browser, signed
in by you, through Claude in Chrome.

## The eleven

| command | job | what it does |
| --- | --- | --- |
| `/card-scout` | Drop Scout | Researches the upcoming drops (official Bandai news first, every drop with a source), scores each 0-100 on what makes sealed product scarce, and flags the ones worth it. Spots new sets on the OPTCG API. |
| `/card-stock` | Stock Finder | Checks every store page you watch, one polite request each, and reads the store's own availability and price. Pages it can't read, Claude checks in your browser. |
| `/card-snipe` | Release Sniper | Plans the order, has you on the page before the drop, fills the cart, and stops at "Place order" until you type yes for that exact order and total. |
| `/card-resale` | Resale | The Monday run: proposes this week's buys inside your budget, checks everything you hold against its price history, says hold or sell, drafts the listing, works out the fees. |
| `/card-price` | Price Tracker | Logs optcg-market (TCGplayer market, USD) prices for every card you watch, once a day, plus sealed and sold prices you add. Sparklines, SVG charts, biggest movers. |
| `/card-grade` | Grader | Measures centering from a photo against PSA's and CGC's published limits, walks corners, edges and surface, and works out whether grading is worth the fee. |
| `/card-rarity` | Rarity Checker | Ranks a set's chase cards by market price, flags the manga and parallel printings, and works out the expected value of a pack. |
| `/card-collect` | Collection Keeper | Your binder: what you own, what you paid, what it's worth today, gain or loss, set completion. |
| `/card-fake` | Fake Spotter | Scores a listing's risk with every red flag and why, checks whether a card number can exist in its set, and walks the card-in-hand checks. |
| `/card-ship` | Shipper | Picks the right way to ship each sale (envelope, bubble mailer, box, signature), prints the packing checklist, and tracks what's due. |
| `/card-budget` | Budget Keeper | Your monthly limit, per-item cap and per-product quantity. Every buy is checked before it is lined up. |

## How to use it

Everything lands in a `cards/` folder in your project, and each skill reads
what the last one wrote:

```
scout -> stock -> budget -> snipe                    (get it on release)
resale weekly = scout + budget -> proposals -> snipe (the Monday run)
price -> resale peak -> resale list -> ship          (sell at the peak)
rarity / grade / fake / collect                      (know what you hold)
```

An example, with real data from 16 December 2026:

1. **`/card-scout`** "what's dropping?" It reads the announcements and writes
   `cards/drops.json`: the OP-19 booster box, out 5 March 2027 (confirmed on
   en.onepiece-cardgame.com), EB-06 on 29 January 2027, and the ST-38 starter
   deck on 18 December 2026. Nothing clears your bar of 75, so nothing is
   worth buying this week. Most weeks the answer is no. That is the point.
2. **`/card-rarity`** "what are the chase cards in OP-01 Romance Dawn?"
   Shanks (Parallel) (Manga) (OP01-120) at $1,532.80 market, Zoro (Parallel)
   (OP01-001) $644.09, Doflamingo (Parallel) (OP01-060) $200.90, Yamato
   (Parallel) (OP01-121) $100.13 — the parallel and manga printings are where
   the money is (manga Shanks $1,532.80 vs regular $4.18). A $4.99 pack is
   worth about half its price on average on community pull-rate estimates.
3. **`/card-stock`** checks the pages you watch, one request each: GameStop out
   of stock at $99.99, Walmart in stock at $115.95 (probably a third-party
   seller), Miniature Market out of stock. Target builds its page in
   JavaScript and another store answered "too many requests", so those two
   are marked unknown and Claude looks at them in your browser instead.
4. **`/card-budget`** and **`/card-snipe`** for the ST-38 starter deck
   ($11.99, out 18 December 2026): two decks PASS at $25.90 with 8 % tax,
   $267.62 left of a $300 month. Three are blocked: "quantity: 3 is over your
   max of 2 per product". The order is READY and your yes line is
   "yes, buy 2 for $25.90". "sure, go for it" is not a yes for that order and
   is refused.
5. **`/card-price`** logs prices every day from the OPTCG API. The Yamato
   parallel (OP01-121) traded at $100.13 on 2026-12-16 — watch it with
   `prices.py chart OP01-121`.
6. **`/card-resale`** on a held Shanks (Parallel) (Manga) OP01-120 bought at
   $900 (the price history before today is an example): it peaked at $1,800.00
   and is now $1,532.80, down 14.8 % from the high, past your 8 % trail and
   over your 30 % minimum gain. SELL. On eBay the fees are about $203, you get
   about $1,329, roughly $429 profit. It drafts the listing; you say yes
   before anything is posted.
7. **`/card-ship`** for that sale: over $750, so eBay wants signature
   confirmation. Penny sleeve, toploader, team bag, cardboard, bubble mailer,
   tracked.

Set the Monday run once, as a scheduled task in your Claude app (or `/schedule`
in Claude Code). A scheduled run has nobody to say yes, so it only proposes
and reports. You approve the buys and the listings when you read it.

## The tools

All standard-library Python. The network tools are polite about it: one
honest user agent, a cache in `cards/cache/optcg/`, and they stop on
"too many requests" instead of working around it.

```bash
python3 card-scout/scout.py sets                                   # newest sets on the OPTCG API, NEW ones flagged
python3 card-scout/scout.py score                                  # score every drop in cards/drops.json
python3 card-stock/stock.py check                                  # every page in cards/watch.json
python3 card-snipe/snipe.py ready                                  # release time, T-minus, checklist, yes line
python3 card-resale/resale.py weekly                               # the Monday run
python3 card-resale/resale.py peak OP01-120                        # hold or sell
python3 card-resale/resale.py fees --price 1532.80 --market tcgplayer # what you keep
python3 card-price/prices.py update                                # today's OPTCG prices for everything you watch
python3 card-price/prices.py chart OP01-120 --svg shanks.svg       # a price chart
python3 card-grade/grade.py centering --front 41 34 38 36          # 55/45? which grade it allows
python3 card-rarity/chase.py set OP-01 --top 10                    # the chase cards
python3 card-rarity/chase.py ev OP-01 --rates card-rarity/rates.example.json --pack-price 4.99
python3 card-collect/binder.py value                               # what your binder is worth
python3 card-fake/fakecheck.py number "OP01-121" --set OP-01       # can this card exist?
python3 card-ship/ship.py pack --value 1532                        # how to ship it
python3 card-budget/budget.py status                               # spent, left, profit
```

```bash
python3 -m unittest discover -s tests -v
```

The tests run offline, on small fixtures cut from real OPTCG API responses and
real store pages.

## Fine print

**Not financial advice.** This is software that reads public data and does
arithmetic. Sealed product and cards can fall below what you paid, and many
do. The peak is only known afterwards: the resale rule sells on the way down
from the high, by a trailing rule you set. It cannot see the future. Only
spend money you can afford to lose.

**Nothing is bought, listed or sold without your yes.** Claude can fill a cart
or a listing form in your own browser, then it stops at the last button and
asks: the item, the quantity, the store and the total. Your yes is recorded
word for word. You sign in and save your own payment and address at the store.
Claude never types card numbers, passwords or one-time codes.

**No bots.** It never solves or skips a CAPTCHA, never jumps or multiplies a
queue, uses one account and one address, keeps to each store's per-customer
limit, and refreshes no faster than your setting. Big drops sell out in
seconds; sometimes it will miss. Check each store's terms.

**The data comes from free public sources.** Card prices come from the OPTCG
API (optcgapi.com), which carries TCGplayer market prices in USD — there is no
EUR feed for One Piece. No free source has sealed prices, so those come from
you or from sold listings Claude reads with you. Release dates come from
Bandai's official English site (en.onepiece-cardgame.com) and they move. Check
anything that matters before you act on it.

**Fees and postage change.** The eBay and TCGplayer fee and shipping rules in
`card-resale/fees.json` and `card-ship/rules.json` were checked on 16 December
2026, with their sources. Check them again before you rely on them.

**Grades and fakes are estimates.** Centering only caps a grade; the grader
judges the whole card. A high fake-risk score is a reason to walk away; a low
one is not a guarantee. Buy where there is buyer protection.

One Piece and the One Piece Card Game are trademarks of Eiichiro Oda /
Shueisha / Toei Animation / Bandai Namco Entertainment. This project is not
affiliated with the OPTCG API, TCGplayer, Cardmarket, eBay or any store named.

## Files

```
card-scout/    SKILL.md, scout.py, drops.example.json
card-stock/    SKILL.md, stock.py
card-snipe/    SKILL.md, snipe.py
card-resale/   SKILL.md, resale.py, fees.json
card-price/    SKILL.md, prices.py
card-grade/    SKILL.md, grade.py, standards.json
card-rarity/   SKILL.md, chase.py, rates.example.json
card-collect/  SKILL.md, binder.py
card-fake/     SKILL.md, fakecheck.py
card-ship/     SKILL.md, ship.py, rules.json
card-budget/   SKILL.md, budget.py, config.example.json
tests/         unittest suite + offline fixtures
```

MIT. Made by [MaxenceCrvlh](https://github.com/MaxenceCrvlh).
