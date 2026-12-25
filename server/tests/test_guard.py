"""Sentences the AI may and may not say."""
import pytest

from app import guard


@pytest.mark.parametrize("claim", ["You're booked!", "I've booked you in for Friday.", "That's all confirmed.", "Your appointment is confirmed.", "Perfect, see you on Friday!", "You're booked, so if anything changes just call.", "I’ve reserved that for you."])
def test_a_booking_is_only_claimed_after_it_is_saved(claim):
    assert guard.check(claim, [], set()) == guard.NOTHING_BOOKED
    assert guard.check(claim, ["book_appointment"], set()) == claim
    assert guard.check(claim, ["take_message"], set()) == guard.NOTHING_BOOKED


@pytest.mark.parametrize("claim", ["I've cancelled your order.", "You've been refunded.", "That's now cancelled."])
def test_things_no_agent_can_do_are_never_claimed(claim):
    assert guard.check(claim, ["book_appointment", "take_message"], set()) == guard.CANNOT


def test_a_message_is_only_claimed_after_it_is_saved():
    assert guard.check("I've passed that on to the team.", [], set()) == guard.NOT_SENT
    assert guard.check("I've passed that on to the team.", ["take_message"], set()) == "I've passed that on to the team."


@pytest.mark.parametrize("fine", ["What day would you like it booked for?", "Once you're booked, I'll tell you about parking.", "It isn't booked yet.", "We're closed on Mondays.", "Sure, what name is it for?", "Friday's quite busy."])
def test_ordinary_sentences_pass(fine):
    assert guard.check(fine, [], {400}) == fine


@pytest.mark.parametrize("promise", ["I'll transfer you now.", "Let me put you through to the manager.", "I'm connecting you with Asha.", "I can put you through if you like."])
def test_a_promise_to_transfer_is_noticed(promise):
    assert guard.promises_transfer(promise)


@pytest.mark.parametrize("fine", ["I can't transfer you right now.", "I'll put you down for Friday?", "Let me check that."])
def test_other_sentences_are_not_transfers(fine):
    assert not guard.promises_transfer(fine)


def test_money_is_found_in_figures_and_words():
    assert guard.amounts("₹1,200 or 300 rupees, maybe two thousand five hundred rupees") == {1200, 300, 2500}
    assert guard.amounts("half past ten, for two people, on the 22nd") == set()
    assert guard.amounts("a hundred and fifty dollars") == {150}


def test_a_multiple_of_a_real_price_is_not_a_price():
    assert guard.check("A colour is 1200 rupees.", [], {400}) == guard.NO_PRICE
    assert guard.check("Three haircuts come to 1200 rupees in all.", [], {400}) != guard.NO_PRICE
