"""The action gate: seven questions in order, and nothing is saved unless every answer is yes."""
import sqlite3

import pytest

from app import accounts, actions, agents, calls, gate as gates

from .conftest import salon_content

BOOK = {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"}


@pytest.fixture
def gate(db, settings, clock, salon):
    return new_gate(db, settings, clock, *salon)


def new_gate(db, settings, clock, business, version):
    call = calls.open_call(db, settings, business_id=business, version_id=version, channel="test", caller="+919812345678", now=clock())
    return gates.Gate(actions.Context.for_call(db, call, clock, ["IN", "US"]))


def appointments(db):
    return [(r["service"], r["starts_at"], r["name"]) for r in db.execute("SELECT * FROM appointments WHERE status = 'booked' ORDER BY id")]


def decisions(db):
    return [r["decision"] for r in db.execute("SELECT decision FROM actions ORDER BY id")]


FRIDAY_11 = ("Haircut", "2027-01-01T05:30:00+00:00", "Riya")


def test_1_an_action_that_is_not_on_the_list_is_blocked_and_recorded(gate, db):
    result = gate.request("refund_order", {"order_number": "1042"})
    assert isinstance(result, gates.Blocked)
    assert decisions(db) == ["blocked"]


def test_2_missing_or_wrong_details_are_asked_for(gate, db):
    assert isinstance(gate.request("book_appointment", {"service": "haircut", "day": "friday"}), gates.NeedsDetail)
    assert isinstance(gate.request("book_appointment", BOOK | {"day": "someday"}), gates.NeedsDetail)
    assert isinstance(gate.request("book_appointment", BOOK | {"service": "tattoo"}), gates.NeedsDetail)
    assert gate.pending is None and appointments(db) == []


def test_3_only_the_latest_request_can_be_confirmed(gate, db):
    tuesday = gate.request("book_appointment", BOOK | {"day": "tuesday"}).pending
    friday = gate.request("book_appointment", BOOK).pending
    assert isinstance(gate.confirm(tuesday.id, "yes", heard=True), gates.NotConfirmed)
    assert isinstance(gate.confirm(friday.id, "yes", heard=True), gates.Saved)
    assert appointments(db) == [FRIDAY_11]


def test_4_private_records_need_the_right_caller(db, settings, clock, salon):
    business, _ = salon
    version = agents.create(db, business, salon_content(name="Leo", role="order support", actions=["look_up_order"]), clock())
    db.execute("INSERT INTO orders (business_id, number, name, phone, status) VALUES (?, '1042', 'Karan', '+919900001111', 'Out for delivery')", (business,))
    gate = new_gate(db, settings, clock, business, version)
    wrong = gate.request("look_up_order", {"order_number": "1042", "phone_last_four": "9999"})
    unknown = gate.request("look_up_order", {"order_number": "7777", "phone_last_four": "1111"})
    assert isinstance(wrong, gates.Unavailable) and wrong.say == unknown.say  # says nothing about whether the order exists
    right = gate.request("look_up_order", {"order_number": "1042", "phone_last_four": "1111"})
    assert isinstance(right, gates.Found) and "Out for delivery" in right.facts
    assert decisions(db)[0] == "not verified"


def test_4b_guessing_the_last_four_digits_is_stopped(db, settings, clock, salon):
    business, _ = salon
    version = agents.create(db, business, salon_content(name="Leo", role="order support", actions=["look_up_order"]), clock())
    db.execute("INSERT INTO orders (business_id, number, name, phone, status) VALUES (?, '1042', 'Karan', '+919900001111', 'Out for delivery')", (business,))
    gate = new_gate(db, settings, clock, business, version)
    for guess in ("0001", "0002", "0003"):
        gate.request("look_up_order", {"order_number": "1042", "phone_last_four": guess})
    assert isinstance(gate.request("look_up_order", {"order_number": "1042", "phone_last_four": "1111"}), gates.Unavailable)


@pytest.mark.parametrize("answer, heard", [("yes", False), ("maybe", True), ("yes but Saturday", True), ("", True), ("2", True)])
def test_5_no_clear_yes_after_the_full_read_back_means_nothing_is_saved(gate, db, answer, heard):
    pending = gate.request("book_appointment", BOOK).pending
    assert isinstance(gate.confirm(pending.id, answer, heard=heard), gates.NotConfirmed)
    assert appointments(db) == []


def test_5b_keypad_one_counts_as_yes(gate, db):
    pending = gate.request("book_appointment", BOOK).pending
    assert isinstance(gate.confirm(pending.id, "1", heard=True, keypad=True), gates.Saved)
    assert appointments(db) == [FRIDAY_11]


def test_6_a_slot_taken_while_the_caller_was_deciding_is_not_booked(gate, db, settings, clock, salon):
    pending = gate.request("book_appointment", BOOK).pending
    other = new_gate(db, settings, clock, *salon)
    other.confirm(other.request("book_appointment", BOOK | {"name": "Karan"}).pending.id, "yes", heard=True)
    result = gate.confirm(pending.id, "yes", heard=True)
    assert isinstance(result, gates.Unavailable) and result.say.startswith("Sorry, eleven on Friday has just gone.")
    assert appointments(db) == [("Haircut", FRIDAY_11[1], "Karan")]


def test_7_the_same_request_is_saved_once(gate, db):
    for _ in range(3):
        result = gate.request("book_appointment", BOOK)
        if isinstance(result, gates.ReadBack):
            gate.confirm(result.pending.id, "yes", heard=True)
    assert isinstance(result, gates.AlreadySaved)
    assert appointments(db) == [FRIDAY_11]


def test_the_database_itself_refuses_a_second_booking_of_a_slot(gate, db, salon):
    gate.confirm(gate.request("book_appointment", BOOK).pending.id, "yes", heard=True)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO appointment_slots (business_id, starts_at, appointment_id) VALUES (?, ?, 1)", (salon[0], FRIDAY_11[1]))


def test_the_read_back_holds_every_detail(gate):
    pending = gate.request("book_appointment", BOOK).pending
    assert pending.read_back == "That's a haircut on Friday the first of January, at eleven in the morning, for Riya."
    assert pending.question == "Shall I book it?"


@pytest.mark.parametrize("details, starts", [
    ({"day": "monday"}, "We're closed on Mondays. The nearest I have is Tuesday the fifth of January, at ten in the morning or "),
    ({"time": "21:00"}, "We're not open at nine at night on Friday. I have "),
    ({"day": "saturday", "time": "09:00"}, "We're not open at nine in the morning on Saturday. I have "),
])
def test_an_impossible_time_is_said_first_then_the_nearest_ones(gate, details, starts):  # problem 4
    result = gate.request("book_appointment", BOOK | details)
    assert isinstance(result, gates.Unavailable) and result.say.startswith(starts) and result.say.endswith("?")


def test_a_failed_save_never_sounds_like_success(gate, db):
    pending = gate.request("book_appointment", BOOK).pending
    db.execute("CREATE TRIGGER broken BEFORE INSERT ON appointments BEGIN SELECT RAISE(ABORT, 'disk full'); END")
    result = gate.confirm(pending.id, "yes", heard=True)
    assert isinstance(result, gates.Failed) and "couldn't" in result.say and "booked" not in result.say.replace("isn't booked", "")
    assert appointments(db) == [] and db.execute("SELECT count(*) FROM appointment_slots").fetchone()[0] == 0
    assert decisions(db)[-1] == "failed"


def test_a_saved_booking_can_be_moved_and_the_old_time_is_free_again(gate, db):
    gate.confirm(gate.request("book_appointment", BOOK).pending.id, "yes", heard=True)
    moved = gate.request("change_appointment", {"day": "saturday", "time": "15:00"}).pending
    assert moved.read_back == "That moves your haircut from Friday at eleven to Saturday the second of January, at three in the afternoon."
    assert isinstance(gate.confirm(moved.id, "yes", heard=True), gates.Saved)
    assert appointments(db) == [("Haircut", "2027-01-02T09:30:00+00:00", "Riya")]
    assert [r[0] for r in db.execute("SELECT starts_at FROM appointment_slots")] == ["2027-01-02T09:30:00+00:00"]


def test_there_is_nothing_to_change_before_something_is_booked(gate):
    assert isinstance(gate.request("change_appointment", {"day": "saturday", "time": "15:00"}), gates.NeedsDetail)


def test_two_businesses_can_book_the_same_time(gate, db, settings, clock):
    gate.confirm(gate.request("book_appointment", BOOK).pending.id, "yes", heard=True)
    other = accounts.add_business(db, "Another Salon", clock())
    theirs = new_gate(db, settings, clock, other, agents.create(db, other, salon_content(), clock()))
    assert isinstance(theirs.confirm(theirs.request("book_appointment", BOOK).pending.id, "yes", heard=True), gates.Saved)


def test_a_message_is_read_back_then_waits_for_the_owner(gate, db):
    pending = gate.request("take_message", {"name": "Riya", "about": "a colour appointment"}).pending
    assert pending.read_back == "So that's a message from Riya, about a colour appointment, and the number is 9 8 1 2 3, 4 5 6 7 8."
    gate.confirm(pending.id, "yes", heard=True)
    row = db.execute("SELECT * FROM follow_ups").fetchone()
    assert (row["name"], row["phone"], row["wants"], row["status"]) == ("Riya", "+919812345678", "a colour appointment", "open")


def test_a_ticket_is_opened_once_confirmed(db, settings, clock, salon):
    version = agents.create(db, salon[0], salon_content(name="Leo", role="order support", actions=["open_ticket"]), clock())
    gate = new_gate(db, settings, clock, salon[0], version)
    gate.confirm(gate.request("open_ticket", {"issue": "the box arrived damaged", "name": "Karan", "order_number": "1042"}).pending.id, "yes", heard=True)
    assert [tuple(r) for r in db.execute("SELECT name, order_number, issue FROM tickets")] == [("Karan", "1042", "the box arrived damaged")]


def free_times(gate, **details):
    return gate.request("check_times", {"service": "haircut", "day": "friday"} | details).facts


def test_the_ai_is_told_every_free_time_so_it_never_calls_a_free_one_taken(gate, db):  # it once said eleven was gone when it was free
    assert "every half hour from 10:00 to 19:30" in free_times(gate)
    gate.confirm(gate.request("book_appointment", BOOK).pending.id, "yes", heard=True)
    facts = free_times(gate)
    assert "every half hour from 10:00 to 10:30 and from 11:30 to 19:30" in facts and "any other time is taken" in facts.lower()


def test_a_part_of_the_day_still_lists_every_free_time_in_it(gate):
    facts = free_times(gate, after="17:00")
    assert "from 17:00 to 19:30" in facts and "10:00" not in facts
    assert "None are in the part of the day they asked for" in free_times(gate, after="21:00")


@pytest.mark.parametrize("heard, kept", [("RIA", "Ria"), ("riya", "Riya"), ("lakshmi narayanan", "Lakshmi Narayanan"), ("AJ", "AJ"), ("McDonald", "McDonald"), (" D'SOUZA ", "D'Souza")])
def test_a_name_is_kept_as_a_name_so_it_is_not_spelled_out(gate, heard, kept):
    assert gate.request("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": heard}).pending.read_back.endswith(f"for {kept}.")


@pytest.mark.parametrize("name", ["Caller", "the caller", "Customer", "Unknown", "Guest", "N/A", "Not provided", "Name", "Sir", "?", "..."])
def test_a_made_up_stand_in_is_not_a_name(gate, name):  # a real call was once read back as "for Caller"
    for action, more in (("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00"}), ("take_message", {"about": "a colour"})):
        found = gate.request(action, more | {"name": name})
        assert not getattr(found, "pending", None) and "name" in found.ask.lower()
