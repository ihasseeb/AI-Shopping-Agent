import re


def resolve_recommended_product(prompt: str, product_ids: list[int]) -> int | None:
    """Resolve an explicit chat selection against the latest recommendation list."""
    normalized = prompt.casefold().strip()
    if normalized.isdigit():
        position = int(normalized)
        return product_ids[position - 1] if 1 <= position <= len(product_ids) else None

    if not re.search(
        r"\b(order|buy|get|purchase|add|yes|confirm|checkout|first|second|third|fourth|fifth)\b",
        normalized,
    ):
        return None

    ordinal_positions = {
        "first": 1,
        "1st": 1,
        "second": 2,
        "2nd": 2,
        "third": 3,
        "3rd": 3,
        "fourth": 4,
        "4th": 4,
        "fifth": 5,
        "5th": 5,
    }
    for ordinal, position in ordinal_positions.items():
        if re.search(rf"\b{ordinal}\b", normalized) and position <= len(product_ids):
            return product_ids[position - 1]

    product_id_choice = re.search(
        r"\bid\s*[:#]?\s*(\d+)\b", normalized, flags=re.IGNORECASE
    )
    if product_id_choice:
        product_id = int(product_id_choice.group(1))
        if product_id in product_ids:
            return product_id

    numbered_choice = re.search(
        r"(?:\b(?:number|option|product)\s*|#\s*)(\d+)\b", normalized
    )
    if numbered_choice:
        position = int(numbered_choice.group(1))
        if 1 <= position <= len(product_ids):
            return product_ids[position - 1]

    if re.fullmatch(
        r"(?:yes|yes please|confirm|go ahead|sure|buy it|order it)", normalized
    ):
        return product_ids[0] if len(product_ids) == 1 else None
    return None
