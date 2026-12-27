const TEXT = {
  en: {
    simulated: "Demo with simulated data", title: "Tell Kooltrip where the boss needs to be",
    lead: "It plans the trip around the meetings, and asks you before booking anything.",
    label: "Trip request", submit: "Plan this trip", board: "Meetings to protect", free: "No meetings",
    sample: "Amina must be in Dubai from 10 to 13 February 2027 for three meetings. Budget: 2 million FCFA.",
    working: "Kooltrip is working on the trip…", ready: "Plans ready. Nothing is booked yet.", booked: "Approved. The simulated bookings are made.",
    answer: "Answer", codeLabel: "Access code", codeSubmit: "Open the demo",
    needCode: "This demo is private. Enter the access code you received.", wrongCode: "This code is not correct.",
    ai_not_configured: "The AI key is missing on the server.", ai_limit: "The free AI limit is reached for now. Your request is saved: try again later.",
    ai_down: "The AI is not responding. Your request is saved: try again in a moment.", no_plan: "No valid plan was found. Change the dates or the request, then try again.",
    daily_limit: "The demo has reached its daily limit. Try again tomorrow.", interrupted: "The connection was interrupted. Try again.",
    conflict: "This plan can no longer be approved. Plan the trip again.",
    choose: "Choose a plan", chooseLead: "Kooltrip books only the plan you approve.", bookedTitle: "Approved trip", bookedLead: "Simulated booking references. No real purchase was made.",
    approve: "Approve and book", approving: "Booking…", budget: "Budget", outbound: "Outbound", return: "Return", hotel: "Hotel", meetings: "Time to spare before each meeting",
    night: "night", nights: "nights", stars: "stars", via: "via", ref: "Reference",
    over_budget: "Over budget by", short_rest: "Night arrival: little rest before the first meeting.",
    countries: { AE: "United Arab Emirates", FR: "France", ET: "Ethiopia", TR: "Türkiye" },
    step: {
      brief: (d) => `Trip understood: ${d.city}, ${dayText(d.start)} to ${dayText(d.end)}${d.budget_xaf ? `, budget ${money(d.budget_xaf)}` : ""}`,
      meetings: (d) => `${d.count} meetings to protect`, flights: (d) => `${d.count} flight options found`, hotels: (d) => `${d.count} hotels compared`,
      entry: (d) => d.allowed ? `${country(d.country)}: ${d.purpose} allowed` : `${country(d.country)} ruled out: ${problems(d.problems)}`,
      plan_check: (d) => d.ok ? `Valid combination: ${money(d.total_xaf)}` : `Combination rejected: ${problems(d.problems)}`,
    },
    problem: { transit_visa_missing: "transit visa missing", entry_visa_missing: "entry visa missing", passport_expires_too_soon: "passport expires too soon",
      unknown_rules: "entry rules unknown", misses_meeting: "a meeting would be missed", connection_too_short: "connection too short" }, otherProblem: "not possible",
    delete: "Delete this request", deleted: "Request deleted.",
    offline: "Kooltrip's server is not responding. Check that it is running, then try again.",
    invalid: "Describe the trip in 10 to 1,000 characters.",
    online: "can be held online", inPerson: "in person only",
    ramadan: "Ramadan is expected during this trip: working hours are shorter, so avoid daytime meals.",
  },
  fr: {
    simulated: "Démo avec données simulées", title: "Dites à Kooltrip où votre patron doit être",
    lead: "Il organise le voyage autour des réunions et demande votre accord avant toute réservation.",
    label: "Demande de voyage", submit: "Organiser ce voyage", board: "Réunions à protéger", free: "Aucune réunion",
    sample: "Amina doit être à Dubaï du 10 au 13 février 2027 pour trois réunions. Budget : 2 millions de FCFA.",
    working: "Kooltrip prépare le voyage…", ready: "Les plans sont prêts. Rien n'est encore réservé.", booked: "Approuvé. Les réservations simulées sont faites.",
    answer: "Répondre", codeLabel: "Code d'accès", codeSubmit: "Ouvrir la démo",
    needCode: "Cette démo est privée. Saisissez le code d'accès reçu.", wrongCode: "Ce code n'est pas correct.",
    ai_not_configured: "La clé de l'IA manque sur le serveur.", ai_limit: "La limite gratuite de l'IA est atteinte pour l'instant. Votre demande est enregistrée : réessayez plus tard.",
    ai_down: "L'IA ne répond pas. Votre demande est enregistrée : réessayez dans un instant.", no_plan: "Aucun plan valable trouvé. Modifiez les dates ou la demande, puis réessayez.",
    daily_limit: "La démo a atteint sa limite du jour. Réessayez demain.", interrupted: "La connexion a été interrompue. Réessayez.",
    conflict: "Ce plan ne peut plus être approuvé. Relancez l'organisation du voyage.",
    choose: "Choisissez un plan", chooseLead: "Kooltrip réserve uniquement le plan que vous approuvez.", bookedTitle: "Voyage approuvé", bookedLead: "Références de réservation simulées. Aucun achat réel n'a été fait.",
    approve: "Approuver et réserver", approving: "Réservation…", budget: "Budget", outbound: "Aller", return: "Retour", hotel: "Hôtel", meetings: "Marge avant chaque réunion",
    night: "nuit", nights: "nuits", stars: "étoiles", via: "via", ref: "Référence",
    over_budget: "Dépassement du budget :", short_rest: "Arrivée de nuit : peu de repos avant la première réunion.",
    countries: { AE: "Émirats arabes unis", FR: "France", ET: "Éthiopie", TR: "Turquie" },
    step: {
      brief: (d) => `Voyage compris : ${d.city === "Dubai" ? "Dubaï" : d.city}, du ${dayText(d.start)} au ${dayText(d.end)}${d.budget_xaf ? `, budget ${money(d.budget_xaf)}` : ""}`,
      meetings: (d) => `${d.count} réunions à protéger`, flights: (d) => `${d.count} options de vol trouvées`, hotels: (d) => `${d.count} hôtels comparés`,
      entry: (d) => d.allowed ? `${country(d.country)} : ${d.purpose === "transit" ? "transit autorisé" : "entrée autorisée"}` : `${country(d.country)} écarté : ${problems(d.problems)}`,
      plan_check: (d) => d.ok ? `Combinaison valable : ${money(d.total_xaf)}` : `Combinaison refusée : ${problems(d.problems)}`,
    },
    problem: { transit_visa_missing: "visa de transit manquant", entry_visa_missing: "visa d'entrée manquant", passport_expires_too_soon: "passeport expirant trop tôt",
      unknown_rules: "règles d'entrée inconnues", misses_meeting: "une réunion serait manquée", connection_too_short: "correspondance trop courte" }, otherProblem: "impossible",
    delete: "Supprimer cette demande", deleted: "Demande supprimée.",
    offline: "Le serveur Kooltrip ne répond pas. Vérifiez qu'il est lancé, puis réessayez.",
    invalid: "Décrivez le voyage en 10 à 1 000 caractères.",
    online: "possible en ligne", inPerson: "en personne uniquement",
    ramadan: "Le Ramadan est prévu pendant ce voyage : horaires de travail réduits, évitez les repas en journée.",
  },
};
const DAYS = ["2027-02-10", "2027-02-11", "2027-02-12", "2027-02-13"];
const $ = (id) => document.getElementById(id);
let lang = "en", demo = null, trip = null, steps = [], status = null, busy = false;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

