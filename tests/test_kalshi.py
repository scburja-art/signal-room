"""The Kalshi reader, against the real answers saved from Kalshi on 2026-11-11 and 2026-12-13."""
import datetime as dt

import httpx
import pytest

from signal_room import kalshi
from tests.kalshi_fake import FakeKalshi, fixture


def serving(routes: dict) -> httpx.Client:
    def handler(request):
        path = request.url.path.split("/trade-api/v2", 1)[-1]
        if path not in routes:
            return httpx.Response(404, json={})
        body = routes[path]
        return body if isinstance(body, httpx.Response) else httpx.Response(200, json=body)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_only_the_rooms_markets_parse():
    assert kalshi.parse_ticker("KXBTC15M-26NOV111345-45") == ("KXBTC15M", "BTC", "15m")
    assert kalshi.parse_ticker("KXXRP15M-26NOV081630-30") == ("KXXRP15M", "XRP", "15m")
    for other in ("KXBTC-26NOV1117-B74000", "KXDOGE15M-26NOV111345-45", "KXBTC15M", "", None, "kxbtc15m-26nov111345-45"):
        assert kalshi.parse_ticker(other) is None


def test_fee_by_hand():
    assert kalshi.fee(0.85) == 0.01      # 7 x 0.85 x 0.15 = 0.89c, up to 1c
    assert kalshi.fee(0.50) == 0.02      # 1.75c, up to 2c
    assert kalshi.fee(0.72) == 0.02      # 1.41c
    assert kalshi.fee(0.05) == 0.01      # 0.33c
    assert kalshi.fee(0.995) == 0.01     # 0.03c: any fee at all rounds up to a cent
    assert kalshi.cost(0.85) == 0.86
    # Fading a call whose side was bid at 84c: the other side costs 16c + 1c fee, so the fade bar is 83c.
    assert kalshi.fade_bar(0.84) == 0.83
    assert kalshi.fade_bar(None) == 0.0 and kalshi.fade_bar(0.0) == 0.0


def test_a_live_market_as_kalshi_sent_it():
    m = fixture("market_open_2026-12-13.json")["market"]
    book = fixture("orderbook_2026-12-13.json")
    http = serving({f"/markets/{m['ticker']}": {"market": m}, f"/markets/{m['ticker']}/orderbook": book})
    got, live = kalshi.fetch_market(m["ticker"], http), kalshi.fetch_book(m["ticker"], http)
    yes, no = kalshi.quote(got, live, "yes"), kalshi.quote(got, live, "no")
    # The book's best bids: YES 43c for 5,397.06, NO 56c for 6,084.55 (Kalshi sends the lowest first).
    # So YES is offered at 100 - 56 = 44c and NO at 100 - 43 = 57c, each for the other side's bid size.
    assert yes.open and yes.ask == 0.44 and yes.bid == 0.43 and yes.size == 6084.55
    assert no.open and no.ask == 0.57 and no.bid == 0.56 and no.size == 5397.06
    assert yes.open_time == dt.datetime(2026, 12, 13, 23, 30) and yes.close_time == dt.datetime(2026, 12, 13, 23, 45)
    # Kalshi's record of the market, read 5 s before the book, still said 45c and 56c. It is not what is priced.
    assert (m["yes_ask_dollars"], m["no_ask_dollars"]) == ("0.4500", "0.5600")
    assert kalshi.window(got) == kalshi.Window(True, yes.open_time, yes.close_time)
    assert kalshi.result(got) is None                      # still trading: no result
    with pytest.raises(kalshi.VenueError):
        kalshi.quote(got, live, "maybe")


