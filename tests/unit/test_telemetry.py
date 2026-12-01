import json
import logging
from decimal import Decimal
from types import SimpleNamespace

import pytest

from operations.logging import SafeJsonFormatter, safe_event
from operations.usage import token_usage, usage_cost

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("secret", ["key", "session", "email@example.test", "quote", "prompt"])
def test_log_formatter_drops_message_exception_and_extra(secret):
    record = logging.LogRecord(
        "test", logging.ERROR, "private", 1, secret, (), (ValueError, ValueError(secret), None)
    )
    record.measurement = {
        "phase": "provider",
        "mode": "replay",
        "status": "error",
        "duration_ms": 4,
        "document": secret,
        "workspace": secret,
        "prompt": secret,
    }
    output = SafeJsonFormatter().format(record)
    assert secret not in output
    assert set(json.loads(output)) == {"phase", "mode", "status", "duration_ms"}


@pytest.mark.parametrize(
    "data",
    [
        None,
        "private",
        {},
        {"phase": []},
        {"phase": "private"},
        {"phase": "parse", "mode": "private", "status": "success"},
    ],
)
def test_invalid_labels_are_redacted(data):
    assert safe_event(data) == {"event": "redacted"}


@pytest.mark.parametrize(
    "duration", [None, -1, float("nan"), float("inf"), True, "secret", 10**400]
)
def test_invalid_duration_is_unknown_not_zero(duration):
    assert "duration_ms" not in safe_event(
        {"phase": "provider", "mode": "live", "status": "unknown", "duration_ms": duration}
    )


def test_unknown_and_cached_usage_costs_are_not_estimates():
    assert token_usage(SimpleNamespace()) == (None, None, None)
    price = {"input_per_million": "1", "output_per_million": "2"}
    assert usage_cost(None, None, None, price) is None
    assert usage_cost(100, 20, 0, price) == Decimal("0.000140000")
    assert usage_cost(100, 20, 30, price) is None
    assert usage_cost(100, 20, 30, {**price, "cached_input_per_million": "0.5"}) == Decimal(
        "0.000125000"
    )
    assert usage_cost(1, 2, 3, price) is None
    assert usage_cost(1, 2, 0, {"input_per_million": "NaN", "output_per_million": "2"}) is None
    usage = SimpleNamespace(
        input_tokens=100, output_tokens=20, input_tokens_details=SimpleNamespace(cached_tokens=0)
    )
    assert token_usage(SimpleNamespace(usage=usage)) == (100, 20, 0)
    usage.input_tokens_details.cached_tokens = 101
    assert token_usage(SimpleNamespace(usage=usage)) == (None, None, None)
