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
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("missing columns: " + ", ".join(missing))
        rows = []
        for row in reader:
            row["BilledCost"] = Decimal(row["BilledCost"])
            row["EffectiveCost"] = Decimal(row["EffectiveCost"])
            row["Tags"] = json.loads(row["Tags"]) if row["Tags"].strip() else {}
            rows.append(row)
    return rows


def cost_by_tag(rows, key):
    totals = {}
    for row in rows:
        value = row["Tags"].get(key) or UNALLOCATED
        totals[value] = totals.get(value, Decimal(0)) + row["EffectiveCost"]
    return totals


def unit_cost(total, requests, per=1000):
    if requests <= 0:
        raise ValueError("requests must be positive")
    units = Decimal(requests) / Decimal(per)
    return (total / units).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def percentile(samples, p):
    if not samples:
        raise ValueError("no samples")
    ordered = sorted(samples)
    rank = max(1, -(-(p * len(ordered)) // 100))
    return ordered[min(rank, len(ordered)) - 1]


def _decide(recommended, requested):
    if recommended * 10 < requested * 7:
        return "downsize"
    if recommended > requested:
        return "upsize"
    return "keep"


def recommend_rightsize(cpu_m, mem_mib, requested_cpu_m, requested_mem_mib, headroom_percent=20):
    factor = 100 + headroom_percent
    cpu = -(-(percentile(cpu_m, 95) * factor) // 100)
    mem = -(-(percentile(mem_mib, 99) * factor) // 100)
    return {
        "cpu": {"recommended": cpu, "action": _decide(cpu, requested_cpu_m)},
        "memory": {"recommended": mem, "action": _decide(mem, requested_mem_mib)},
    }


def sci(energy_kwh, intensity_g_per_kwh, embodied_g, functional_units):
    if functional_units <= 0:
        raise ValueError("functional_units must be positive")
    operational = Decimal(str(energy_kwh)) * Decimal(str(intensity_g_per_kwh))
    return (operational + Decimal(str(embodied_g))) / Decimal(str(functional_units))