def test_the_book_is_read_whatever_order_it_comes_in_and_an_empty_side_offers_nothing():
    m = fixture("market_open_2026-12-13.json")["market"]
    shuffled = {"yes_dollars": [["0.4300", "7.00"], ["0.0100", "900.00"], ["0.4100", "50.00"]],
                "no_dollars": [["0.5200", "30.00"], ["0.5600", "12.00"], ["0.5500", "80.00"]]}
    q = kalshi.quote(m, shuffled, "yes")
    assert (q.ask, q.bid, q.size) == (0.44, 0.43, 12.0)
    nobody_selling_no = {"yes_dollars": [], "no_dollars": [["0.5600", "12.00"]]}
    q = kalshi.quote(m, nobody_selling_no, "no")
    assert (q.ask, q.bid, q.size) == (None, 0.56, 0.0)      # nothing to buy NO from, though NO is bid
    q = kalshi.quote(m, {"yes_dollars": None, "no_dollars": []}, "yes")
    assert (q.ask, q.bid, q.size) == (None, None, 0.0)
    # A side Kalshi leaves out altogether is an empty side, so long as the other is there.
    q = kalshi.quote(m, {"no_dollars": [["0.5600", "12.00"]]}, "yes")
    assert (q.ask, q.bid, q.size) == (0.44, None, 12.0)
    # A level with nothing in it is not a bid: the best real bids are 41c and 55c, whatever sits above them.
    emptied = {"yes_dollars": [["0.4100", "50.00"], ["0.4300", "0.00"]], "no_dollars": [["0.5600", "0"], ["0.5500", "80.00"]]}
    q = kalshi.quote(m, emptied, "yes")
    assert (q.ask, q.bid, q.size) == (0.45, 0.41, 80.0)
    # Two bids at one price: the size of the first is taken, never their sum (the smaller claim).
    q = kalshi.quote(m, {"yes_dollars": [], "no_dollars": [["0.5600", "4.00"], ["0.5600", "30.00"]]}, "yes")
    assert (q.ask, q.size) == (0.44, 4.0)
    # Prices under a cent are prices: NO bid at 99.3c means YES is offered at 0.7c.
    q = kalshi.quote(m, {"yes_dollars": [["0.0060", "5480.16"]], "no_dollars": [["0.9930", "1006.36"]]}, "yes")
    assert (q.ask, q.bid, q.size) == (0.007, 0.006, 1006.36)


def test_the_two_reads_share_one_time_budget(monkeypatch):
    m = fixture("market_open_2026-12-13.json")["market"]
    t, book, waited = m["ticker"], fixture("orderbook_2026-12-13.json"), {}

    def handler(request):
        path = request.url.path.split("/trade-api/v2", 1)[-1]
        waited[path] = request.extensions["timeout"]["read"]
        return httpx.Response(200, json=book if path.endswith("/orderbook") else {"market": m})
    http = httpx.Client(transport=httpx.MockTransport(handler))
    ticks = iter([100.0, 103.5])                         # the market record took 3.5 of the 5 seconds
    monkeypatch.setattr(kalshi, "_elapsed", lambda: next(ticks))
    got, live = kalshi.fetch_live(t, http)
    assert got == m and live == book["orderbook_fp"]
    assert waited == {f"/markets/{t}": 5.0, f"/markets/{t}/orderbook": 1.5}
    ticks = iter([100.0, 104.9])                         # no time left for the book: it is not asked
    waited.clear()
    with pytest.raises(kalshi.VenueOffline):
        kalshi.fetch_live(t, http)
    assert list(waited) == [f"/markets/{t}"]
    # A market Kalshi knows, with no book to give: an answer the room cannot use, not "no such market".
    ticks = iter([100.0, 100.1])
    with pytest.raises(kalshi.VenueError) as e:
        kalshi.fetch_live(t, serving({f"/markets/{t}": {"market": m}}))
    assert not isinstance(e.value, (kalshi.NoSuchMarket, kalshi.VenueUnreachable))
    ticks = iter([100.0])
    with pytest.raises(kalshi.NoSuchMarket):
        kalshi.fetch_live(t, serving({}))


def test_a_finished_market_as_kalshi_sent_it():
    m = fixture("market_finalized_2026-11-08.json")["market"]
    assert kalshi.result(m) == "no"
    w = kalshi.window(m)
    assert not w.open and w.close_time == dt.datetime(2026, 11, 8, 21, 30)
    q = kalshi.quote(m, {"yes_dollars": [], "no_dollars": []}, "no")
    assert not q.open and q.ask is None and q.bid is None   # an empty book: nothing on offer


def test_a_minute_of_history_as_kalshi_sent_it():
    body = fixture("candles_minute_2026-11-08.json")
    ticker = body["ticker"]
    http = serving({f"/series/KXXRP15M/markets/{ticker}/candlesticks": body})
    # Kakalshi's bet was at 21:16:37 UTC: the minute that ends at 21:17:00.
    c = kalshi.fetch_minute(ticker, dt.datetime(2026, 11, 8, 21, 16, 37), http)
    assert c["end_period_ts"] == 1794172620
    lo, hi, bid_lo, volume = kalshi.minute_range(c, "no")
    assert (lo, hi) == (0.64, 0.927) and volume == 20333.41   # NO was offered between 64c and 93c that minute
    assert bid_lo == pytest.approx(0.61)
    assert kalshi.minute_range(c, "yes")[:2] == (0.086, 0.39)
    # A minute Kalshi has no record of.
    assert kalshi.fetch_minute(ticker, dt.datetime(2026, 11, 8, 23, 0, 0), http) is None


