import re


def normalize_text(text: str) -> str:
    normalized_lines = [re.sub(r"[\t \f\v]+", " ", line).strip() for line in text.splitlines()]
    normalized = "\n".join(normalized_lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()
