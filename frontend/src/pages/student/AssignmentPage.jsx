import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, useAction, useGet } from "../../api/hooks";
import { toFormData } from "../../api/client";
import { Badge, Field, PageHead, Spinner, fmtDateTime, fromNow, score } from "../../components/ui";

export default function AssignmentPage() {
  const { assignmentId } = useParams();
  const { data: a, isLoading } = useGet(["assignment", assignmentId], `/assignments/${assignmentId}/`);
  const [content, setContent] = useState(null);
  const [file, setFile] = useState(null);
  const submit = useAction(
    () => api.post(`/assignments/${assignmentId}/submit/`, toFormData({ content: content ?? "", file })),
    { invalidate: ["assignment", "dashboard-student"], success: "Submitted. You can change your answer until the due date." },
  );
  if (isLoading || !a) return <Spinner />;

  const sub = a.my_submission;
  const text = content ?? sub?.content ?? "";
  const canSubmit = a.is_open && !a.my_grade;

  return (
    <>
      <PageHead
        crumbs={[["My courses", "/student"], [a.course_title, `/courses/${a.course}`], [a.title]]}
        title={a.title}
        intro={`Due ${fmtDateTime(a.due_date)} (${fromNow(a.due_date)}) · marked out of ${Number(a.max_score)}`}
      />
      <div className="grid-2">
        <div className="stack">
          <div className="panel stack">
            <h3>Instructions</h3>
            <p style={{ whiteSpace: "pre-line" }}>{a.description}</p>
            {a.attachment && <a href={a.attachment} className="btn secondary small" style={{ width: "fit-content" }} download>Download statement</a>}
          </div>
          {canSubmit ? (
            <form className="panel stack" onSubmit={(e) => { e.preventDefault(); submit.mutate(); }}>
              <h3>{sub ? "Update your submission" : "Your answer"}</h3>
              <Field label="Answer" hint="Paste a link to your repository, a report, or your answer.">
                {(id) => <textarea id={id} className="input" value={text} onChange={(e) => setContent(e.target.value)} />}
              </Field>
              <Field label="Attach a file (optional)">
                {(id) => <input id={id} type="file" onChange={(e) => setFile(e.target.files[0] || null)} />}
              </Field>
              <button className="btn" disabled={submit.isPending || (!text && !file)} style={{ width: "fit-content" }}>
                {sub ? "Resubmit" : "Submit"}
              </button>
            </form>
          ) : (
            !sub && <div className="notice error">The due date has passed and nothing was submitted.</div>
          )}
        </div>
        <aside className="stack">
          <div className="panel stack">
            <h3>Status</h3>
            {sub ? (
              <>
                <p>Submitted {fmtDateTime(sub.submitted_at)} {sub.is_late && <Badge kind="bad">Late</Badge>}</p>
                {!canSubmit && sub.content && <p className="faint" style={{ whiteSpace: "pre-line" }}>{sub.content}</p>}
                {sub.file && <a href={sub.file}>Your attached file</a>}
              </>
            ) : (
              <p className="muted">Not submitted yet.</p>
            )}
          </div>
          <div className="panel stack">
            <h3>Grade</h3>
            {a.my_grade ? (
              <>
                <p className="stat-value">{score(a.my_grade.grade, a.max_score)}</p>
                {a.my_grade.feedback && <p>“{a.my_grade.feedback}”</p>}
                <Link to="/support" state={{ assignment: a.id, course: a.course, category: "GRADE_DISPUTE",
                  subject: `Grade review: ${a.title}` }} className="faint">Disagree with this grade?</Link>
              </>
            ) : (
              <p className="muted">{sub ? "Waiting for your tutor to mark it." : "—"}</p>
            )}
          </div>
        </aside>
      </div>
    </>
  );
}