def test_the_open_market_and_the_fee_rule():
    listing = fixture("markets_open_2026-11-11.json")
    series = fixture("series_2026-11-11.json")
    http = serving({"/markets": listing, "/series/KXBTC15M": series})
    m = kalshi.open_market("KXBTC15M", dt.datetime(2026, 11, 11, 18, 31), http)
    assert m["ticker"] == "KXBTC15M-26NOV111345-45"
    assert kalshi.open_market("KXBTC15M", dt.datetime(2026, 11, 11, 18, 46), http) is None   # that window is over
    kalshi._series_ok.clear()
    kalshi.check_fee_rule("KXBTC15M", http)                 # quadratic, multiplier 1: the rule fee() implements
    changed = dict(series["series"], fee_multiplier=2)
    kalshi._series_ok.clear()
    with pytest.raises(kalshi.VenueError):
        kalshi.check_fee_rule("KXBTC15M", serving({"/series/KXBTC15M": {"series": changed}}))
    kalshi._series_ok.clear()


def test_anything_not_understood_fails_safe():
    m = fixture("markets_open_2026-11-11.json")["markets"][0]
    t = m["ticker"]
    good = {"yes_dollars": [["0.5000", "10.00"]], "no_dollars": [["0.4900", "10.00"]]}
    for broken in ({**m, "close_time": "later"}, {k: v for k, v in m.items() if k != "status"}):
        with pytest.raises(kalshi.VenueError):
            kalshi.quote(broken, good, "yes"), kalshi.quote(broken, good, "no")
        with pytest.raises(kalshi.VenueError):
            kalshi.window(broken)
    for bad in ({"yes_dollars": [["soon", "10.00"]], "no_dollars": []},          # not a price
                {"yes_dollars": [["1.7", "10.00"]], "no_dollars": []},           # out of range
                {"yes_dollars": [["0.5000", "many"]], "no_dollars": []},         # not a size
                {"yes_dollars": [["0.5000"]], "no_dollars": []},                 # a level with no size
                {"yes_dollars": "0.5000", "no_dollars": []},                     # not a list
                {"yes_dollars": [["0.5000", "-3.00"]], "no_dollars": []},        # a negative size
                {"yes_dollars": [["1.0000", "10.00"]], "no_dollars": []},        # a bid at a dollar
                {"yes_dollars": [["0.0000", "10.00"]], "no_dollars": []},        # a bid at nothing
                {"yes_dollars": [["0.5000", "10.00", "x"]], "no_dollars": []},   # a level with a third field
                {}, {"bids": []},                                                # neither side in it
                {"yes_dollars": [["0.5000", "10.00"]], "no_dollars": [["0.5000", "10.00"]]},   # bids add to a dollar
                {"yes_dollars": [["0.6000", "10.00"]], "no_dollars": [["0.4500", "10.00"]]}):  # crossed
        with pytest.raises(kalshi.VenueError):
            kalshi.quote(m, bad, "yes"), kalshi.quote(m, bad, "no")
    with pytest.raises(kalshi.NoSuchMarket):
        kalshi.fetch_book(t, serving({}))
    with pytest.raises(kalshi.VenueUnreachable):
        kalshi.fetch_book(t, serving({f"/markets/{t}/orderbook": httpx.Response(503, text="busy")}))
    for not_a_book in ({}, {"orderbook": {"yes": [], "no": []}}, {"orderbook_fp": []}):
        with pytest.raises(kalshi.VenueError):
            kalshi.fetch_book(t, serving({f"/markets/{t}/orderbook": not_a_book}))
    with pytest.raises(kalshi.NoSuchMarket):
        kalshi.fetch_market(t, serving({}))
    with pytest.raises(kalshi.VenueError):
        kalshi.fetch_market(t, serving({f"/markets/{t}": httpx.Response(500, text="oops")}))
    with pytest.raises(kalshi.VenueError):
        kalshi.fetch_market(t, serving({f"/markets/{t}": httpx.Response(200, text="<html>")}))
    with pytest.raises(kalshi.VenueError):
        kalshi.fetch_market(t, serving({f"/markets/{t}": {"market": {**m, "ticker": "SOMETHING-ELSE"}}}))
    with pytest.raises(kalshi.VenueError):
        kalshi.result({**m, "status": "finalized", "result": "scalar"})
    with pytest.raises(kalshi.VenueError):
        kalshi.minute_range({"volume_fp": "1.00", "yes_bid": {}, "yes_ask": {}}, "yes")
    fake = FakeKalshi()
    fake.down = True
    with pytest.raises(kalshi.VenueError):
        kalshi.fetch_market(t, fake.client())
