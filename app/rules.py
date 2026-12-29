"""Fixed checks. The AI proposes; this module decides whether a plan is valid."""
from datetime import date, datetime, timedelta

from app import travel_data as td


def add_months(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    for last in (day.day, 30, 29, 28):
        try:
            return date(year, month + 1, last)
        except ValueError:
            continue
    raise ValueError("Invalid date")


def has_visa(traveller: dict, country: str, on: date) -> bool:
    return any(v["country"] == country and v["valid_until"] >= on.isoformat() for v in traveller["visas"])


def entry_problems(traveller: dict, country: str, purpose: str, first_day: date, last_day: date | None = None) -> list[dict]:
    """purpose is 'entry' or 'transit'. Unknown rules are a problem, never a yes."""
    rule = td.get_entry_rule(traveller["nationality"], country)
    if rule is None:
        return [{"code": "unknown_rules", "country": country}]
    problems = []
    if traveller["passport_expires"] < add_months(first_day, rule["passport_valid_months"]).isoformat():
        problems.append({"code": "passport_expires_too_soon", "country": country})
    if rule[f"{purpose}_visa_required"] and not has_visa(traveller, country, last_day or first_day):
        problems.append({"code": f"{purpose}_visa_missing", "country": country})
    return problems


def _leg_times(leg: dict) -> tuple[datetime, datetime]:
    return td.local_time(leg["dep"], leg["from"]), td.local_time(leg["arr"], leg["to"])


def connection_gaps(legs: list[dict]) -> list[timedelta]:
    return [_leg_times(after)[0] - _leg_times(before)[1] for before, after in zip(legs, legs[1:])]


def flight_summary(itinerary: dict) -> dict:
    legs = itinerary["legs"]
    airports = td.load("places")["airports"]
    start, end = _leg_times(legs[0])[0], _leg_times(legs[-1])[1]
    return {
        "id": itinerary["id"], "carrier": legs[0]["carrier"], "price_xaf": td.to_xaf(itinerary["price"], itinerary["currency"]),
        "from": legs[0]["from"], "to": legs[-1]["to"], "dep": legs[0]["dep"], "arr": legs[-1]["arr"],
        "minutes": int((end - start) / timedelta(minutes=1)),
        "via": [{"airport": leg["to"], "city": airports[leg["to"]]["city"], "country": airports[leg["to"]]["country"]} for leg in legs[:-1]],
    }


def search_flights(origin: str, destination: str, first: date, last: date) -> list[dict]:
    found = []
    for item in td.load("flights")["itineraries"]:
        if item.get("repair_only"):
            continue
        flight = flight_summary(td.get_itinerary(item["id"]))
        if (flight["from"], flight["to"]) == (origin, destination) and first.isoformat() <= flight["dep"][:10] <= last.isoformat():
            found.append(flight)
    return sorted(found, key=lambda f: f["arr"])


def meetings_in(brief: dict, traveller_id: str) -> list[dict]:
    return [m for m in td.get_meetings(traveller_id)
            if m["city"] == brief["city"] and brief["start"] <= m["start"][:10] <= brief["end"]]


def evaluate_plan(traveller: dict, brief: dict, outbound_id: str, return_id: str, hotel_id: str,
                  disruption: dict | None = None, changes: dict | None = None, flights_xaf: int | None = None) -> dict:
    """Full calculation of a plan. Any entry in 'problems' makes the plan invalid.
    A repair adds the delay, the changed meetings and the flight cost already paid."""
    places = td.load("places")
    airport = brief["airport"]
    out, back = td.get_itinerary(outbound_id, disruption), td.get_itinerary(return_id)
    hotel = next((h for h in td.load("hotels") if h["id"] == hotel_id), None)
    if not out or not back or not hotel:
        return {"problems": [{"code": "unknown_option"}], "warnings": []}
    out_info, back_info = flight_summary(out), flight_summary(back)
    problems, warnings = [], []
    if (out_info["from"], out_info["to"]) != (traveller["home_airport"], airport) or \
       (back_info["from"], back_info["to"]) != (airport, traveller["home_airport"]):
        return {"problems": [{"code": "wrong_route"}], "warnings": []}

    arrival = td.local_time(out_info["arr"], airport)
    departure = td.local_time(back_info["dep"], airport)
    if departure <= arrival:
        return {"problems": [{"code": "return_before_arrival"}], "warnings": []}

    country = places["airports"][airport]["country"]
    problems += entry_problems(traveller, country, "entry", arrival.date(), departure.date())
    for legs in (out["legs"], back["legs"]):
        for before, after, gap in zip(legs, legs[1:], connection_gaps(legs)):
            if gap < timedelta(minutes=places["min_connection_minutes"]):
                problems.append({"code": "connection_too_short", "airport": before["to"]})
            hub = places["airports"][before["to"]]["country"]
            problems += entry_problems(traveller, hub, "transit", _leg_times(before)[1].date(), _leg_times(after)[0].date())

    meetings = []
    transfer = places["transfer_minutes"][airport]
    ready = arrival + timedelta(minutes=places["arrival_buffer_minutes"])
    for m in meetings_in(brief, traveller["id"]):
        change = (changes or {}).get(m["id"], {"action": "keep"})
        start_text = change.get("start") or m["start"]
        start = td.local_time(start_text, airport)
        travel = 0 if change["action"] == "online" else transfer[m["district"]]
        margin = int((start - ready) / timedelta(minutes=1)) - travel
        leave = start + timedelta(minutes=m["minutes"] + travel + places["departure_buffer_minutes"])
        ok = margin >= 0 and leave <= departure
        meetings.append({"id": m["id"], "title": m["title"], "with": m["with"], "district": m["district"], "minutes": m["minutes"],
                         "start": start_text, "original_start": m["start"], "action": change["action"], "margin_minutes": margin, "ok": ok,
                         "hotel_minutes": places["district_minutes"][hotel["district"]][m["district"]]})
        if not ok:
            problems.append({"code": "misses_meeting", "meeting": m["title"]})
    meetings.sort(key=lambda m: m["start"])
    for first, second in zip(meetings, meetings[1:]):
        travel = 0 if "online" in (first["action"], second["action"]) else places["district_minutes"][first["district"]][second["district"]]
        free = td.local_time(first["start"], airport) + timedelta(minutes=first["minutes"] + travel)
        if free > td.local_time(second["start"], airport):
            problems.append({"code": "meetings_overlap", "meeting": second["title"]})
    if meetings and arrival.hour < 6 and meetings[0]["start"][:10] == out_info["arr"][:10]:
        warnings.append({"code": "short_rest"})

    # A room is needed for the night before an arrival earlier than 06:00.
    check_in = (arrival - timedelta(hours=6)).date()
    nights = max((departure.date() - check_in).days, 1)
    if flights_xaf is None:
        flights_xaf = out_info["price_xaf"] + back_info["price_xaf"]
    hotel_xaf = td.to_xaf(hotel["price_per_night"] * nights, hotel["currency"])
    total = flights_xaf + hotel_xaf
    budget = brief["budget_xaf"]
    if budget is not None and total > budget:
        warnings.append({"code": "over_budget", "amount_xaf": total - budget})
    return {
        "outbound": out_info, "return": back_info,
        "hotel": {k: hotel[k] for k in ("id", "name", "district", "stars")},
        "nights": nights, "check_in": check_in.isoformat(), "check_out": departure.date().isoformat(),
        "flights_xaf": flights_xaf, "hotel_xaf": hotel_xaf, "total_xaf": total, "budget_xaf": budget,
        "meetings": meetings, "problems": problems, "warnings": warnings,
    }
