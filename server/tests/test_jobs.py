"""Reading an owner's job description. The salon text is a permanent test."""
from datetime import time

from app.jobs import read_job

SALON = ("You are the receptionist for my hair salon. Tell callers our prices and timings. We are open 10 am to 8 pm and closed on Mondays. "
         "Take haircut bookings. Never offer discounts. If someone is angry, send the call to me.")


def test_the_salon_text():
    job = read_job(SALON)
    assert job.role == "receptionist"
    assert job.business == "hair salon"
    assert job.duties == ["Tell callers our prices and timings", "Take haircut bookings"]  # problem 10
    assert job.hours[0] is None and all(job.hours[d] == (time(10), time(20)) for d in range(1, 7))  # problem 2
    assert job.limits == ["Never offer discounts"]  # problem 1
    assert [(h.when, h.to, h.phone) for h in job.handover] == [("angry", "owner", None)]  # problem 11
    assert [m.topic for m in job.missing] == ["Prices", "Handover contact", "Cancellation policy"]  # problem 12
    assert [s.name for s in job.services] == ["Haircut"]
    assert job.actions == ["check_times", "book_appointment", "change_appointment"]
    assert job.unsure == []


def test_every_never_becomes_a_limit():
    job = read_job("Take bookings and never offer discounts. Don't discuss other clients. You must not promise a stylist. No refunds. Avoid giving medical advice. Do not take payments")
    assert job.duties == ["Take bookings"]
    assert job.limits == ["Never offer discounts", "Don't discuss other clients", "You must not promise a stylist", "No refunds", "Avoid giving medical advice", "Do not take payments"]


def test_details_the_owner_gave_are_not_asked_for_again():
    job = read_job("Book haircuts. Haircut is ₹400 and colour costs 1,500 rupees. Open 9.30 am to 6 pm every day. Cancellations need a day's notice. If someone asks for a person, transfer them to me on 98765 43210.")
    assert [(s.name, s.price) for s in job.services] == [("Haircut", 400), ("Colour", 1500)]
    assert job.hours == {d: (time(9, 30), time(18)) for d in range(7)}
    assert job.handover[0].when == "asks for a person"
    assert job.handover[0].phone == "+919876543210"
    assert job.missing == []


def test_hours_written_in_other_ways():
    weekdays = read_job("We are open Monday to Friday 9am-5pm and Saturday 10 to 2.").hours
    assert weekdays[0] == weekdays[4] == (time(9), time(17))
    assert weekdays[5] == (time(10), time(14)) and weekdays[6] is None
    assert read_job("Our hours are 10 a.m. to 8 p.m., closed Sundays and Mondays").hours[6] is None
    assert read_job("Timings: Tuesday and Thursday 11 am to 7 pm").hours == {0: None, 1: (time(11), time(19)), 2: None, 3: (time(11), time(19)), 4: None, 5: None, 6: None}


def test_order_support():
    job = read_job("You handle order support for my shop. Tell callers where their order is. Record a ticket if something arrived damaged. Never give refunds.")
    assert job.role == "order support"
    assert job.actions == ["look_up_order", "open_ticket"]
    assert job.limits == ["Never give refunds"]
    assert job.duties == ["Tell callers where their order is", "Record a ticket if something arrived damaged"]


def test_anything_unclear_goes_back_to_the_owner():
    job = read_job("Parking is behind the building. Blue ones on alternate weeks.")
    assert [(f.topic, f.value) for f in job.facts] == [("Parking", "Parking is behind the building")]
    assert job.unsure == ["Blue ones on alternate weeks"]
    assert job.duties == []


def test_nothing_is_invented_from_empty_text():
    job = read_job("  ")
    assert (job.duties, job.limits, job.facts, job.services, job.hours, job.actions) == ([], [], [], [], None, [])


def test_how_long_each_service_takes():
    services = lambda text: [(s.name, s.price, s.minutes) for s in read_job(text).services]
    assert services("A haircut is 400 rupees and takes 30 minutes. A colour costs 1500 and takes an hour and a half.") == [("Haircut", 400, 30), ("Colour", 1500, 90)]
    assert services("Haircut ₹400, 45 mins. Facial ₹900, 1 hour. Bridal makeup ₹8,000, 2.5 hours.") == [("Haircut", 400, 45), ("Facial", 900, 60), ("Bridal makeup", 8000, 150)]
    assert services("Haircut is ₹400 and colour costs 1,500 rupees") == [("Haircut", 400, 30), ("Colour", 1500, 30)]
    assert services("Take haircut bookings. A haircut takes 45 minutes.") == [("Haircut", None, 45)]


def test_a_never_about_passing_calls_is_a_limit_and_not_permission():
    job = read_job("Never transfer calls to me after 8 pm. Do not put callers through to my wife. If someone is angry, send the call to me.")
    assert job.limits == ["Never transfer calls to me after 8 pm", "Do not put callers through to my wife"]
    assert [(h.when, h.to) for h in job.handover] == [("angry", "owner")]


def test_a_title_and_a_day_off_on_their_own_are_understood():
    job = read_job("Front desk for Glow Hair Salon. We're open every day, 10 am to 8 pm. Closed on Mondays.")
    assert (job.role, job.business, job.unsure) == ("receptionist", "Glow Hair Salon", [])
    assert job.hours[0] is None and job.hours[1] is not None


def test_a_day_off_said_before_the_hours_still_counts():
    job = read_job("Closed on Sundays. We're open 9 am to 5 pm.")
    assert job.hours[6] is None and job.hours[5] is not None and job.unsure == []


def test_an_order_support_job_is_recognised_by_its_first_words():
    job = read_job("Order support for the Glow Hair Salon online shop. Look up orders and tell callers where they are. Never give refunds.")
    assert (job.role, job.business) == ("order support", "Glow Hair Salon online shop") and "look_up_order" in job.actions