const country = (code) => TEXT[lang].countries[code] || code;
const problems = (list) => [...new Set(list.map((p) => TEXT[lang].problem[p.code] || TEXT[lang].otherProblem))].join(", ");
const money = (xaf) => `${xaf.toLocaleString(lang)} FCFA`;
const dayText = (value) => new Date(`${value.slice(0, 10)}T12:00`).toLocaleDateString(lang, { day: "numeric", month: "short" });
const duration = (minutes) => `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, "0")}`;

function setStatus(key, isError = false) {
  status = key ? { key, isError } : null;
  $("status").textContent = key ? TEXT[lang][key] : "";
  $("status").className = isError ? "error" : "";
}

function renderBoard() {
  if (!demo) return;
  const t = TEXT[lang];
  $("traveller").textContent = `${demo.traveller.name}, ${demo.traveller.company}`;
  $("days").replaceChildren(...DAYS.map((day) => {
    const row = el("div", "", "day");
    const date = new Date(`${day}T12:00`);
    const label = el("div", date.toLocaleDateString(lang, { weekday: "short" }), "date");
    label.append(el("b", String(date.getDate())), date.toLocaleDateString(lang, { month: "short" }));
    const list = el("div");
    const meetings = demo.meetings.filter((m) => m.start.startsWith(day));
    meetings.forEach((m) => {
      const item = el("div", "", "meeting");
      const info = el("div", m.title);
      info.append(el("span", `${m.with}, ${m.district}, ${m.online_possible ? t.online : t.inPerson}`));
      item.append(el("time", m.start.slice(11)), info);
      list.append(item);
    });
    row.append(label, meetings.length ? list : el("div", t.free, "free"));
    return row;
  }));
  const overlaps = demo.calendar_notes.some((n) => n.from <= DAYS.at(-1) && n.to >= DAYS[0]);
  $("note").textContent = t.ramadan;
  $("note").hidden = !overlaps;
}

