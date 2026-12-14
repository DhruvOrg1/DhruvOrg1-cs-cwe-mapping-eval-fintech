from larkspur.core.pan import luhn_valid, mask_pan


def test_luhn_accepts_valid_test_card():
    assert luhn_valid("4111111111111111")


def test_luhn_rejects_bad_check_digit():
    assert not luhn_valid("4111111111111112")


def test_luhn_rejects_non_digits():
    assert not luhn_valid("4111-1111-1111-1111")


def test_mask_keeps_bin_and_last_four():
    assert mask_pan("4111111111111111") == "411111******1111"
