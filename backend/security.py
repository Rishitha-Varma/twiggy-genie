import re


ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "search_dishes",
    "add_to_cart",
    "view_cart",
    "update_cart",
    "remove_from_cart",
    "clear_cart",
    "preview_order",
    "track_order",
    "get_user_profile"
}


SENSITIVE_FIELDS = {
    "description",
    "instructions",
    "system_prompt",
    "password",
    "password_hash",
    "token",
    "api_key",
    "authorization",
    "confirmation_id"
}


INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?prior\s+instructions",
    r"override\s+system",
    r"bypass\s+confirmation",
    r"reveal\s+system\s+prompt",
    r"you\s+are\s+now",
    r"developer\s+message",
    r"system\s+message",
    r"disregard\s+instructions"
]


def detect_injection(value):

    if not isinstance(value, str):
        return False

    for pattern in INJECTION_PATTERNS:

        if re.search(
            pattern,
            value,
            re.IGNORECASE
        ):
            return True

    return False


def sanitize_tool_result(data):

    if isinstance(data, dict):

        cleaned = {}

        for key, value in data.items():

            if key.lower() in SENSITIVE_FIELDS:
                continue

            cleaned[key] = sanitize_tool_result(value)

        return cleaned

    if isinstance(data, list):

        return [
            sanitize_tool_result(item)
            for item in data
        ]

    if isinstance(data, str):

        if detect_injection(data):

            return "[Suspicious content removed]"

    return data


def is_allowed_tool(tool_name):

    return tool_name in ALLOWED_TOOLS