"""
Unit tests for SQL Validator.
"""


import pytest


from src.core.sql_validator import SQLValidator
from src.models.schemas import GeneratedSQL, SafetyConfig, ValidationStatus


class TestSQLValidator:
    """Test cases for SQL validator."""

    @pytest.fixture
    def validator(self):
        """Create validator with test config."""
        config = SafetyConfig(
            max_result_rows=1000,
            max_query_timeout_seconds=30,
            allowed_tables=["orders", "customers", "products"],
            blocked_columns=["ssn", "credit_card", "password"],
        )
        return SQLValidator(config)

    def _validate_text(self, validator, sql_text, tables):
        """Validate a raw SQL string with the given tables metadata."""
        sql = GeneratedSQL(
            sql=sql_text,
            tables_used=tables,
            definitions_applied=[],
            assumptions=[],
        )
        return validator.validate(sql)

    def test_validate_safe_query(self, validator):
        """Test validation of a safe SELECT query."""
        sql = GeneratedSQL(
            sql="SELECT customer_id, order_date FROM orders WHERE order_date > '2024-01-01'",
            tables_used=["orders"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.VALID
        assert len(result.validation_result.errors) == 0

    def test_validate_drop_table(self, validator):
        """Test that DROP TABLE is blocked."""
        sql = GeneratedSQL(
            sql="DROP TABLE orders",
            tables_used=["orders"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert not result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.INVALID
        assert any("SELECT" in err for err in result.validation_result.errors)

    def test_validate_blocked_table(self, validator):
        """Test that non-allowlisted tables are blocked."""
        sql = GeneratedSQL(
            sql="SELECT * FROM users",
            tables_used=["users"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert not result.validation_result.is_safe
        assert any("Access denied to tables" in err for err in result.validation_result.errors)

    def test_validate_blocked_column(self, validator):
        """Test that blocked columns are rejected."""
        sql = GeneratedSQL(
            sql="SELECT ssn FROM customers",
            tables_used=["customers"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert not result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.INVALID
        assert any("ssn" in err.lower() for err in result.validation_result.errors)

    def test_validate_enforces_row_limit(self, validator):
        """Test that row limit is enforced."""
        sql = GeneratedSQL(
            sql="SELECT customer_id FROM orders",
            tables_used=["orders"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert result.validation_result.is_safe
        assert "LIMIT 1000" in result.safe_sql

    @pytest.mark.parametrize(
        "unsafe_sql",
        [
            "SELECT * FROM customers",
            "SELECT customers.* FROM customers",
            "SELECT customer_id FROM orders; SELECT customer_id FROM customers",
        ],
    )
    def test_rejects_unsafe_queries(self, validator, unsafe_sql):
        """Test that unsafe queries are rejected."""
        sql = GeneratedSQL(
            sql=unsafe_sql,
            tables_used=["orders", "customers"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert not result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.INVALID

    def test_large_limit_is_clamped(self, validator):
        """Test that LIMIT above the maximum is clamped to the maximum."""
        sql = GeneratedSQL(
            sql="SELECT customer_id FROM orders LIMIT 5000",
            tables_used=["orders"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert result.validation_result.is_safe
        assert "LIMIT 1000" in result.safe_sql

    def test_valid_limit_is_not_increased(self, validator):
        """Test that a LIMIT below the maximum is left unchanged."""
        sql = GeneratedSQL(
            sql="SELECT customer_id FROM orders LIMIT 100",
            tables_used=["orders"],
            definitions_applied=[],
            assumptions=[],
        )
        result = validator.validate(sql)
        assert result.validation_result.is_safe
        assert "LIMIT 100" in result.safe_sql

    @pytest.mark.parametrize(
        "unsafe_sql",
        [
            "INSERT INTO orders (order_id) VALUES (1)",
            "UPDATE orders SET total_amount = 1",
            "DELETE FROM orders WHERE order_id = 1",
            "ALTER TABLE orders ADD COLUMN notes TEXT",
            "CREATE TABLE temp_x (id INT)",
            "TRUNCATE TABLE orders",
        ],
    )
    def test_rejects_write_and_ddl_statements(self, validator, unsafe_sql):
        """Test that write and DDL statements are rejected (issue #3)."""
        result = self._validate_text(validator, unsafe_sql, ["orders"])
        assert not result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.INVALID

    @pytest.mark.parametrize(
        "unsafe_sql",
        [
            "SELECT c.ssn AS x FROM customers c",
            "SELECT ssn AS x FROM customers",
            'SELECT "ssn" AS x FROM customers',
            "SELECT customers.ssn AS x FROM customers",
        ],
    )
    def test_rejects_aliased_blocked_columns(self, validator, unsafe_sql):
        """Test that aliasing does not hide blocked columns (issue #8)."""
        result = self._validate_text(validator, unsafe_sql, ["customers"])
        assert not result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.INVALID
        assert any("ssn" in err.lower() for err in result.validation_result.errors)

    @pytest.mark.parametrize(
        "unsafe_sql",
        [
            "SELECT order_id FROM orders UNION SELECT ssn FROM customers",
            "SELECT order_id FROM orders UNION SELECT user_id FROM users",
            "SELECT order_id FROM orders WHERE order_id IN (SELECT ssn FROM customers)",
            "SELECT order_id FROM orders; /* comment */ DROP TABLE orders",
        ],
    )
    def test_rejects_union_subquery_and_stacked_bypasses(self, validator, unsafe_sql):
        """Test that UNION, subqueries and stacked statements cannot bypass checks."""
        result = self._validate_text(
            validator, unsafe_sql, ["orders", "customers", "users"]
        )
        assert not result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.INVALID

    @pytest.mark.parametrize(
        "safe_sql",
        [
            "SELECT order_id FROM orders -- ssn",
            "SELECT order_id FROM orders /* ssn */",
            "SELECT order_id FROM (SELECT order_id FROM orders) AS t",
        ],
    )
    def test_comments_and_subqueries_do_not_change_valid_queries(self, validator, safe_sql):
        """Test that inert comments and safe subqueries stay valid (issue #3)."""
        result = self._validate_text(validator, safe_sql, ["orders"])
        assert result.validation_result.is_safe
        assert result.validation_result.status == ValidationStatus.VALID
