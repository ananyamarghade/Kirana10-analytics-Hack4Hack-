import pandas as pd
import pytest

from src.cleaning import clean, normalise_units, to_ist
from src.data_loading import load_raw
from src.formatting import inr
from src.margin_bridge import bridge
from src.refunds import investigate
from src.transformations import build_fact


@pytest.fixture(scope="module")
def data():
    tables = clean(load_raw())
    return tables, build_fact(tables)


def test_ist_boundary():
    assert to_ist(pd.Series(["2026-03-31T18:30:00Z"]))[0] == pd.Timestamp("2026-04-01")


def test_paise_outside_pune_is_rejected():
    orders = pd.DataFrame({"store_id": ["B01"], "gmv": [50000.0], "items": [2], "discount": [0.0], "delivery_fee": [0.0], "order_ts_utc": ["2026-10-01T00:00:00Z"]})
    with pytest.raises(ValueError):
        normalise_units(orders)


def test_exclusions_and_uniqueness(data):
    fact = data[1]
    assert fact["order_id"].is_unique
    assert not fact["customer_id"].str.startswith("QA").any()
    assert not fact["store_id"].eq("S000").any()


def test_bridge_reconciles(data):
    tables, fact = data
    means = fact.groupby("month")["cm"].mean()
    assert bridge(fact, investigate(tables, fact)["accounts"])["impact_per_order"].sum() == pytest.approx(means[11] - means[9])


def test_indian_grouping():
    assert inr(24441777) == "₹2,44,41,777"
    assert inr(-69.92, 2) == "-₹69.92"
