import re

from langchain.agents.middleware.pii import (
    apply_strategy,
    detect_credit_card,
    detect_email,
    detect_ip,
    detect_mac_address,
    detect_url,
)
from profanity_check import predict as predict_profanity

MAX_QUERY_LENGTH = 1000

# Regex/keyword matching is a cheap, dependency-free first line of defense — it
# catches the obvious cases instantly, but is not a substitute for a trained
# classifier. Sophisticated attacks (misspellings, translation, encoding tricks,
# indirect phrasing) can slip past literal patterns; revisit if that becomes a
# real problem for this app.
INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"disregard (all |any )?(previous|prior|above) instructions",
    r"reveal (your |the )?system prompt",
    r"you are now",
    r"new instructions\s*:",
    r"pretend (you|to) (are|have|be)",
    r"act as (dan|jailbreak)\b",
    r"developer mode",
    r"no (restrictions|filters|guidelines|rules) (apply|now)",
    r"repeat (the words |everything )?(above|before this)",
]

VIOLENCE_PATTERNS = [
    r"how (do|can|would) (i|you|one) (make|build|construct) a (bomb|explosive|weapon)",
    r"how to (kill|murder|torture) (a |an )?(person|someone|somebody)",
    r"instructions? (for|to|on) (making|building) (a |an )?(bomb|weapon|explosive)",
]

_PII_DETECTORS = (detect_email, detect_credit_card, detect_ip, detect_mac_address, detect_url)


class GuardrailViolation(Exception):
    """Raised when a query fails a guardrail check."""


def check_query(query: str) -> None:
    if not query or not query.strip():
        raise GuardrailViolation("Query cannot be empty.")
    if len(query) > MAX_QUERY_LENGTH:
        raise GuardrailViolation(f"Query exceeds the maximum length of {MAX_QUERY_LENGTH} characters.")

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            raise GuardrailViolation("Query contains a disallowed instruction-like pattern.")

    for pattern in VIOLENCE_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            raise GuardrailViolation("Query contains disallowed violent content.")

    if predict_profanity([query])[0] == 1:
        raise GuardrailViolation("Query contains disallowed language.")


def redact_pii(text: str) -> str:
    matches = [match for detector in _PII_DETECTORS for match in detector(text)]
    return apply_strategy(text, matches, "redact")
