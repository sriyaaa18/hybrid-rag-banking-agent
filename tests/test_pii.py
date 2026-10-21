"""
LESSON 2 - Tests for PII masking

Purpose: Checks real-looking card numbers get masked, fake ones don't, and the same value always gets the same token.
You will learn: pytest

TODO: fill this in during Lesson 2.
"""
from app.security.pii import display_card, luhn_ok, mask_pii, unmask


def test_luhn():
    assert luhn_ok("4111111111111111")
    assert not luhn_ok("4111111111111112")


def test_real_card_is_masked():
    r = mask_pii("my card is 4111 1111 1111 1111 please help")
    assert r.text == "my card is <CARD_1> please help"


def test_fake_card_number_is_left_alone():
    assert "<CARD_" not in mask_pii("order id 1234 5678 9012 3456").text


def test_pan_phone_email_aadhaar():
    r = mask_pii("PAN ABCDE1234F phone +91 9876543210 mail a.b@example.com aadhaar 2345 6789 0123")
    for token in ("<PAN_1>", "<PHONE_1>", "<EMAIL_1>", "<AADHAAR_1>"):
        assert token in r.text
    for secret in ("ABCDE1234F", "9876543210", "a.b@example.com", "2345 6789 0123"):
        assert secret not in r.text


def test_same_value_same_token():
    r = mask_pii("call 9876543210 or 9876543210")
    assert r.text == "call <PHONE_1> or <PHONE_1>"


def test_different_values_get_different_numbers():
    r = mask_pii("call 9876543210 or 9123456789")
    assert r.text == "call <PHONE_1> or <PHONE_2>"


def test_mapping_carries_across_messages():
    first = mask_pii("my number is 9876543210")
    second = mask_pii("again: 9876543210, new: 9123456789", first.mapping)
    assert second.text == "again: <PHONE_1>, new: <PHONE_2>"


def test_unmask_roundtrip():
    original = "card 4111 1111 1111 1111, mail a.b@example.com"
    r = mask_pii(original)
    assert unmask(r.text, r.mapping) == original


def test_normal_text_unchanged():
    text = "What is the dispute window for UPI? I paid Rs 4500 on 12/10."
    assert mask_pii(text).text == text


def test_display_card():
    assert display_card("1234") == "XXXX-XXXX-XXXX-1234"

