# Copyright (c) 2026 koality maintainers
"""Expression filters need their input columns in the fetched table."""

import pytest

from koality import CheckExecutor
from koality.models import Config

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("expression", "value"),
    [("upper(k)", "A"), ("CAST(k AS VARCHAR)", "a"), ("k || ''", "a"), ('upper("Mixed Case")', "A")],
)
@pytest.mark.parametrize("aggregate_at_source", [False, True])
def test_fetched_checks_keep_filter_expression_inputs(
    expression: str,
    value: str,
    *,
    aggregate_at_source: bool,
) -> None:
    """Checks and validate --connect can both evaluate the filter on staged rows."""
    config = Config.model_validate(
        {
            "name": "t",
            "database_accessor": "src",
            "database_setup": "ATTACH ':memory:' AS src; "
            "CREATE TABLE src.orders AS SELECT 'a' AS k, 'a' AS \"Mixed Case\", i AS id FROM range(3) r(i);",
            "defaults": {
                "aggregate_at_source": aggregate_at_source,
                "upper_threshold": 1,
                "filters": {"shop": {"column": expression, "value": value, "type": "identifier"}},
            },
            "check_bundles": [
                {
                    "name": "b",
                    "checks": [
                        {"check_type": "DuplicateCheck", "table": "orders", "check_column": "id"},
                        {
                            "check_type": "CustomSqlCheck",
                            "table": "orders",
                            "name": "rows",
                            "columns": ["id"],
                            "sql": "SELECT COUNT(*) FROM {table} {where}",
                            "upper_threshold": 5,
                        },
                    ],
                },
            ],
        },
    )
    with CheckExecutor(config, send_alerts=False) as executor:
        assert executor.find_missing_columns() == []
        results = executor.run()
        assert [result["RESULT"] for result in results] == ["SUCCESS", "SUCCESS"]
