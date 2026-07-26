"""
Deterministic carbon accounting calculations.

Deliberately kept free of any LLM call — emissions arithmetic must be
reproducible and auditable, not generated. The Carbon Intelligence Agent
calls into this module for every number it reports; the LLM's job is to
decide *which* calculations to run and to explain the result in plain
language, never to compute the number itself.
"""
from dataclasses import dataclass

from app.domain.carbon.emission_factors import EmissionFactor, EmissionScope, get_factor


@dataclass(frozen=True)
class LineItem:
    category_key: str
    quantity: float
    label: str | None = None


@dataclass(frozen=True)
class CalculatedLineItem:
    label: str
    category_key: str
    scope: EmissionScope
    quantity: float
    unit: str
    factor_kg_co2e: float
    total_kg_co2e: float
    source_label: str


@dataclass(frozen=True)
class CarbonFootprintResult:
    line_items: list[CalculatedLineItem]
    total_kg_co2e: float
    total_by_scope: dict[EmissionScope, float]

    @property
    def total_tonnes_co2e(self) -> float:
        return self.total_kg_co2e / 1000.0


def calculate_line_item(item: LineItem) -> CalculatedLineItem:
    factor: EmissionFactor = get_factor(item.category_key)
    total = factor.factor_kg_co2e * item.quantity
    return CalculatedLineItem(
        label=item.label or factor.category,
        category_key=item.category_key,
        scope=factor.scope,
        quantity=item.quantity,
        unit=factor.unit,
        factor_kg_co2e=factor.factor_kg_co2e,
        total_kg_co2e=round(total, 4),
        source_label=factor.source_label,
    )


def calculate_footprint(items: list[LineItem]) -> CarbonFootprintResult:
    calculated = [calculate_line_item(item) for item in items]
    total = round(sum(ci.total_kg_co2e for ci in calculated), 4)

    by_scope: dict[EmissionScope, float] = {}
    for ci in calculated:
        by_scope[ci.scope] = round(by_scope.get(ci.scope, 0.0) + ci.total_kg_co2e, 4)

    return CarbonFootprintResult(
        line_items=calculated,
        total_kg_co2e=total,
        total_by_scope=by_scope,
    )
