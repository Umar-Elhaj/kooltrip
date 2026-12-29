# Kooltrip: demo scenario and architecture

## The product: a web app

It opens in a browser on a computer or phone, with nothing to install. The jury can try it from a link.

## Demo scenario

All people, companies, flights, hotels and prices are invented and labelled "simulated".

1. **Request.** The assistant writes: "The director must be in Dubai from 10 to 13 February 2027 for three meetings. Budget: 2 million FCFA."
2. **Checks.** The agent reads the traveller profile and calendar, then checks the passport and visa rules. It asks a question if something essential is missing.
3. **Plans.** It shows up to three plans with total cost, travel time and risk for each meeting.
4. **Approval.** The assistant chooses one. Only then are the simulated bookings made.
5. **Disruption.** The presenter clicks "Delay flight". The connection is missed and the first meeting is now impossible.
6. **Repair.** The agent rejects the fastest new route because the traveller lacks the transit visa it requires. It proposes a valid route, decides which meetings to keep, move or hold online, changes the hotel dates and drafts the client messages.
7. **Second approval.** The assistant approves. The agent updates the plan and shows the trip file, costs and action log.

## Screens

| Screen | Content |
|---|---|
| Trip | Conversation, the agent's steps as they happen, plan cards, approval buttons |
| Timeline | Flights, hotel and meetings, with conflicts in red |
| Trip file | Documents, costs, draft messages, action log, delete-data button |

## How it is built

| Part | Choice |
|---|---|
| Screen | HTML, CSS and JavaScript, usable on a phone |
| Server | Python with FastAPI |
| AI | Gemini API; the model name is a setting, so it can be changed |
| Storage | SQLite |
| Travel data | JSON files behind one interface, replaceable later by real services |

The API key stays on the server and is never sent to the browser.

## Who decides what

| AI | Fixed code | Person |
|---|---|---|
| Understands the request | Calculates budget and currency | Chooses the plan |
| Chooses which tools to use | Checks dates, time zones, passport validity and conflicts | Approves bookings and changes |
| Explains options and drafts messages (fixed code adds the dates) | Blocks any action without approval | Approves messages |

## Agent tools

Planning: `set_trip_brief`, `get_meetings`, `check_entry`, `search_flights`, `search_hotels`, `check_plan`, `propose_plans`, `ask_user`

Repair: `get_delay`, `find_routes`, `check_route`, `propose_repair` (includes the draft messages)

Booking is not an AI tool. The server does it only after the person clicks Approve.

## Deployment

| Topic | Choice |
|---|---|
| Host | Render free web service, from a GitHub repository |
| Secrets | Gemini key stored in the host's settings, never in the code |
| Access | Access code for judges, plus a daily limit so strangers cannot use up our Gemini quota |
| Data | Simulated trips only. Free storage is erased on restart, so the demo data is recreated automatically |
| Sleep | The free service sleeps after 15 minutes without visits and takes about one minute to wake. Tell judges, or use a paid plan during judging |
| Backup | The demo video, plus a version that runs on our computer |

## Tests that must pass

- A route needing a transit visa the traveller lacks is rejected.
- A plan over budget is flagged.
- A flight arriving after a meeting starts is rejected.
- An expired passport stops the plan.
- Nothing is booked without approval.
- A delay finds every affected item.
- If the AI is slow or unavailable, the app shows a clear message and loses nothing.
