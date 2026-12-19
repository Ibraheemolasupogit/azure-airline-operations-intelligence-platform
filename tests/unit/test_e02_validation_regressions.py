from __future__ import annotations

from airline_operations_intelligence.validation.engine import _fare_revenue_rules, _schedule_capacity_rules
from airline_operations_intelligence.validation.models import NormalizedRecord


def _record(dataset: str, row_number: int, data: dict[str, object]) -> NormalizedRecord:
    return NormalizedRecord(dataset=dataset, row_number=row_number, data=data)


def test_schedule_capacity_rule_rejects_non_reconciling_counts() -> None:
    records = [
        _record(
            "schedule_capacity_summary.csv",
            1,
            {
                "operating_date": "2025-01-01",
                "flights_requested": 10,
                "flights_scheduled": 7,
                "flights_unscheduled": 2,
            },
        )
    ]
    failures = _schedule_capacity_rules(records, "2025-01-01T00:00:00Z")
    assert any(result.rule_id == "SCS-001" and not result.passed for result in failures)


def test_fare_revenue_rule_rejects_non_reconciling_totals() -> None:
    flight = _record("flight_schedule.csv", 1, {"flight_id": "F1", "operating_date": "2025-01-01"})
    revenue = _record(
        "fare_revenue.csv",
        1,
        {
            "flight_id": "F1",
            "operating_date": "2025-01-01",
            "passenger_revenue_usd": 100.0,
            "ancillary_revenue_usd": 20.0,
            "total_revenue_usd": 50.0,
        },
    )
    failures = _fare_revenue_rules([revenue], [flight], "2025-01-01T00:00:00Z")
    assert any(result.rule_id == "FR-002" and not result.passed for result in failures)
