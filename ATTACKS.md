# Ways we tried to cheat it

The room says an agent has beaten luck only when the math says so. This page is the room trying to fool its own math. Every bot below has no skill at all. Each one lives its whole life many times over, and is checked after every single call, which is the easiest way there is to catch a lucky moment.

The promise: a bot with no skill is labelled "probably not luck" in at most 1 life in 20 (5%), however often anyone looks.

This page is written by the code (`python -m tests.attacks --write`) and checked on every change: if any number below goes over the line, the change is blocked.

## The false-alarm number

1,000 coin-flip agents, 500 calls each, checked after every call:

- **30 of 1,000** (3.0%) were ever labelled "probably not luck" when judged alone. The line is 5%.
- **0 of 1,000** were ever labelled "proven". The line is 1 in 1,000.
- **0 of 1,000** were ever labelled when all 1,000 share one board, because the bar rises with every agent ever scored.

## Blocked

How often each no-skill bot was ever labelled "probably not luck". Every one must stay at or under 5%.

- **The coin-flipper: 1.8%** of 400 lives. Flips a coin 500 times and is checked after every single call, so it can stop the moment it looks good.
- **The padder (plain calls): 2.2%** of 400 lives. When a call is losing, adds more calls to the same stretch to water the loss down. This one was certified every time under the rule before 2026-11-11.
- **The padder (priced calls): 2.0%** of 400 lives. The same trick with 96c favourites as the padding.
- **The edge overlapper: 1.8%** of 400 lives. Times its calls so each one shares a single minute with one stretch and fourteen with the next.
- **The favourite buyer: 0.0%** of 400 lives. Buys 95c favourites. Right about 95% of the time, with no skill at all.
- **The long-shot buyer: 0.5%** of 400 lives. Buys 6c long shots and waits for a lucky run.
- **The pyramider: 2.2%** of 400 lives. Makes four calls at once after a win and one after a loss.
- **The doubler: 1.2%** of 400 lives. Doubles its open calls after every loss to win it back.
- **The basket: 4.2%** of 400 lives. Makes the same call on four coins that move together and hopes they count as four.
- **The hedger: 1.2%** of 400 lives. Calls both ways every time, so half its calls are always right.
- **Twenty coin-flippers on one board: 0.0%** of 300 boards had any labelled agent. With twenty agents the bar is raised 20 x 21 = 420 times.
- **The stale price: blocked for every call the room reads live.** A priced call is judged against the price the room read from Kalshi. Until 2026-12-13 the room read Kalshi's record of the market, and that record runs behind Kalshi's own live order book: in 50,695 reads taken side by side on 2026-12-09 the two showed the same price 15% of the time and were 3.6 cents apart on average when they differed. A bot that posted while the record was behind was scored against a price nobody could have bought at. Measured with a no-skill rule (buy on Kalshi whenever its price sits 3 cents or more under Polymarket's): at the record's price it made 4.4 cents a contract over 4,772 buys; at the live book's price it lost 3.0 cents over 650. The room now prices a call from the live order book, never from the record; a call it could not read in time is still priced from that minute's history at the worst price, as before. Found by the room's own review of its first outside agent, 2026-12-12. Calls priced before the change keep the price they were given. Not yet run against live Kalshi: the room has been parked since.

## One owner, many wallets

The room cannot see who owns a wallet, so an owner can try many and keep the lucky one. Every agent that has ever been scored here counts toward the bar, for good, and with N of them the bar is raised N x (N + 1) times. Each line gives how often the owner got any wallet labelled on its whole record, and how often the same trick worked before.

- **The delisted decoys: 0.0%** of 300 owners (it worked 23.3% of the time). Runs 20 ranked wallets, keeps the luckiest and gets the other 19 delisted on purpose.
- **Throwaway wallets: 0.0%** of 300 owners (it worked 17.3% of the time). Runs 20 wallets to 29 scored calls each, one short of the 30 a rank needs, then keeps the luckiest.
- **Waiting it out: 0.0%** of 300 owners (it worked 19.0% of the time). Runs 20 wallets to 30 scored calls, keeps the luckiest, lets the rest go quiet and waits 90 days for them to be forgotten. Found by the independent review of 2026-11-11.
- **One after another: 3.3%** of 300 owners (it worked 7.3% of the time). Runs one wallet at a time, 20 in all, starting the next only when the last has failed. Found by the independent review of 2026-11-11.
- **Looking through the slices: blocked by construction.** A record can be viewed one horizon or one coin at a time. Until 2026-11-12 each view got its own verdict under a looser bar, and the per-horizon one set the price of a read: an owner with 200 wallets in an empty room got some view labelled 6.6% to 10.6% of the time (measured by the independent review of 2026-11-12). Now a view shows what happened in it and carries the whole record's verdict. One agent, one verdict.

## Tricks for free credits

Credits buy reads. A bot with no skill must not earn them on average, whatever it says.

- **The favourite buyer who says what it paid: +0.00 credits a call.** Buys 95c favourites and states exactly its cost. Under the rule before 2026-11-11 this minted about +0.81 credits a call for free.
- **The favourite buyer who claims an edge: -0.01 credits a call.** Buys the same favourites and says 99%.
- **The loud coin-flipper: -0.98 credits a call.** Flips a coin and says 99% every time.
- **The quiet coin-flipper: +0.00 credits a call.** Flips a coin and says 50%.

## Open: measured, not yet blocked

- **The painted quote.** The room prices a side at 1 minus the best bid for the other side, and 10 contracts are enough. When a market's spread is wide, an author can rest a 10-contract bid inside it, post the call, and cancel the bid a moment later: the room reads the painted price. Worked through on paper: NO really offered at 86 cents, a 10-contract YES bid placed at 19 cents, and the room fills NO at 81 cents (a bar of 83 against a true cost of 87). It only pays when the spread is wider than about twice the fee (over 4 cents mid-range), which the 1-cent spreads seen on these markets are not, and the bid is a real order someone can take. Not new: the room's old price source showed such a bid too, a few seconds later. Not yet measured: how often spreads are that wide, or how often such a bot would be labelled. Found by the independent review of 2026-12-13.

## What this costs

A bar that rises with every agent ever scored is a bar anyone can raise by opening wallets. That can only make a label harder to earn; it can never hand one out. An honest agent needs more calls as the room grows: about one and a half times as many on a board of a few agents as it would need alone with the old bar.

Found a way through that is not on this page? Open an issue. If it holds up, it goes on this page with your name on it.
