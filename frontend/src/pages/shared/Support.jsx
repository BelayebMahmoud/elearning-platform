import { useState } from "react";
import { useLocation } from "react-router-dom";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { Badge, Empty, Field, PageHead, SectionHead, Spinner, fmtDateTime, pretty } from "../../components/ui";

const CATEGORIES = [
  ["GRADE_DISPUTE", "Grade dispute"], ["ATTENDANCE", "Attendance dispute"], ["ENROLLMENT", "Enrollment issue"],
  ["TECHNICAL", "Technical problem"], ["CONDUCT", "Report a user"], ["OTHER", "Something else"],
];

export default function Support() {
  const { state } = useLocation();
  const blank = { subject: state?.subject || "", description: "", category: state?.category || "TECHNICAL",
    course: state?.course || "", assignment: state?.assignment || "" };
  const [form, setForm] = useState(blank);
  const { data, isLoading } = useGet("tickets", "/tickets/", { page_size: 100 });
  const open = useAction(() => api.post("/tickets/", { ...form, course: form.course || null, assignment: form.assignment || null }), {
    invalidate: ["tickets"], success: "Sent. An administrator will review it.",
    onSuccess: () => setForm({ ...blank, subject: "", course: "", assignment: "" }),
  });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <>
      <PageHead title="Help & disputes" intro="Contest a grade or an absence, or report a problem. Administrators answer here." />
      <div className="grid-2">
        <section>
          <SectionHead title="Your requests" />
          {isLoading ? <Spinner /> : rows(data).length ? (
            <ul className="list">
              {rows(data).map((t) => (
                <li key={t.id}>
                  <div className="spread">
                    <strong>{t.subject}</strong>
                    <Badge>{t.status}</Badge>
                  </div>
                  <div className="faint">{pretty(t.category)} · {fmtDateTime(t.created_at)}</div>
                  {t.resolution && <div className="notice ok" style={{ marginTop: 8 }}><strong>Reply:</strong> {t.resolution}</div>}
                </li>
              ))}
            </ul>
          ) : <Empty>You haven't opened any request.</Empty>}
        </section>
        <form className="panel stack" onSubmit={(e) => { e.preventDefault(); open.mutate(); }}>
          <h3>New request</h3>
          <Field label="Type">{(id) => (
            <select id={id} className="input" value={form.category} onChange={set("category")}>
              {CATEGORIES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          )}</Field>
          <Field label="Subject">{(id) => <input id={id} className="input" required value={form.subject} onChange={set("subject")} />}</Field>
          <Field label="Details" hint="Include the course, assignment or date involved.">
            {(id) => <textarea id={id} className="input" required value={form.description} onChange={set("description")} />}
          </Field>
          <button className="btn" disabled={open.isPending} style={{ width: "fit-content" }}>Send request</button>
        </form>
      </div>
    </>
  );
}
