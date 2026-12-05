// Trip Munshi dashboard - plain JS, polls the API. Owner: Member C.
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const api = (p, opts) => fetch(p, opts).then((r) => r.json());
const post = (p, body) => api(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const TH = 0.75;
let parties = {}, lastSeen = new Set();

function confPill(c, reasons) {
  const cls = reasons && reasons.length ? (c < 0.5 ? "bad" : "warn") : c >= TH ? "ok" : "warn";
  return `<span class="pill ${cls}">${Math.round(c * 100)}%</span>`;
}
const fmt = (iso) => new Date(iso).toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });

function renderTrips(trips) {
  $("#trips").innerHTML = trips.map((t) => {
    const ev = t.events.slice(-3).reverse().map((e) => `<div class="ev">${fmt(e.at)} · ${esc(e.kind)} ${esc(e.detail)}</div>`).join("");
    return `<div class="card trip" id="trip-${t.id}">
      <div class="row"><b>${t.id} · ${esc(t.truck_no)}</b><span class="pill">${t.status}</span></div>
      <div>${esc(parties[t.driver_id]?.name)} · ${esc(t.cargo)}</div>
      <div class="route">${t.route.map(esc).join(" → ")}</div>
      <div class="mute">→ ${esc(parties[t.consignee_id]?.name)} · ETA ${fmt(t.eta)}</div>${ev}</div>`;
  }).join("");
}

function renderFeed(results) {
  $("#feed").innerHTML = results.slice().reverse().map((r) => {
    const m = r.message, who = Object.values(parties).find((p) => p.phone === m.sender_phone);
    const text = r.transcript?.text || r.ocr?.text || m.text || "";
    const en = r.transcript?.text_en;
    const media = m.kind === "image" && m.media_path ? `<img src="/${esc(m.media_path)}" onerror="this.remove()">` :
      m.kind === "audio" ? `<span class="pill">🎤 voice note</span>` : "";
    const c = r.match?.candidates || [];
    const cands = c.slice(0, 3).map((x) => `<div>${x.trip_id} <span class="mute">${esc(x.reasons.slice(0, 2).join("; "))}</span>
      <div class="bar"><i style="width:${Math.round(x.score * 100)}%"></i></div></div>`).join("");
    const isNew = !lastSeen.has(m.id);
    return `<div class="card msg ${isNew ? "flash" : ""}">
      <div class="row"><b>${esc(who?.name || m.sender_phone)}</b><span class="mute">${m.id} · ${fmt(m.received_at)}</span></div>
      ${media}<div class="body">${esc(text)}</div>${en ? `<div class="en">${esc(en)}</div>` : ""}
      <div class="row"><span><span class="pill">${esc(r.classification?.msg_type)}</span> <span class="pill">${esc(r.classification?.language)}</span></span>
      <span>trip <b>${r.match?.trip_id || "?"}</b> ${confPill(r.match?.confidence || 0)}</span></div>
      <div class="cands">${cands}</div></div>`;
  }).join("");
  results.forEach((r) => lastSeen.add(r.message.id));
}

function actionCard(a, editable) {
  const to = parties[a.to_party_id];
  const ev = a.evidence.map((e) => `<div>📎 ${esc(e.kind)}: ${esc(e.summary)} ${e.media_path ? `<a href="/${esc(e.media_path)}" target="_blank">open</a>` : ""}</div>`).join("");
  return `<div class="card action" data-id="${a.id}">
    <div class="row"><b>${esc(a.type.replace(/_/g, " "))}</b>${confPill(a.confidence, a.gate_reasons)}</div>
    <div class="mute">${a.trip_id || "no trip"} · to ${esc(to?.name || "—")} · ${a.language}${a.amount_inr ? ` · ₹${a.amount_inr.toLocaleString("en-IN")}` : ""}</div>
    ${a.gate_reasons.length ? `<div class="reasons">⚠ ${a.gate_reasons.map(esc).join(" · ")}</div>` : ""}
    <div class="evidence">${ev}</div>
    ${editable ? `<textarea>${esc(a.draft_text)}</textarea>
      <div class="btns"><button data-d="approve">Approve & send</button><button class="ghost" data-d="edit">Save edit & send</button><button class="reject" data-d="reject">Reject</button></div>`
      : `<div class="mute">${esc(a.status)} — ${esc(a.draft_text.slice(0, 120))}</div>`}
  </div>`;
}

function renderQueue(actions) {
  const pending = actions.filter((a) => a.status === "pending_approval")
    .sort((x, y) => (y.gate_reasons.length > 0) - (x.gate_reasons.length > 0) || x.confidence - y.confidence);
  const done = actions.filter((a) => ["sent", "rejected", "edited", "failed"].includes(a.status)).reverse();
  $("#qcount").textContent = pending.length;
  $("#queue").innerHTML = pending.map((a) => actionCard(a, true)).join("") || `<div class="mute">Nothing waiting.</div>`;
  $("#done").innerHTML = done.map((a) => actionCard(a, false)).join("");
}

async function refresh() {
  const [h, trips, feed, actions] = await Promise.all([api("/api/health"), api("/api/trips"), api("/api/feed"), api("/api/actions")]);
  $("#mode").textContent = `${h.mode} · send:${h.send_mode}`;
  renderTrips(trips); renderFeed(feed); renderQueue(actions);
}

document.addEventListener("click", async (e) => {
  const d = e.target.dataset.d;
  if (!d) return;
  const card = e.target.closest(".action");
  await post(`/api/actions/${card.dataset.id}/decision`, { decision: d, edited_text: card.querySelector("textarea")?.value });
  refresh();
});
$("#btn-next").onclick = async () => { await post("/api/simulate/next"); refresh(); };
$("#btn-all").onclick = async () => { await post("/api/simulate/replay", {}); refresh(); };
$("#btn-reset").onclick = async () => { await post("/api/reset"); lastSeen = new Set(); refresh(); };

(async () => {
  (await api("/api/parties")).forEach((p) => (parties[p.id] = p));
  refresh();
  setInterval(refresh, 4000); // picks up live Twilio messages
})();
