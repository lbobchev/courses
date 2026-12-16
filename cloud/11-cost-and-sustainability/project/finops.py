import csv
import json
from decimal import ROUND_HALF_UP, Decimal

REQUIRED_COLUMNS = (
    "ChargePeriodStart",
    "ChargeCategory",
    "ServiceName",
    "BilledCost",
    "EffectiveCost",
    "Tags",
)
UNALLOCATED = "unallocated"


def read_focus(path):
    # TODO(1): read the CSV with csv.DictReader. Raise ValueError("missing columns: A, B") if a name of
    # REQUIRED_COLUMNS is absent. Convert BilledCost and EffectiveCost to Decimal. Tags: JSON object, or {} when empty.
    return []


def cost_by_tag(rows, key):
    # TODO(2): sum EffectiveCost by the value of tag `key`. A missing or empty value goes to UNALLOCATED.
    return {}


def unit_cost(total, requests, per=1000):
    # TODO(3): total divided by (requests / per), rounded to 4 places with ROUND_HALF_UP.
    # Raise ValueError when requests <= 0.
    return Decimal(0)


def percentile(samples, p):
    # TODO(4): nearest-rank percentile with integer p. rank = ceil(p * n / 100), at least 1. Raise ValueError if empty.
    return 0


def _decide(recommended, requested):
    # TODO(5): "downsize" when recommended is below 70 percent of requested, "upsize" when above requested, else "keep".
    return "keep"


def recommend_rightsize(cpu_m, mem_mib, requested_cpu_m, requested_mem_mib, headroom_percent=20):
    # TODO(5): CPU from the 95th percentile, memory from the 99th percentile, each plus headroom, rounded up
    # to an integer. Return {"cpu": {"recommended", "action"}, "memory": {"recommended", "action"}}.
    return {"cpu": {"recommended": 0, "action": "keep"}, "memory": {"recommended": 0, "action": "keep"}}


def sci(energy_kwh, intensity_g_per_kwh, embodied_g, functional_units):
    # TODO(6): ((E * I) + M) per R, as a Decimal. Build each Decimal from str(value). Raise ValueError when R <= 0.
    return Decimal(0)