function renderSteps() {
  $("steps").replaceChildren(...steps.map(({ code, data }) => {
    const refused = data.allowed === false || data.ok === false;
    return el("li", TEXT[lang].step[code](data), refused ? "refused" : "");
  }));
}

function flightLines(flight) {
  const stops = flight.via.map((v) => v.city).join(", ");
  return [
    el("div", `${flight.from} ${dayText(flight.dep)} ${flight.dep.slice(11)} → ${flight.to} ${dayText(flight.arr)} ${flight.arr.slice(11)}`),
    el("small", `${flight.carrier}, ${TEXT[lang].via} ${stops}, ${duration(flight.minutes)}`),
  ];
}

function planCard(plan) {
  const t = TEXT[lang];
  const booked = trip.status === "booked";
  const card = el("article", "", "plan");
  card.append(el("h3", plan.title), el("p", plan.reason, "reason"), el("div", money(plan.total_xaf), "total"));
  if (plan.budget_xaf) card.append(el("div", `${t.budget} ${money(plan.budget_xaf)}`, "budget"));
  const list = el("dl");
  const add = (kind, nodes) => {
    const cell = el("dd");
    cell.append(...nodes);
    const reference = booked && trip.bookings.find((b) => b.type === kind);
    if (reference) cell.append(el("div", `${t.ref} ${reference.reference}`));
    list.append(el("dt", t[kind]), cell);
  };
  add("outbound", flightLines(plan.outbound));
  add("return", flightLines(plan.return));
  add("hotel", [el("div", plan.hotel.name), el("small",
    `${plan.hotel.district}, ${plan.hotel.stars} ${t.stars}, ${plan.nights} ${plan.nights > 1 ? t.nights : t.night}`)]);
  if (plan.meetings.length) add("meetings", plan.meetings.map((m) => {
    const line = el("div", `${m.title}: `);
    line.append(el("b", duration(m.margin_minutes)));
    return line;
  }));
  card.append(list);
  plan.warnings.forEach((w) => card.append(el("p", w.amount_xaf ? `${t[w.code]} ${money(w.amount_xaf)}` : t[w.code], "note")));
  if (!booked) {
    const button = el("button", t.approve);
    button.type = "button";
    button.disabled = busy;
    button.addEventListener("click", () => approve(plan.id, button));
    card.append(button);
  }
  return card;
}

function renderTrip() {
  const t = TEXT[lang];
  const booked = trip?.status === "booked";
  const plans = (trip?.plans || []).filter((p) => !booked || p.id === trip.chosen_plan);
  $("plans").hidden = !plans.length;
  $("plans-title").textContent = booked ? t.bookedTitle : t.choose;
  $("plans-lead").textContent = booked ? t.bookedLead : t.chooseLead;
  $("cards").className = plans.length === 1 ? "one" : "";
  $("cards").replaceChildren(...plans.map(planCard));
  $("answer").hidden = trip?.status !== "question" || busy;
  $("question").textContent = trip?.question || "";
  $("delete").hidden = !trip || busy;
}

