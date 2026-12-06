"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { get } from "@/lib/api";
import type { EvidencePack } from "@/lib/types";

const TITLES: Record<string, string> = {
  detention_invoice: "Detention Invoice",
  shortage_dispute: "Shortage Dispute Reply",
  payment_followup: "Payment Reminder",
  consignee_warning: "Delay Notice",
};

function when(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

function mediaUrl(path: string): string {
  return `/media/${path.replace(/^\/+/, "").replace(/^data\/media\//, "")}`;
}

export default function PackView({ actionId }: { actionId: string }) {
  const [pack, setPack] = useState<EvidencePack | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<EvidencePack>(`/api/actions/${encodeURIComponent(actionId)}/pack`)
      .then(setPack)
      .catch((cause: unknown) => setError(cause instanceof Error ? cause.message : String(cause)));
  }, [actionId]);

  if (error) return <div className="error">Could not load the evidence pack: {error}</div>;
  if (!pack) return <div className="mute" style={{ padding: 24 }}>Loading…</div>;

  const { action, trip } = pack;
  return (
    <div className="pack-wrap">
      <div className="pack-toolbar no-print">
        <Link href="/">← Back to dashboard</Link>
        <button onClick={() => window.print()}>Print / Save as PDF</button>
      </div>
      <article className="pack">
        <header className="pack-head">
          <div>
            <h1>{TITLES[action.type] ?? action.type.replace(/_/g, " ")}</h1>
            <div className="mute">Shree Sai Roadlines, Nashik · Evidence pack · {action.id}</div>
          </div>
          {action.value_inr != null && <div className="pack-amount">₹{action.value_inr.toLocaleString("en-IN")}</div>}
        </header>

        <section className="pack-grid">
          <div>
            <h2>To</h2>
            <p>{pack.to?.name ?? "—"}<br /><span className="mute">{pack.to?.phone}</span></p>
          </div>
          <div>
            <h2>Trip</h2>
            <p>{trip ? `${trip.id} · ${trip.truck_no}` : "—"}<br /><span className="mute">{trip ? `${trip.origin} → ${trip.destination} · ${trip.cargo}` : ""}</span></p>
          </div>
        </section>

        {pack.calculation.length > 0 && (
          <section>
            <h2>Calculation</h2>
            <table className="pack-table">
              <tbody>
                {pack.calculation.map((row) => (
                  <tr key={row.label} className={row.total ? "total" : ""}>
                    <th>{row.label}</th>
                    <td>{row.value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {pack.clause && (
          <section>
            <h2>Contract clause · {pack.clause.title}</h2>
            <blockquote>{pack.clause.text}</blockquote>
          </section>
        )}

        {pack.slip_media && (
          <section>
            <h2>Weighbridge slip</h2>
            {/* Served by the backend, not next/image. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img className="pack-slip" src={mediaUrl(pack.slip_media)} alt="Weighbridge slip" />
          </section>
        )}

        {pack.timeline.length > 0 && (
          <section>
            <h2>Trip timeline</h2>
            <ul className="pack-timeline">
              {pack.timeline.map((e, i) => (
                <li key={`${e.at}-${i}`}><b>{when(e.at)}</b> · {e.kind} {e.detail}</li>
              ))}
            </ul>
          </section>
        )}

        <section>
          <h2>Message to {pack.to?.name ?? "party"} ({action.language})</h2>
          <div className="pack-draft" lang={action.language === "pa" ? "pa" : action.language === "hi" ? "hi" : "en"}>{pack.draft}</div>
        </section>

        <footer className="pack-foot mute">{pack.disclaimer}</footer>
      </article>
    </div>
  );
}
