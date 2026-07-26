"""
Emission factor reference tables.

IMPORTANT: these are representative, order-of-magnitude factors in the style
of EPA / DEFRA / GHG Protocol published tables, included so the calculator
below is real and runnable out of the box. Before this touches a real Scope
1/2/3 report, replace this module's contents with the current-year factors
pulled live from DEFRA's Greenhouse Gas Conversion Factors, the EPA's
Emission Factors Hub, or Climate TRACE — factors are revised annually and a
stale factor is a wrong report. In the target architecture this table lives
in the structured DB tier (Postgres), versioned by publication year, not
hardcoded — this module is the seed data for that table.

Units: kg CO2e per unit, unless noted.
"""
from dataclasses import dataclass
from enum import Enum


class EmissionScope(str, Enum):
    SCOPE_1 = "scope_1"  # direct: owned/controlled combustion
    SCOPE_2 = "scope_2"  # indirect: purchased electricity/heat/steam
    SCOPE_3 = "scope_3"  # indirect: value chain (travel, freight, purchased goods)


@dataclass(frozen=True)
class EmissionFactor:
    category: str
    scope: EmissionScope
    factor_kg_co2e: float
    unit: str            # the denominator unit, e.g. "kWh", "liter", "passenger_km"
    source_label: str    # what a real deployment should cite / replace this with


EMISSION_FACTORS: dict[str, EmissionFactor] = {
    # --- Scope 1: direct fuel combustion ---
    "diesel_stationary": EmissionFactor(
        "Diesel (stationary combustion)", EmissionScope.SCOPE_1, 2.68, "liter",
        "EPA Emission Factors Hub — Stationary Combustion (placeholder, verify current year)",
    ),
    "diesel_mobile": EmissionFactor(
        "Diesel (mobile combustion)", EmissionScope.SCOPE_1, 2.71, "liter",
        "EPA Emission Factors Hub — Mobile Combustion (placeholder, verify current year)",
    ),
    "natural_gas": EmissionFactor(
        "Natural gas combustion", EmissionScope.SCOPE_1, 0.20, "kWh",
        "DEFRA GHG Conversion Factors — Fuels (placeholder, verify current year)",
    ),
    "gasoline": EmissionFactor(
        "Gasoline/petrol (mobile combustion)", EmissionScope.SCOPE_1, 2.31, "liter",
        "EPA Emission Factors Hub — Mobile Combustion (placeholder, verify current year)",
    ),

    # --- Scope 2: purchased electricity (grid averages — highly country-dependent) ---
    "electricity_grid_avg_global": EmissionFactor(
        "Electricity, global average grid mix", EmissionScope.SCOPE_2, 0.475, "kWh",
        "IEA / Our World in Data global average (placeholder — replace with country-specific grid factor)",
    ),
    "electricity_grid_avg_apac": EmissionFactor(
        "Electricity, APAC average grid mix", EmissionScope.SCOPE_2, 0.55, "kWh",
        "IEA regional estimate (placeholder — replace with the specific national grid factor)",
    ),

    # --- Scope 3: travel & freight ---
    "air_travel_short_haul": EmissionFactor(
        "Air travel, short-haul (<1500km), economy", EmissionScope.SCOPE_3, 0.15, "passenger_km",
        "DEFRA GHG Conversion Factors — Business Travel (placeholder, verify current year)",
    ),
    "air_travel_long_haul": EmissionFactor(
        "Air travel, long-haul (>1500km), economy", EmissionScope.SCOPE_3, 0.11, "passenger_km",
        "DEFRA GHG Conversion Factors — Business Travel (placeholder, verify current year)",
    ),
    "road_freight_hgv": EmissionFactor(
        "Road freight, heavy goods vehicle", EmissionScope.SCOPE_3, 0.10, "tonne_km",
        "DEFRA GHG Conversion Factors — Freighting Goods (placeholder, verify current year)",
    ),
    "sea_freight_container": EmissionFactor(
        "Sea freight, container ship", EmissionScope.SCOPE_3, 0.012, "tonne_km",
        "DEFRA GHG Conversion Factors — Freighting Goods (placeholder, verify current year)",
    ),
    "rail_freight": EmissionFactor(
        "Rail freight", EmissionScope.SCOPE_3, 0.03, "tonne_km",
        "DEFRA GHG Conversion Factors — Freighting Goods (placeholder, verify current year)",
    ),
}


def get_factor(category_key: str) -> EmissionFactor:
    try:
        return EMISSION_FACTORS[category_key]
    except KeyError as exc:
        available = ", ".join(sorted(EMISSION_FACTORS))
        raise ValueError(
            f"Unknown emission factor category '{category_key}'. Available: {available}"
        ) from exc


def list_categories(scope: EmissionScope | None = None) -> list[str]:
    if scope is None:
        return sorted(EMISSION_FACTORS)
    return sorted(k for k, v in EMISSION_FACTORS.items() if v.scope == scope)
