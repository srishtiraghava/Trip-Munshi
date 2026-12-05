"use client";

import { useCallback, useEffect, useState } from "react";
import { get, post } from "@/lib/api";
import type {
  Action,
  DecisionKind,
  Health,
  Party,
  PipelineResult,
  Trip,
} from "@/lib/types";

const CONFIDENCE_THRESHOLD = 0.75;

function confPill(confidence: number, reasons: string[]) {
  const cls = reasons.length
    ? confidence < 0.5
      ? "bad"
      : "warn"
    : confidence >= CONFIDENCE_THRESHOLD
      ? "ok"
      : "warn";
  return <span className={`pill ${cls}`}>{Math.round(confidence * 100)}%</span>;
}

function fmt(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? iso
    : date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      });
}

function money(amount: number): string {
  return `₹${amount.toLocaleString("en-IN")}`;
}

/** The backend stores "data/media/..."; it serves those files under /media. */
function mediaUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  const clean = path.replace(/^\/+/, "");
  const relative = clean.startsWith("data/media/")
    ? clean.slice("data/media/".length)
    : clean.replace(/^media\//, "");
  return `/media/${relative}`;
}

function TripColumn({ trips, parties }: { trips: Trip[]; parties: Record<string, Party> }) {
  return (
    <section id="col-trips">
      <h2>Trips</h2>
      {trips.length === 0 && <div className="mute">No trips seeded yet.</div>}
      {trips.map((trip) => (
        <div className="card trip" key={trip.id}>
          <div className="row">
            <b>
              {trip.id} · {trip.truck_no}
            </b>
            <span className="pill">{trip.status}</span>
          </div>
          <div>
            {parties[trip.driver_id]?.name ?? trip.driver_id} · {trip.cargo}
          </div>
          <div className="route">{trip.route.join(" → ")}</div>
          <div className="mute">
            → {parties[trip.consignee_id]?.name ?? trip.consignee_id} · ETA {fmt(trip.eta)}
          </div>
          {trip.events
            .slice(-3)
            .reverse()
            .map((event, index) => (
              <div className="ev" key={`${event.at}-${index}`}>
                {fmt(event.at)} · {event.kind} {event.detail}
              </div>
            ))}
        </div>
      ))}
    </section>
  );
}

