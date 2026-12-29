"""Trip repair after a flight delay: what is affected, which routes remain, what each one saves."""
from datetime import timedelta

from app import rules
from app import travel_data as td


def find_disruption(outbound_id: str) -> dict | None:
    legs = [leg["id"] for leg in td.get_itinerary(outbound_id)["legs"]]
    return next((d for d in td.load("flights")["disruptions"] if d["leg"] in legs), None)


def chosen_plan(trip: dict) -> dict:
    return next(p for p in trip["plans"] if p["id"] == trip["chosen_plan"])


def _connection_ok(itinerary: dict) -> bool:
    minimum = timedelta(minutes=td.load("places")["min_connection_minutes"])
    return all(gap >= minimum for gap in rules.connection_gaps(itinerary["legs"]))


def _new_legs(itinerary: dict, original: dict) -> list[dict]:
    old = {leg["id"] for leg in original["legs"]}
    return [leg for leg in itinerary["legs"] if leg["id"] not in old]


def find_routes(plan: dict, disruption: dict) -> list[dict]:
    """Every way to still reach the destination from where the traveller is when the delay is announced."""
    original = td.get_itinerary(plan["outbound"]["id"], disruption)
    ids = [leg["id"] for leg in original["legs"]]
    flown = ids[:ids.index(disruption["leg"])]
    now = td.local_time(disruption["announced_at"], disruption["airport"])
    found = []
    for item in td.load("flights")["itineraries"]:
        route = td.get_itinerary(item["id"], disruption)
        legs = route["legs"]
        if [leg["id"] for leg in legs[:len(flown)]] != flown or len(legs) <= len(flown):
            continue
        following = legs[len(flown)]
        if (legs[0]["from"], legs[-1]["to"]) == (plan["outbound"]["from"], plan["outbound"]["to"]) \
                and td.local_time(following["dep"], following["from"]) >= now:
            found.append(route)
    return sorted(found, key=lambda r: r["legs"][-1]["arr"])


def evaluate(traveller: dict, trip: dict, outbound_id: str, changes: dict | None = None) -> dict:
    """Same checks as a new plan. The delayed airline rebooks for free; another airline costs a new ticket."""
    plan, disruption = chosen_plan(trip), trip["disruption"]
    original, route = td.get_itinerary(plan["outbound"]["id"]), td.get_itinerary(outbound_id)
    airline = next(leg["carrier"] for leg in original["legs"] if leg["id"] == disruption["leg"])
    free = all(leg["carrier"] == airline for leg in _new_legs(route, original))
    rebooking = disruption["rebooking_fee"] if free else td.to_xaf(route["price"], route["currency"])
    checked = rules.evaluate_plan(traveller, trip["brief"], outbound_id, plan["return"]["id"], plan["hotel"]["id"],
                                  disruption=disruption, changes=changes, flights_xaf=plan["flights_xaf"] + rebooking)
    checked["rebooking_xaf"] = rebooking
    checked["hotel_changed"] = (checked["check_in"], checked["check_out"]) != (plan["check_in"], plan["check_out"])
    checked["difference_xaf"] = checked["total_xaf"] - plan["total_xaf"]
    return checked


def meeting_options(traveller: dict, trip: dict, outbound_id: str) -> dict[str, list[dict]]:
    """For each meeting, the actions that really work on this route. An empty list means it is lost."""
    options = {}
    known = {m["id"]: m for m in rules.meetings_in(trip["brief"], traveller["id"])}
    for meeting in evaluate(traveller, trip, outbound_id)["meetings"]:
        if meeting["ok"]:
            options[meeting["id"]] = [{"action": "keep"}]
            continue
        details = known[meeting["id"]]
        candidates = [{"action": "move", "start": s} for s in details["alternative_starts"]]
        if details["online_possible"]:
            candidates.append({"action": "online"})
        options[meeting["id"]] = []
        for change in candidates:
            result = evaluate(traveller, trip, outbound_id, {meeting["id"]: change})
            fits = next(m for m in result["meetings"] if m["id"] == meeting["id"])["ok"]
            if fits and not any(p["code"] == "meetings_overlap" for p in result["problems"]):
                options[meeting["id"]].append(change)
    return options


def messages_needed(checked: dict) -> list[str]:
    """Who must be told: contacts of changed meetings, and the hotel if the dates change."""
    return [m["id"] for m in checked["meetings"] if m["action"] != "keep"] + (["hotel"] if checked["hotel_changed"] else [])


def describe_delay(traveller: dict, trip_plan: dict, brief: dict, disruption: dict) -> dict:
    """What the delay breaks if nobody reacts: the airline only offers its own next flight."""
    original = td.get_itinerary(trip_plan["outbound"]["id"], disruption)
    leg = next(leg for leg in original["legs"] if leg["id"] == disruption["leg"])
    missed = not _connection_ok(original)
    expected = original
    if missed:
        expected = next(r for r in find_routes(trip_plan, disruption)
                        if _connection_ok(r) and all(x["carrier"] == leg["carrier"] for x in r["legs"]))
    trip = {"plans": [trip_plan], "chosen_plan": trip_plan["id"], "brief": brief, "disruption": disruption}
    checked = evaluate(traveller, trip, expected["id"])
    airports = td.load("places")["airports"]
    return {
        **disruption, "carrier": leg["carrier"], "from_city": airports[leg["from"]]["city"], "to_city": airports[leg["to"]]["city"],
        "new_dep": leg["dep"], "connection_missed": missed, "expected_arrival": checked["outbound"]["arr"],
        "at_risk": [m["id"] for m in checked["meetings"] if not m["ok"]],
    }
