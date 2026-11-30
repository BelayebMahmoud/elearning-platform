import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { Badge, Empty, Field, PageHead, Spinner, fmtDateTime, score } from "../../components/ui";

function GradeForm({ submission, maxScore }) {
  const [grade, setGrade] = useState(submission.grade?.grade ?? "");
  const [feedback, setFeedback] = useState(submission.grade?.feedback ?? "");
  useEffect(() => {
    setGrade(submission.grade?.grade ?? "");
    setFeedback(submission.grade?.feedback ?? "");
  }, [submission.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const save = useAction(() => api.post(`/submissions/${submission.id}/grade/`, { grade, feedback }), {
    invalidate: ["submissions", "dashboard-tutor", "course-analytics"],
    success: `Grade saved for ${submission.student.full_name}.`,
  });

  return (
    <form className="stack" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
      <Field label={`Grade (out of ${maxScore ?? "max"})`}>
        {(id) => <input id={id} className="input" type="number" step="0.25" min={0} max={maxScore} required
          value={grade} onChange={(e) => setGrade(e.target.value)} style={{ maxWidth: 160 }} />}
      </Field>
      <Field label="Feedback for the student">
        {(id) => <textarea id={id} className="input" value={feedback} onChange={(e) => setFeedback(e.target.value)} />}
      </Field>
      <button className="btn" disabled={save.isPending} style={{ width: "fit-content" }}>
        {submission.grade ? "Update grade" : "Save grade"}
      </button>
    </form>
  );
}

export default function Grading() {
  const [params, setParams] = useSearchParams();
  const assignment = params.get("assignment") || "";
  const graded = params.get("graded") ?? "false";
  const [selected, setSelected] = useState(null);

  const assignments = useGet("assignments-all", "/assignments/", { page_size: 200, ordering: "-due_date" });
  const subs = useGet(["submissions", assignment, graded], "/submissions/", {
    assignment: assignment || undefined, graded: graded === "all" ? undefined : graded, page_size: 200,
  });
  const list = rows(subs.data);
  const current = list.find((s) => s.id === selected) || list[0];
  const maxById = Object.fromEntries(rows(assignments.data).map((a) => [a.id, Number(a.max_score)]));
  const update = (k, v) => { const p = new URLSearchParams(params); v ? p.set(k, v) : p.delete(k); setParams(p); setSelected(null); };

  return (
    <>
      <PageHead title="Grading" intro="Review submitted work, give a grade and leave feedback." />
      <div className="row" style={{ marginBottom: 20 }}>
        <select className="input" style={{ maxWidth: 380 }} aria-label="Assignment" value={assignment} onChange={(e) => update("assignment", e.target.value)}>
          <option value="">All assignments</option>
          {rows(assignments.data).map((a) => <option key={a.id} value={a.id}>{a.course_title} — {a.title}</option>)}
        </select>
        <select className="input" style={{ width: "auto" }} aria-label="Status" value={graded} onChange={(e) => update("graded", e.target.value)}>
          <option value="false">Not graded yet</option>
          <option value="true">Already graded</option>
          <option value="all">All submissions</option>
        </select>
      </div>

      {subs.isLoading ? <Spinner /> : list.length ? (
        <div className="grid-2" style={{ gridTemplateColumns: "minmax(0,2fr) minmax(0,3fr)" }}>
          <ul className="list panel flush" style={{ padding: "0 16px" }}>
            {list.map((s) => (
              <li key={s.id}>
                <button className="link-button" style={{ textDecoration: "none", width: "100%" }} onClick={() => setSelected(s.id)}
                  aria-current={current?.id === s.id}>
                  <div className="spread">
                    <strong style={{ color: current?.id === s.id ? "var(--pen)" : undefined }}>{s.student.full_name}</strong>
                    {s.grade ? <Badge kind="ok">{score(s.grade.grade, maxById[s.assignment] ?? 20)}</Badge> : s.is_late ? <Badge kind="bad">Late</Badge> : <Badge kind="warn">To grade</Badge>}
                  </div>
                  <div className="faint">{s.assignment_title}</div>
                </button>
              </li>
            ))}
          </ul>
          {current && (
            <div className="panel stack">
              <div>
                <h3>{current.student.full_name}</h3>
                <p className="faint">{current.assignment_title} · {current.course_title} · submitted {fmtDateTime(current.submitted_at)} {current.is_late && <Badge kind="bad">Late</Badge>}</p>
              </div>
              <div style={{ whiteSpace: "pre-line", background: "var(--paper)", padding: 16, borderRadius: 6 }}>
                {current.content || <span className="faint">No text answer.</span>}
              </div>
              {current.file && <a href={current.file} target="_blank" rel="noreferrer">Open attached file</a>}
              <GradeForm submission={current} maxScore={maxById[current.assignment]} />
            </div>
          )}
        </div>
      ) : <Empty>{graded === "false" ? "Everything here is graded." : "No submissions match these filters."}</Empty>}
    </>
  );
}
