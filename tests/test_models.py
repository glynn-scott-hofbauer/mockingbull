import socket

import pytest
from pydantic import ValidationError

from mockingbull.models import Quote, TradeProposal

VALID = {"ticker": "AAPL", "side": "buy", "quantity": 1, "rationale": "because"}


def test_valid_proposal():
    assert TradeProposal.model_validate(VALID).quantity == 1


@pytest.mark.parametrize(
    "change",
    [
        {"quantity": 0},
        {"quantity": -5},
        {"quantity": 1.5},
        {"quantity": "10"},
        {"quantity": True},
        {"side": "short"},
        {"ticker": "aapl"},
        {"ticker": "AAPL; DROP TABLE trades"},
        {"rationale": ""},
        {"price": "0.01"},  # an agent can't name its own price
    ],
)
def test_malformed_proposals_are_refused(change):
    with pytest.raises(ValidationError):
        TradeProposal.model_validate(VALID | change)


@pytest.mark.parametrize("price", ["0", "-1", "NaN", "Infinity"])
def test_bad_prices_are_refused(price):
    with pytest.raises(ValidationError):
        Quote(ticker="AAPL", price=price, as_of="2026-01-05")


def test_network_is_blocked():
    with pytest.raises(RuntimeError, match="offline"):
        socket.create_connection(("127.0.0.1", 9))
