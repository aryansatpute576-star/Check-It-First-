"""Parser for bank passbooks with IFSC O->0 correction and account masking."""

from __future__ import annotations

import re
from typing import Any

from parsers.base import (
    extract_labeled_value,
    find_and_normalize_ifsc,
    normalize_ocr_text,
)

ACCOUNT_NUM_PATTERN = re.compile(r"\b(\d{9,18})\b")
ACCOUNT_MASKED_PATTERN = re.compile(r"[Xx*]{4,}(\d{4})\b")


def parse_bank_passbook(raw_text: str) -> dict[str, Any]:
    """Extract account_holder_name, ifsc_code (O->0 corrected), and account_last4."""
    text = normalize_ocr_text(raw_text)

    holder_name = extract_labeled_value(
        text,
        [
            r"Account\s*Holder\s*Name",
            r"Account\s*Holder",
            r"Customer\s*Name",
            r"Name\s*of\s*Account\s*Holder",
            r"Name",
        ],
    )

    ifsc_code = find_and_normalize_ifsc(text)

    account_last4 = ""
    acc_raw = extract_labeled_value(
        text, [r"Account\s*(?:No\.?|Number)", r"A/C\s*(?:No\.?|Number)"]
    )
    search_pool = acc_raw or text
    masked_m = ACCOUNT_MASKED_PATTERN.search(search_pool)
    if masked_m:
        account_last4 = masked_m.group(1)
    else:
        num_m = ACCOUNT_NUM_PATTERN.search(search_pool)
        if num_m:
            account_last4 = num_m.group(1)[-4:]

    return {
        "account_holder_name": holder_name or "",
        "ifsc_code": ifsc_code or "",
        "account_last4": account_last4,
    }
