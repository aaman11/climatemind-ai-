from app.domain.carbon.calculator import LineItem, calculate_footprint
from app.domain.carbon.emission_factors import EmissionScope, get_factor


def test_single_line_item_matches_factor_times_quantity():
    factor = get_factor("electricity_grid_avg_apac")
    result = calculate_footprint([LineItem("electricity_grid_avg_apac", 1000)])

    assert result.line_items[0].total_kg_co2e == round(factor.factor_kg_co2e * 1000, 4)
    assert result.total_kg_co2e == result.line_items[0].total_kg_co2e


def test_multiple_items_aggregate_by_scope():
    result = calculate_footprint([
        LineItem("electricity_grid_avg_apac", 1000),   # scope 2
        LineItem("diesel_mobile", 50),                  # scope 1
        LineItem("air_travel_long_haul", 2000),          # scope 3
    ])

    assert set(result.total_by_scope.keys()) == {
        EmissionScope.SCOPE_1, EmissionScope.SCOPE_2, EmissionScope.SCOPE_3
    }
    assert result.total_kg_co2e == round(sum(result.total_by_scope.values()), 4)


def test_unknown_category_raises():
    import pytest
    with pytest.raises(ValueError):
        calculate_footprint([LineItem("not_a_real_category", 1)])
