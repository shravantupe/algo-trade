import requests

from nifty_mtf_screener import data_sources


def test_load_angel_instruments_falls_back_on_timeout(monkeypatch):
    monkeypatch.setattr(data_sources, "load_nifty_500", lambda: ["RELIANCE", "INFY"])

    def raise_timeout(*args, **kwargs):
        raise requests.Timeout("Read timed out")

    monkeypatch.setattr(requests, "get", raise_timeout)

    instruments = data_sources.load_angel_instruments()

    assert set(instruments) == {"RELIANCE", "INFY"}
    assert instruments["RELIANCE"].symbol == "RELIANCE"
    assert instruments["RELIANCE"].ticker == "RELIANCE.NS"
    assert instruments["RELIANCE"].token == ""
    assert instruments["RELIANCE"].angel_symbol == "RELIANCE-EQ"
