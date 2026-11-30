import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { rows, toFormData } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import {
  Badge, Empty, Field, Highlight, Modal, PageHead, Spinner, Tabs, fmtDateTime, fromNow, pretty, score,
} from "../../components/ui";
import CourseForm from "../tutor/CourseForm";
import CourseAnalytics from "../tutor/CourseAnalytics";

const DOC_TYPES = [["PDF", "PDF document"], ["LAB", "Lab"], ["TEXT", "Text"], ["IMAGE", "Image"], ["VIDEO", "Video"]];

function MaterialForm({ courseId, onClose }) {
  const [form, setForm] = useState({ title: "", document_type: "PDF", content: "", external_url: "", order: 0 });
  const [file, setFile] = useState(null);
  const save = useAction((body) => api.post("/materials/", body), {
    invalidate: ["materials", "course-analytics"], success: "Material uploaded.", onSuccess: onClose,
  });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const isText = form.document_type === "TEXT";
  return (
    <Modal title="Add course material" onClose={onClose}>
      <form className="form-grid" onSubmit={(e) => { e.preventDefault(); save.mutate(toFormData({ ...form, course: courseId, file })); }}>
        <div className="full"><Field label="Title">{(id) => <input id={id} className="input" required value={form.title} onChange={set("title")} />}</Field></div>
        <Field label="Type">
          {(id) => (
            <select id={id} className="input" value={form.document_type} onChange={set("document_type")}>
              {DOC_TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          )}
        </Field>
        <Field label="Position in list">{(id) => <input id={id} className="input" type="number" min={0} value={form.order} onChange={set("order")} />}</Field>
        <div className="full">
          <Field label={isText ? "Text" : "Description (optional)"}>
            {(id) => <textarea id={id} className="input" required={isText && !file} value={form.content} onChange={set("content")} />}
          </Field>
        </div>
        {!isText && (
          <>
            <Field label="File" hint="PDF, labs (pdf/zip/ipynb), images or videos up to 50 MB.">
              {(id) => <input id={id} type="file" onChange={(e) => setFile(e.target.files[0] || null)} />}
            </Field>
            <Field label="…or a link" hint="For example a hosted video.">
              {(id) => <input id={id} className="input" type="url" value={form.external_url} onChange={set("external_url")} />}
            </Field>
          </>
        )}
        <div className="full row">
          <button className="btn" disabled={save.isPending}>{save.isPending ? "Uploading…" : "Upload material"}</button>
          <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
        </div>
      </form>
    </Modal>
  );
}

function AssignmentForm({ courseId, onClose }) {
  const [form, setForm] = useState({ title: "", description: "", due_date: "", max_score: 20 });
  const [file, setFile] = useState(null);
  const save = useAction((body) => api.post("/assignments/", body), {
    invalidate: ["assignments"], success: "Assignment published.", onSuccess: onClose,
  });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  return (
    <Modal title="New assignment" onClose={onClose}>
      <form className="form-grid" onSubmit={(e) => {
        e.preventDefault();
        save.mutate(toFormData({ ...form, due_date: new Date(form.due_date).toISOString(), course: courseId, attachment: file }));
      }}>
        <div className="full"><Field label="Title">{(id) => <input id={id} className="input" required value={form.title} onChange={set("title")} />}</Field></div>
        <div className="full"><Field label="Instructions">{(id) => <textarea id={id} className="input" required value={form.description} onChange={set("description")} />}</Field></div>
        <Field label="Due">{(id) => <input id={id} className="input" type="datetime-local" required value={form.due_date} onChange={set("due_date")} />}</Field>
        <Field label="Marked out of">{(id) => <input id={id} className="input" type="number" min={1} step="0.5" required value={form.max_score} onChange={set("max_score")} />}</Field>
        <div className="full"><Field label="Statement / lab file (optional)">{(id) => <input id={id} type="file" onChange={(e) => setFile(e.target.files[0] || null)} />}</Field></div>
        <div className="full row">
          <button className="btn" disabled={save.isPending}>Publish assignment</button>
          <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
        </div>
      </form>
    </Modal>
  );
}

function MaterialsTab({ course, manage }) {
  const [adding, setAdding] = useState(false);
  const { data, isLoading } = useGet(["materials", course.id], "/materials/", { course: course.id, page_size: 200 });
  const remove = useAction((id) => api.delete(`/materials/${id}/`), { invalidate: ["materials"], success: "Material removed." });
  const items = rows(data);
  return (
    <section>
      {manage && <div className="row" style={{ marginBottom: 16 }}><button className="btn" onClick={() => setAdding(true)}>Add material</button></div>}
      {isLoading ? <Spinner /> : items.length ? (
        <ul className="list">
          {items.map((m) => {
            const p = Number(m.reading_state?.progress || 0);
            return (
              <li key={m.id} className="spread">
                <div>
                  {manage ? (
                    <span className="list-title">{m.title}</span>
                  ) : (
                    <Link className="list-title" to={`/materials/${m.id}`}><Highlight progress={p}>{m.title}</Highlight></Link>
                  )}
                  <div className="row faint" style={{ gap: 8 }}>
                    <span className="type-chip">{pretty(m.document_type)}</span>
                    {!manage && (m.reading_state ? (m.reading_state.completed ? "Finished" : `${Math.round(p)}% read`) : "Not opened")}
                    {manage && `Added ${fmtDateTime(m.uploaded_at)}`}
                  </div>
                </div>
                {manage ? (
                  <div className="row">
                    {m.file && <a className="btn ghost small" href={m.file} target="_blank" rel="noreferrer">View file</a>}
                    <button className="btn danger small" onClick={() => window.confirm(`Delete “${m.title}”? Students lose their progress on it.`) && remove.mutate(m.id)}>Delete</button>
                  </div>
                ) : (
                  <Link className="btn secondary small" to={`/materials/${m.id}`}>{p > 0 && p < 100 ? "Resume" : "Open"}</Link>
                )}
              </li>
            );
          })}
        </ul>
      ) : <Empty>{manage ? "Upload lecture slides, labs, readings or videos for your students." : "Your tutor hasn't added materials yet."}</Empty>}
      {adding && <MaterialForm courseId={course.id} onClose={() => setAdding(false)} />}
    </section>
  );
}

function AssignmentsTab({ course, manage }) {
  const [adding, setAdding] = useState(false);
  const { data, isLoading } = useGet(["assignments", course.id], "/assignments/", { course: course.id, page_size: 200 });
  const remove = useAction((id) => api.delete(`/assignments/${id}/`), { invalidate: ["assignments"], success: "Assignment deleted." });
  const items = rows(data);
  return (
    <section>
      {manage && <div className="row" style={{ marginBottom: 16 }}><button className="btn" onClick={() => setAdding(true)}>New assignment</button></div>}
      {isLoading ? <Spinner /> : items.length ? (
        <ul className="list">
          {items.map((a) => (
            <li key={a.id} className="spread">
              <div>
                {manage ? <span className="list-title">{a.title}</span>
                  : <Link className="list-title" to={`/assignments/${a.id}`}>{a.title}</Link>}
                <div className="faint">Due {fmtDateTime(a.due_date)} ({fromNow(a.due_date)}) · out of {Number(a.max_score)}</div>
              </div>
              {manage ? (
                <div className="row">
                  <Link className="btn secondary small" to={`/tutor/grading?assignment=${a.id}`}>{a.submission_count} submission{a.submission_count === 1 ? "" : "s"}</Link>
                  <button className="btn danger small" onClick={() => window.confirm(`Delete “${a.title}” and its submissions?`) && remove.mutate(a.id)}>Delete</button>
                </div>
              ) : a.my_grade ? <Badge kind="ok">{score(a.my_grade.grade, a.max_score)}</Badge>
                : a.my_submission ? <Badge kind="pen">Submitted</Badge>
                : a.is_open ? <Badge kind="warn">To do</Badge> : <Badge kind="bad">Missed</Badge>}
            </li>
          ))}
        </ul>
      ) : <Empty>{manage ? "Create an assignment for students to submit work." : "No assignments yet."}</Empty>}
      {adding && <AssignmentForm courseId={course.id} onClose={() => setAdding(false)} />}
    </section>
  );
}

function CallsTab({ course }) {
  const navigate = useNavigate();
  const { data, isLoading } = useGet(["calls", course.id], "/calls/", { course: course.id });
  const start = useAction(() => api.post("/calls/", { course: course.id }), {
    invalidate: ["calls"], onSuccess: (call) => navigate(`/calls/${call.id}`),
  });
  const calls = rows(data);
  const active = calls.find((c) => c.status === "ACTIVE");
  return (
    <section className="stack">
      <p className="muted" style={{ maxWidth: "65ch" }}>
        Start a voice call to take attendance. Enrolled students get a banner inviting them to join; everyone who
        hasn't joined when you end the call is marked absent. You can correct any record afterwards.
      </p>
      <div className="row">
        {active ? <Link className="btn marker" to={`/calls/${active.id}`}>Return to the call in progress</Link>
          : <button className="btn" onClick={() => start.mutate()} disabled={start.isPending}>Start voice call</button>}
      </div>
      {isLoading ? <Spinner /> : calls.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Started</th><th>Status</th><th>Present</th><th>Absent</th><th /></tr></thead>
            <tbody>
              {calls.map((c) => (
                <tr key={c.id}>
                  <td>{fmtDateTime(c.started_at)}</td>
                  <td><Badge>{c.status}</Badge></td>
                  <td>{c.present_count} / {c.total_count}</td>
                  <td>{c.absent_count}</td>
                  <td><Link to={`/calls/${c.id}`}>Attendance</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export default function CourseDetail() {
  const { courseId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState("materials");
  const [editing, setEditing] = useState(false);
  const { data: course, isLoading, error } = useGet(["course", courseId], `/courses/${courseId}/`);
  const enroll = useAction(() => api.post(`/courses/${courseId}/enroll/`), { invalidate: ["course", "courses", "dashboard-student"], success: "Enrolled." });
  const leave = useAction(() => api.post(`/courses/${courseId}/unenroll/`), { invalidate: ["course", "courses", "dashboard-student"], success: "You left the course." });
  const remove = useAction(() => api.delete(`/courses/${courseId}/`), { invalidate: ["courses"], success: "Course deleted.", onSuccess: () => navigate("/courses") });

  if (isLoading) return <Spinner />;
  if (error) return <p className="notice error">This course doesn't exist or isn't published.</p>;

  const manage = user.role === "ADMIN" || course.tutor.id === user.id;
  const canSee = manage || course.is_enrolled;
  const tabs = manage
    ? [["materials", "Materials"], ["assignments", "Assignments"], ["calls", "Voice calls & attendance"], ["analytics", "Students & analytics"]]
    : [["materials", "Materials"], ["assignments", "Assignments"]];

  return (
    <>
      <PageHead
        crumbs={[[user.role === "STUDENT" ? "Catalogue" : "Courses", "/courses"], [course.title]]}
        title={course.title}
        intro={course.description}
        actions={manage ? (
          <>
            <button className="btn secondary" onClick={() => setEditing(true)}>Edit course</button>
            <button className="btn danger" onClick={() => window.confirm("Delete this course, its materials and all student work? This can't be undone.") && remove.mutate()}>Delete</button>
          </>
        ) : user.role === "STUDENT" && (course.is_enrolled
          ? <button className="btn ghost" onClick={() => window.confirm("Leave this course?") && leave.mutate()}>Leave course</button>
          : <button className="btn" onClick={() => enroll.mutate()} disabled={!course.seats_left || enroll.isPending}>{course.seats_left ? "Enroll" : "Course full"}</button>)}
      />
      <p className="faint" style={{ marginTop: -16, marginBottom: 24 }}>
        Taught by {course.tutor.full_name} · {course.enrolled_count} of {course.enrollment_capacity} seats taken
        {course.category && ` · ${course.category}`} {!course.is_published && <Badge kind="warn">Draft</Badge>}
      </p>

      {canSee ? (
        <>
          <Tabs tabs={tabs} value={tab} onChange={setTab} />
          {tab === "materials" && <MaterialsTab course={course} manage={manage} />}
          {tab === "assignments" && <AssignmentsTab course={course} manage={manage} />}
          {tab === "calls" && manage && <CallsTab course={course} />}
          {tab === "analytics" && manage && <CourseAnalytics courseId={course.id} />}
        </>
      ) : (
        <Empty>Enroll to open the materials and assignments for this course.</Empty>
      )}
      {editing && <CourseForm course={course} onClose={() => setEditing(false)} />}
    </>
  );
}
