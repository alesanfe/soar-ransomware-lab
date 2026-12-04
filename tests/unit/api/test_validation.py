"""Unit tests for interfaces.api.validation — JSON Schema (Draft 7) contract.

Covers validate_response_schema via the reference ``jsonschema``
implementation: full keyword support plus lenient handling of missing
or structurally invalid schemas.
"""

from __future__ import annotations

from soar_lab.interfaces.api.validation import validate_response_schema


class TestTypes:
    """Primitive type checks (booleans are not integers per JSON Schema)."""

    def test_string_type(self):
        assert validate_response_schema("hello", {"type": "string"}) == (True, [])
        valid, _ = validate_response_schema(123, {"type": "string"})
        assert valid is False

    def test_integer_type_excludes_bool(self):
        assert validate_response_schema(42, {"type": "integer"})[0] is True
        assert validate_response_schema(True, {"type": "integer"})[0] is False
        assert validate_response_schema(3.14, {"type": "integer"})[0] is False

    def test_number_type_excludes_bool(self):
        assert validate_response_schema(42, {"type": "number"})[0] is True
        assert validate_response_schema(3.14, {"type": "number"})[0] is True
        assert validate_response_schema(True, {"type": "number"})[0] is False

    def test_boolean_type(self):
        assert validate_response_schema(True, {"type": "boolean"})[0] is True
        assert validate_response_schema(1, {"type": "boolean"})[0] is False

    def test_array_type(self):
        assert validate_response_schema([1, 2], {"type": "array"})[0] is True
        assert validate_response_schema("not list", {"type": "array"})[0] is False

    def test_object_type(self):
        assert validate_response_schema({"a": 1}, {"type": "object"})[0] is True
        assert validate_response_schema([1, 2], {"type": "object"})[0] is False

    def test_null_type(self):
        assert validate_response_schema(None, {"type": "null"})[0] is True
        assert validate_response_schema(0, {"type": "null"})[0] is False

    def test_list_of_types(self):
        schema = {"type": ["string", "integer"]}
        assert validate_response_schema("hello", schema)[0] is True
        assert validate_response_schema(42, schema)[0] is True
        assert validate_response_schema(True, schema)[0] is False


class TestObjects:
    """Object-level keywords: required, properties, additionalProperties."""

    def test_valid_object(self):
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}, "age": {"type": "integer"}},
            "required": ["name"],
        }
        assert validate_response_schema({"name": "Alice", "age": 30}, schema) == (True, [])

    def test_missing_required(self):
        valid, errors = validate_response_schema({}, {"required": ["name"]})
        assert valid is False
        assert len(errors) == 1
        assert "name" in errors[0] and "required" in errors[0]

    def test_additional_properties_false(self):
        schema = {
            "properties": {"name": {"type": "string"}},
            "additionalProperties": False,
        }
        valid, errors = validate_response_schema({"name": "Alice", "extra": "bad"}, schema)
        assert valid is False
        assert any("extra" in e for e in errors)

    def test_additional_properties_allowed(self):
        schema = {"properties": {"name": {"type": "string"}}}
        assert validate_response_schema({"name": "Alice", "extra": "ok"}, schema) == (True, [])

    def test_nested_validation_error_path(self):
        schema = {"properties": {"age": {"type": "integer"}}}
        valid, errors = validate_response_schema({"age": "not int"}, schema)
        assert valid is False
        assert any("$.age" in e for e in errors)


class TestArrays:
    """Array items validation."""

    def test_valid_array(self):
        assert validate_response_schema(["a", "b"], {"items": {"type": "string"}}) == (True, [])

    def test_invalid_array_item_path(self):
        valid, errors = validate_response_schema(["a", 123, "c"], {"items": {"type": "string"}})
        assert valid is False
        assert len(errors) == 1
        assert "$[1]" in errors[0]

    def test_empty_array(self):
        assert validate_response_schema([], {"items": {"type": "string"}}) == (True, [])

    def test_no_items_schema(self):
        assert validate_response_schema([1, 2, 3], {}) == (True, [])


class TestValidateResponseSchema:
    """Top-level contract of validate_response_schema."""

    def test_empty_schema_returns_valid(self):
        assert validate_response_schema({"any": "thing"}, {}) == (True, [])

    def test_non_dict_schema_returns_valid(self):
        assert validate_response_schema("data", "not a dict") == (True, [])

    def test_invalid_schema_returns_valid(self):
        # A broken schema cannot judge the data — lenient, never a veto.
        assert validate_response_schema("data", {"type": "bogus-type"}) == (True, [])

    def test_type_mismatch(self):
        valid, errors = validate_response_schema("hello", {"type": "integer"})
        assert valid is False
        assert "integer" in errors[0]

    def test_enum_validation(self):
        valid, errors = validate_response_schema("c", {"enum": ["a", "b"]})
        assert valid is False
        assert "'c'" in errors[0]

    def test_enum_valid_value(self):
        assert validate_response_schema("a", {"enum": ["a", "b"]}) == (True, [])

    def test_complex_schema_valid(self):
        schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["name"],
        }
        assert validate_response_schema({"name": "test", "tags": ["a", "b"]}, schema) == (
            True,
            [],
        )

    def test_complex_schema_invalid(self):
        schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["name"],
        }
        valid, errors = validate_response_schema({"tags": [1, 2]}, schema)
        assert valid is False
        assert any("required" in e for e in errors)
        assert any("$.tags[0]" in e for e in errors)


class TestFullSpecKeywords:
    """Keywords the hand-rolled subset used to ignore — now enforced."""

    def test_pattern_enforced(self):
        schema = {"type": "string", "pattern": "^[a-z]+$"}
        assert validate_response_schema("abc", schema)[0] is True
        assert validate_response_schema("ABC", schema)[0] is False

    def test_min_length_enforced(self):
        schema = {"type": "string", "minLength": 1}
        assert validate_response_schema("x", schema)[0] is True
        assert validate_response_schema("", schema)[0] is False

    def test_minimum_enforced(self):
        schema = {"type": "integer", "minimum": 0, "maximum": 100}
        assert validate_response_schema(50, schema)[0] is True
        assert validate_response_schema(150, schema)[0] is False

    def test_one_of_enforced(self):
        schema = {"oneOf": [{"type": "string"}, {"type": "integer"}]}
        assert validate_response_schema("x", schema)[0] is True
        assert validate_response_schema(1.5, schema)[0] is False

    def test_nested_ref_enforced(self):
        schema = {
            "definitions": {"name": {"type": "string", "minLength": 1}},
            "type": "object",
            "properties": {"who": {"$ref": "#/definitions/name"}},
        }
        assert validate_response_schema({"who": "x"}, schema)[0] is True
        assert validate_response_schema({"who": ""}, schema)[0] is False