function setLanguage(next) {
  const box = $("request");
  const untouched = !box.value || box.value === TEXT[lang].sample;
  lang = next;
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-t]").forEach((n) => { n.textContent = TEXT[lang][n.dataset.t]; });
  $("lang").textContent = lang === "en" ? "Français" : "English";
  if (untouched) box.value = TEXT[lang].sample;
  if (status) setStatus(status.key, status.isError);
  renderBoard();
  renderSteps();
  renderTrip();
}

// The access code can come in the link, after #code=, so it is never sent in a web address.
let accessCode = new URLSearchParams(location.hash.slice(1)).get("code") || sessionStorage.getItem("code") || "";

async function request(path, method = "GET", body) {
  const response = await fetch(`/api${path}`, {
    method, headers: { "Content-Type": "application/json", "X-Access-Code": encodeURIComponent(accessCode) },
    body: body && JSON.stringify(body),
  });
  if (response.ok) return response;
  const detail = (await response.json().catch(() => ({}))).detail;
  throw Object.assign(new Error("Request failed"), { status: response.status, detail });
}

function showError(error) {
  if (error.status === 401) return askCode(true);
  const known = { 422: "invalid", 429: "daily_limit", 409: "conflict" };
  setStatus(known[error.status] || "offline", true);
}

function askCode(wrong) {
  document.querySelector("main").classList.add("locked");
  $("access").hidden = false;
  setStatus(wrong && accessCode ? "wrongCode" : "needCode", Boolean(wrong && accessCode));
}

function setBusy(value) {
  busy = value;
  document.querySelectorAll("#form button, #answer button").forEach((b) => { b.disabled = value; });
  renderTrip();
}

async function runAgent(reply) {
  steps = [];
  renderSteps();
  setStatus("working");
  const response = await request(`/trips/${trip.id}/plan`, "POST", { lang, reply });
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "", outcome = null;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const event of lines.map((line) => JSON.parse(line))) {
      if (event.type === "step") { steps.push(event); renderSteps(); } else outcome = event;
    }
  }
  trip = await (await request(`/trips/${trip.id}`)).json();
  if (outcome?.type === "plans") setStatus("ready");
  else if (outcome?.type === "question") setStatus(null);
  else setStatus(outcome?.code || "interrupted", true);
}

async function work(action) {
  setBusy(true);
  try { await action(); } catch (error) { showError(error); } finally { setBusy(false); }
  if (trip?.status === "plans_ready") $("plans").scrollIntoView({ behavior: "smooth" });
  if (trip?.status === "question") $("reply").focus();
}

$("lang").addEventListener("click", () => setLanguage(lang === "en" ? "fr" : "en"));

$("form").addEventListener("submit", (event) => {
  event.preventDefault();
  work(async () => {
    const text = $("request").value.trim();
    // Same request that failed before: try it again instead of saving a copy.
    if (trip?.status !== "received" || trip.request !== text) {
      trip = await (await request("/trips", "POST", { traveller_id: "amina", request: text })).json();
    }
    renderTrip();
    await runAgent();
  });
});

$("answer").addEventListener("submit", (event) => {
  event.preventDefault();
  const reply = $("reply").value.trim();
  if (!reply) return;
  work(async () => { await runAgent(reply); $("reply").value = ""; });
});

async function approve(planId, button) {
  button.textContent = TEXT[lang].approving;
  await work(async () => {
    trip = await (await request(`/trips/${trip.id}/approve`, "POST", { plan_id: planId })).json();
    setStatus("booked");
  });
  if (trip.status === "booked") $("plans").scrollIntoView({ behavior: "smooth" });
}

$("delete").addEventListener("click", () => work(async () => {
  await request(`/trips/${trip.id}`, "DELETE");
  trip = null;
  steps = [];
  renderSteps();
  setStatus("deleted");
}));

async function start() {
  try {
    demo = await (await request("/demo")).json();
    if (accessCode) sessionStorage.setItem("code", accessCode);
    document.querySelector("main").classList.remove("locked");
    $("access").hidden = true;
    setStatus(null);
    renderBoard();
  } catch (error) { showError(error); }
}

$("access").addEventListener("submit", (event) => {
  event.preventDefault();
  accessCode = $("code").value.trim();
  start();
});

setLanguage("en");
start();
