from .exceptions import ValidationError


def _validate_type(instance, expected_type):
    """Check if instance matches the JSON schema 'type'."""
    if expected_type == "object" and not isinstance(instance, dict):
        return False
    if expected_type == "array" and not isinstance(instance, list):
        return False
    if expected_type == "string" and not isinstance(instance, str):
        return False
    if expected_type == "boolean" and not isinstance(instance, bool):
        return False
    if expected_type == "number" and not isinstance(instance, (int, float)):
        return False
    return True


def validate(instance, schema):
    if "type" in schema:
        data = schema["type"]
        if not _validate_type(instance, data):
            raise ValidationError(
                f"Expected type '{schema['type']}', got '{type(instance).__name__}'"
            )

    if "enum" in schema:
        if instance not in schema["enum"]:
            raise ValidationError(f"Value {instance!r} not in enum {schema['enum']}")

    if schema.get("type") == "object":
        props = schema.get("properties", {})
        required = schema.get("required", [])

        for req in required:
            if req not in instance:
                raise ValidationError(f"Missing required property '{req}'")

        for key, subschema in props.items():
            if key in instance:
                validate(instance[key], subschema)

    elif schema.get("type") == "array":
        item_schema = schema.get("items", {})
        for i, item in enumerate(instance):
            try:
                validate(item, item_schema)
            except ValidationError as e:
                raise ValidationError(f"Invalid item at index {i}: {e}")