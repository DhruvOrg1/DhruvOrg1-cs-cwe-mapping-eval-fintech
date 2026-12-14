"""Card number (PAN) helpers that never need the full number in clear text."""


def luhn_valid(pan: str) -> bool:
    digits = [int(ch) for ch in pan if ch.isdigit()]
    if len(digits) < 12 or len(digits) > 19 or len(digits) != len(pan):
        return False
    checksum = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def mask_pan(pan: str) -> str:
    """Keep the BIN and last four digits, as allowed by PCI DSS."""
    if len(pan) < 10:
        return "*" * len(pan)
    return f"{pan[:6]}{'*' * (len(pan) - 10)}{pan[-4:]}"
