from swapguard.rules import verdict

OK = {"in_usd": 100.0, "out_usd": 99.5, "out_price_known": True, "price_impact_pct": 0.1,
      "out_liquidity_usd": 1_000_000, "out_freeze_authority": None, "out_permanent_delegate": False}


def test_clean_swap_allowed():
    v = verdict(OK)
    assert v["decision"] == "allow" and v["gap_pct"] == -0.5


def test_bad_quote_blocked_and_warned():
    assert verdict({**OK, "out_usd": 94.0})["decision"] == "block"
    assert verdict({**OK, "out_usd": 98.0})["decision"] == "warn"


def test_thin_liquidity_and_impact():
    assert verdict({**OK, "out_liquidity_usd": 5_000})["decision"] == "block"
    assert verdict({**OK, "out_liquidity_usd": 20_000})["decision"] == "warn"
    assert verdict({**OK, "price_impact_pct": 2.5})["decision"] == "warn"


def test_authorities():
    assert verdict({**OK, "out_freeze_authority": "X"})["decision"] == "warn"
    assert verdict({**OK, "out_permanent_delegate": True})["decision"] == "block"
    v = verdict({**OK, "out_freeze_authority": "X", "out_known_issuer": "Circle (USDC)"})
    assert v["decision"] == "allow" and v["reasons"][0]["level"] == "info"


def test_unpriced_token_blocked():
    assert verdict({**OK, "out_price_known": False, "out_usd": None})["decision"] == "block"
