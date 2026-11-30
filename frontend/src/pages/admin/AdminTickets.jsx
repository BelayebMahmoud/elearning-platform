import { useState } from "react";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { Badge, Empty, Field, Modal, PageHead, Spinner, fmtDateTime, pretty } from "../../components/ui";

function Resolve({ ticket, onClose }) {
  const [form, setForm] = useState({ status: "RESOLVED", resolution: ticket.resolution || "", priority: ticket.priority });
  const save = useAction(() => api.post(`/tickets/${ticket.id}/resolve/`, form), {
    invalidate: ["tickets", "dashboard-admin"], success: (t) => `Issue #${t.id} marked ${pretty(t.status).toLowerCase()}.`, onSuccess: onClose,
  });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  return (
    <Modal title={`#${ticket.id} ${ticket.subject}`} onClose={onClose}>
      <div className="stack">
        <p className="faint">
          {pretty(ticket.category)} from {ticket.created_by_username} ({pretty(ticket.created_by_role)}) · {fmtDateTime(ticket.created_at)}
          {ticket.course_title && ` · ${ticket.course_title}`}{ticket.assignment_title && ` · ${ticket.assignment_title}`}
        </p>
        <p style={{ whiteSpace: "pre-line" }}>{ticket.description}</p>
        <form className="form-grid" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
          <Field label="Outcome">{(id) => (
            <select id={id} className="input" value={form.status} onChange={set("status")}>
              <option value="IN_PROGRESS">In progress</option>
              <option value="RESOLVED">Resolved</option>
              <option value="REJECTED">Rejected</option>
            </select>
          )}</Field>
          <Field label="Priority">{(id) => (
            <select id={id} className="input" value={form.priority} onChange={set("priority")}>
              <option value="LOW">Low</option><option value="NORMAL">Normal</option><option value="HIGH">High</option>
            </select>
          )}</Field>
          <div className="full">
            <Field label="Reply to the user" hint="Shown to the person who opened the issue.">
              {(id) => <textarea id={id} className="input" value={form.resolution} onChange={set("resolution")} />}
            </Field>
          </div>
          <div className="full row">
            <button className="btn" disabled={save.isPending}>Save decision</button>
            <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
          </div>
        </form>
      </div>
    </Modal>
  );
}

export default function AdminTickets() {
  const [status, setStatus] = useState("OPEN");
  const [open, setOpen] = useState(null);
  const { data, isLoading } = useGet(["tickets", status], "/tickets/", { status: status || undefined, page_size: 200 });
  const items = rows(data);

  return (
    <>
      <PageHead title="Issues & disputes" intro="Grade disputes, attendance disagreements and technical problems reported by users." />
      <div className="row" style={{ marginBottom: 20 }}>
        <select className="input" style={{ width: "auto" }} aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="OPEN">Open</option><option value="IN_PROGRESS">In progress</option>
          <option value="RESOLVED">Resolved</option><option value="REJECTED">Rejected</option><option value="">All</option>
        </select>
      </div>
      {isLoading ? <Spinner /> : items.length ? (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Issue</th><th>Type</th><th>From</th><th>Opened</th><th>Priority</th><th>Status</th><th /></tr></thead>
            <tbody>
              {items.map((t) => (
                <tr key={t.id}>
                  <td><strong>#{t.id} {t.subject}</strong>{t.course_title && <div className="faint">{t.course_title}</div>}</td>
                  <td>{pretty(t.category)}</td>
                  <td>{t.created_by_username}</td>
                  <td className="faint">{fmtDateTime(t.created_at)}</td>
                  <td><Badge>{t.priority}</Badge></td>
                  <td><Badge>{t.status}</Badge></td>
                  <td><button className="btn secondary small" onClick={() => setOpen(t)}>Review</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <Empty>No issues with this status.</Empty>}
      {open && <Resolve ticket={open} onClose={() => setOpen(null)} />}
    </>
  );
}
