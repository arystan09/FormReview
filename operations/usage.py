from decimal import Decimal, InvalidOperation
from typing import Any


def token_usage(response: Any) -> tuple[int | None, int | None, int | None]:
    usage = getattr(response, "usage", None)
    incoming, outgoing = getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)
    cached = getattr(getattr(usage, "input_tokens_details", None), "cached_tokens", None)
    if not all(
        type(value) is int and 0 <= value <= 10000000 for value in (incoming, outgoing, cached)
    ):
        return None, None, None
    assert isinstance(incoming, int) and isinstance(outgoing, int) and isinstance(cached, int)
    if cached > incoming:
        return None, None, None
    return incoming, outgoing, cached


def usage_cost(
    incoming: int | None, outgoing: int | None, cached: int | None, price: dict[str, Any]
) -> Decimal | None:
    if (
        incoming is None
        or outgoing is None
        or cached is None
        or min(incoming, outgoing, cached) < 0
        or cached > incoming
    ):
        return None
    try:
        input_rate = Decimal(price["input_per_million"])
        output_rate = Decimal(price["output_per_million"])
        cache_rate = Decimal(price["cached_input_per_million"]) if cached else Decimal(0)
        if not all(
            rate.is_finite() and rate >= 0 for rate in (input_rate, output_rate, cache_rate)
        ):
            return None
        return (
            ((incoming - cached) * input_rate + outgoing * output_rate + cached * cache_rate)
            / Decimal(1000000)
        ).quantize(Decimal("0.000000001"))
    except (KeyError, InvalidOperation, TypeError, ValueError):
        return None
