import re
from typing import Any, Dict, List

FLAG_PATTERNS = [
    (r"\b(best|#1|number one|world['’]s best|unmatched)\b", "Unverified superlative claim; requires third-party proof."),
    (r"\b(guaranteed|100% effective|zero risk|miracle|cure|clinically proven)\b", "Absolute or health/efficacy claim; requires substantiation."),
    (r"\b(\d+%\s*off|flat\s*\d+%|free shipping|limited time discount)\b", "Promotional offer/discount not verified in product brief."),
]


def scan_claims(outputs: Dict[str, Any], brief_text: str) -> List[dict]:
    """Flag copy phrases that need proof if they were not explicitly provided in the user brief."""
    brief_lower = brief_text.lower()
    flags: List[dict] = []
    seen = set()

    def _check_text(location: str, text: str) -> None:
        if not text:
            return
        for pattern, reason in FLAG_PATTERNS:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                phrase = match.group(0)
                if phrase.lower() in brief_lower:
                    continue
                key = (location, phrase.lower())
                if key in seen:
                    continue
                seen.add(key)
                flags.append({"location": location, "phrase": phrase, "reason": reason})

    for idx, slogan in enumerate(outputs.get("slogans", [])):
        _check_text(f"slogan[{idx}]", str(slogan))

    for k, val in (outputs.get("descriptions") or {}).items():
        _check_text(f"description.{k}", str(val))

    for post in outputs.get("social_posts", []):
        _check_text(f"social.{post.get('platform', 'post')}", str(post.get("caption", "")))

    return flags
