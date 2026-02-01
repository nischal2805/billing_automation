import re
from typing import List, Dict, Optional

ITEM_REGEX = re.compile(r"(.+?)\s+(\d+(?:\.\d+)?)\s+(\w+)\s+@\s+(\d+(?:\.\d+)?)")
COMPANY_REGEX = re.compile(r"Company:\s*(.+)", re.IGNORECASE)


def parse_company(text: str) -> str:
    if not text:
        return ""
    match = COMPANY_REGEX.search(text.strip())
    if match:
        return match.group(1).strip()
    return text.strip()


def parse_items(text: str) -> List[Dict[str, str]]:
    if not text:
        return []
    items: List[Dict[str, str]] = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        if line.lower().startswith("items:"):
            continue
        match = ITEM_REGEX.match(line)
        if not match:
            raise ValueError("Invalid format")
        item_name, qty, unit, rate = match.groups()
        items.append(
            {
                "item_name": item_name.strip(),
                "quantity": float(qty),
                "unit": unit.strip(),
                "rate": float(rate),
            }
        )
    return items


def _normalize(value: str) -> str:
    return value.strip().lower()


def validate_input(company: str, items: List[Dict[str, str]], allowed_items: Optional[List[str]] = None) -> bool:
    if not company or not items:
        return False
    if allowed_items:
        allowed = {_normalize(item) for item in allowed_items}
        for item in items:
            if _normalize(item["item_name"]) not in allowed:
                return False
    return True
