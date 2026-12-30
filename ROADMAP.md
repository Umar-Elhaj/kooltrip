# Roadmap

**Goal: Kooltrip, our business-trip agent, finished, deployed, documented and registered by 30 December 2026.**

The agent is designed for companies worldwide. The demo uses one route, Douala to Dubai, so that it is finished and reliable in time.

## Plan to 30 December

| Day | Backend (server and agent) | Frontend (what the user sees) | Integration (connecting both) | Done when |
|---|---|---|---|---|
| **Sat 26 Dec (done)** | FastAPI project, database, simulated travel data | Page structure and visual style | Agree on the API: the messages exchanged by screen and server | The server starts and shows an empty app page |
| **Sun 27 Dec (done)** | Agent, Gemini connection, tools, budget and date checks, approval rule | Trip screen: conversation, agent steps, plan cards, Approve button | Connect request, live steps, plans and approval. **First deployment: get the app online early** | A request typed in the browser produces plans, and nothing is booked without approval |
| **Mon 28 Dec (done on 29 Dec, without the expense report)** | Flight delay, affected items, repair, draft messages | Timeline with conflicts in red; trip file with costs and action log | Connect delay, repair and second approval; update the online version | The full demo runs in the browser |
| **Tue 29 Dec** | Error handling, data deletion, limits on use | Phone layout, French and English, clear error messages | Full tests, timing measurements, **final deployment** with access code and daily limit, test the link on another device. **No new features after midday** | Someone else can run the demo from a link |
| **Wed 30 Dec** | Critical fixes only | Critical fixes only | Pitch deck, demo video, summary report, **registration with the prototype link** | Registration confirmed and submission files ready |

Each day ends with a version that works in the browser. We do not leave the connection between screen and server to the end.

If submissions are not open on 30 December, we keep the files ready and upload them when they open.

## First version

**Included**
- One traveller, up to three meetings
- Cities, currencies, time zones and visa rules stored as data, so new countries can be added without rewriting the agent
- French and English
- Simulated flights, hotels and bookings, clearly labelled
- One disruption: a delayed flight

**Not included**
- Real payments or bookings
- Predicting future ticket prices
- WhatsApp connection
- Several travellers or a mobile app

## If we fall behind

Cut in this order: third trip plan, French interface, expense report, visual polish.

Never cut: approval before booking, replanning after the delay, data protection, demo video.

## What the user must provide

| Needed | By |
|---|---|
| API key for an AI model (stored in a local `.env` file, never pasted in chat) | Done, 26 Dec |
| GitHub and Render accounts (free), for the online link | 27 Dec |
| Solo or team, and members' names for the form | 29 Dec |
| Voice or presenter for the demo video | 30 Dec |

## After 30 December

1. **Overstay-prevention agent (Best Personal).** Starts once the business entry is ready, if time remains before the January closing day. It must rely on official rules, promote legal travel only and never help anyone avoid the authorities.
2. **Improve the business agent** until submissions close.
3. **If selected:** semi-final pitch day in March 2027; Grand Final in Dubai in the first week of May 2027, with a fully working agent. Before then, replace simulated data with real travel services and test with real companies.

## Main risks

| Risk | Response |
|---|---|
| Registration closed on 28 December 2026 (official page, checked 29 December) | If not registered, write to the organizers at once. Project submission runs until 4 January 2027 |
| Free Gemini limit reached | Keep AI calls low; show a clear message; keep a recorded demo |
| Strong competitors: Otto, Navan and Mindtrip | Lead with whole-trip repair, passport-aware routes and the assistant's role; never claim nobody else rebooks |
| The online link is asleep or down when judges open it | Test it before submission; warn about the one-minute wake-up; provide the video |
| The AI makes a wrong decision | Fixed code handles budgets, dates and conflicts; a person approves actions |
| The live demo fails | Keep a recorded version and data that works offline |
