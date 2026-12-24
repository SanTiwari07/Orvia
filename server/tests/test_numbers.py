"""Phone numbers: stored in full, shown the usual way, and held by one business at a time."""
import pytest

from app import numbers


@pytest.mark.parametrize("typed, stored, shown", [
    ("98765 43210", "+919876543210", "+91 98765 43210"), ("+91-98765-43210", "+919876543210", "+91 98765 43210"), ("09876543210", "+919876543210", "+91 98765 43210"), ("+1 (415) 555-2671", "+14155552671", "+1 415-555-2671"),
])
def test_stored_in_full_and_shown_locally(typed, stored, shown):
    assert numbers.to_international(typed) == stored
    assert numbers.show(stored) == shown


@pytest.mark.parametrize("typed", ["", "12345", "hello", "+91 12345 67890 123"])
def test_a_wrong_number_is_refused(typed):
    with pytest.raises(numbers.BadNumber):
        numbers.to_international(typed)


def test_only_the_last_four_digits_for_admins():
    assert numbers.last_four("+919876543210") == "ends in 3210"
    assert numbers.last_four(None) == "Unknown"