function FeedColumn({
  feed,
  parties,
  seen,
}: {
  feed: PipelineResult[];
  parties: Record<string, Party>;
  seen: ReadonlySet<string>;
}) {
  if (feed.length === 0) return <section id="col-feed"><h2>WhatsApp feed</h2><div className="mute">No messages yet — hit “Next message”.</div></section>;

  return (
    <section id="col-feed">
      <h2>WhatsApp feed</h2>
      {feed.slice().reverse().map((result) => {
        const message = result.message;
        const who =
          Object.values(parties).find((party) => party.phone === message.sender_phone)?.name ??
          message.sender_phone;
        const text = result.transcript?.text ?? result.ocr?.text ?? message.text ?? "";
        const src = mediaUrl(message.media_path);

        return (
          <div className={`card msg ${seen.has(message.id) ? "" : "flash"}`} key={message.id}>
            <div className="row">
              <b>{who}</b>
              <span className="mute">
                {message.id} · {fmt(message.received_at)}
              </span>
            </div>
            {message.kind === "image" && src ? (
              // Slips are served by the backend, not by next/image.
              // eslint-disable-next-line @next/next/no-img-element
              <img src={src} alt="message attachment" onError={(event) => event.currentTarget.remove()} />
            ) : message.kind === "audio" ? (
              <span className="pill">🎤 voice note</span>
            ) : null}
            <div className="body">{text}</div>
            {result.transcript?.text_en && <div className="en">{result.transcript.text_en}</div>}
            <div className="row">
              <span>
                <span className="pill">{result.classification?.msg_type ?? "—"}</span>{" "}
                <span className="pill">{result.classification?.language ?? "—"}</span>
              </span>
              <span>
                trip <b>{result.match?.trip_id ?? "?"}</b>{" "}
                {confPill(result.match?.confidence ?? 0, [])}
              </span>
            </div>
            <div className="cands">
              {(result.match?.candidates ?? []).slice(0, 3).map((candidate) => (
                <div key={candidate.trip_id}>
                  {candidate.trip_id}{" "}
                  <span className="mute">{candidate.reasons.slice(0, 2).join("; ")}</span>
                  <div className="bar">
                    <i style={{ width: `${Math.round(candidate.score * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </section>
  );
}

function ActionCard({
  action,
  editable,
  party,
  draft,
  busy,
  onEdit,
  onDecide,
}: {
  action: Action;
  editable: boolean;
  party?: Party;
  draft: string;
  busy: boolean;
  onEdit: (id: string, text: string) => void;
  onDecide: (action: Action, decision: DecisionKind) => void;
}) {
  return (
    <div className="card action">
      <div className="row">
        <b>{action.type.replace(/_/g, " ")}</b>
        {confPill(action.confidence, action.gate_reasons)}
      </div>
      <div className="mute">
        {action.trip_id ?? "no trip"} · to {party?.name ?? "—"} · {action.language}
        {action.amount_inr != null ? ` · ${money(action.amount_inr)}` : ""}
      </div>
      {action.gate_reasons.length > 0 && (
        <div className="reasons">⚠ {action.gate_reasons.join(" · ")}</div>
      )}
      <div className="evidence">
        {action.evidence.map((evidence, index) => {
          const src = mediaUrl(evidence.media_path);
          return (
            <div key={`${evidence.message_id}-${index}`}>
              📎 {evidence.kind}: {evidence.summary}{" "}
              {src && (
                <a href={src} target="_blank" rel="noreferrer">
                  open
                </a>
              )}
            </div>
          );
        })}
      </div>
      {editable ? (
        <>
          <textarea
            aria-label={`Draft for action ${action.id}`}
            value={draft}
            onChange={(event) => onEdit(action.id, event.target.value)}
          />
          <div className="btns">
            <button disabled={busy} onClick={() => onDecide(action, "approve")}>
              Approve &amp; send
            </button>
            <button className="ghost" disabled={busy} onClick={() => onDecide(action, "edit")}>
              Save edit &amp; send
            </button>
            <button className="reject" disabled={busy} onClick={() => onDecide(action, "reject")}>
              Reject
            </button>
          </div>
        </>
      ) : (
        <div className="mute">
          {action.status} — {action.draft_text.slice(0, 120)}
        </div>
      )}
    </div>
  );
}

export default function Dashboard() {
  const [health, setHealth] = useState<Health | null>(null);
  const [parties, setParties] = useState<Record<string, Party>>({});
  const [trips, setTrips] = useState<Trip[]>([]);
  const [feed, setFeed] = useState<PipelineResult[]>([]);
  const [actions, setActions] = useState<Action[]>([]);
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [seen, setSeen] = useState<ReadonlySet<string>>(() => new Set<string>());

  const refresh = useCallback(async () => {
    try {
      const [status, tripList, results, actionList] = await Promise.all([
        get<Health>("/api/health"),
        get<Trip[]>("/api/trips"),
        get<PipelineResult[]>("/api/feed"),
        get<Action[]>("/api/actions"),
      ]);
      setHealth(status);
      setTrips(tripList);
      setFeed(results);
      setActions(actionList);
      setError(null);
      setSeen((previous) => {
        const next = new Set(previous);
        results.forEach((result) => next.add(result.message.id));
        return next.size === previous.size ? previous : next;
      });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
    }
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const list = await get<Party[]>("/api/parties");
        setParties(Object.fromEntries(list.map((party) => [party.id, party])));
      } catch {
        // refresh() below reports the backend error.
      }
      await refresh();
    })();

    const timer = setInterval(() => void refresh(), 4000); // picks up live Twilio messages
    return () => clearInterval(timer);
  }, [refresh]);

  const run = useCallback(
    async (key: string, path: string, body: object = {}) => {
      setBusy(key);
      try {
        await post(path, body);
        await refresh();
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : String(cause));
      } finally {
        setBusy(null);
      }
    },
    [refresh],
  );

  const handleEdit = useCallback((id: string, text: string) => {
    setEdits((current) => ({ ...current, [id]: text }));
  }, []);

  const handleDecide = useCallback(
    (action: Action, decision: DecisionKind) => {
      void run(
        `action:${action.id}`,
        `/api/actions/${encodeURIComponent(action.id)}/decision`,
        {
          decision,
          edited_text: decision === "edit" ? (edits[action.id] ?? action.draft_text) : null,
        },
      );
    },
    [edits, run],
  );

  const pending = actions
    .filter((action) => action.status === "pending_approval")
    .sort(
      (a, b) =>
        Number(b.gate_reasons.length > 0) - Number(a.gate_reasons.length > 0) ||
        a.confidence - b.confidence,
    );
  const done = actions
    .filter((action) =>
      ["sent", "edited", "rejected", "recorded", "failed"].includes(action.status),
    )
    .reverse();

  return (
    <>
      <header>
        <h1>
          Trip Munshi <small>digital clerk</small>
        </h1>
        <div className="controls">
          <span className="pill">
            {health ? `${health.mode} · send:${health.send_mode}` : "connecting…"}
          </span>
          <button disabled={busy !== null} onClick={() => void run("next", "/api/simulate/next")}>
            ▶ Next message
          </button>
          <button disabled={busy !== null} onClick={() => void run("all", "/api/simulate/replay")}>
            ⏩ Replay day
          </button>
          <button
            className="ghost"
            disabled={busy !== null}
            onClick={() => {
              setSeen(new Set<string>());
              setEdits({});
              void run("reset", "/api/reset");
            }}
          >
            Reset
          </button>
        </div>
      </header>
      {error && (
        <div className="error">
          Backend unreachable: {error}. Start it from <code>backend/</code> with <code>make run</code>.
        </div>
      )}
      <main>
        <TripColumn trips={trips} parties={parties} />
        <FeedColumn feed={feed} parties={parties} seen={seen} />
        <section id="col-queue">
          <h2>
            Approval queue <span className="pill">{pending.length}</span>
          </h2>
          {pending.length === 0 && <div className="mute">Nothing waiting.</div>}
          {pending.map((action) => (
            <ActionCard
              key={action.id}
              action={action}
              editable
              party={parties[action.to_party_id ?? ""]}
              draft={edits[action.id] ?? action.draft_text}
              busy={busy === `action:${action.id}`}
              onEdit={handleEdit}
              onDecide={handleDecide}
            />
          ))}
          <h3>Done</h3>
          {done.map((action) => (
            <ActionCard
              key={action.id}
              action={action}
              editable={false}
              party={parties[action.to_party_id ?? ""]}
              draft={action.draft_text}
              busy={false}
              onEdit={handleEdit}
              onDecide={handleDecide}
            />
          ))}
        </section>
      </main>
    </>
  );
}
