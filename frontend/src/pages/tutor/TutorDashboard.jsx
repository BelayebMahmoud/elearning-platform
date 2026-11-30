import { useState } from "react";
import { Link } from "react-router-dom";
import { useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Empty, Meter, PageHead, SectionHead, Spinner, Stats, fromNow } from "../../components/ui";
import CourseForm from "./CourseForm";

export default function TutorDashboard() {
  const { user } = useAuth();
  const [creating, setCreating] = useState(false);
  const { data, isLoading } = useGet("dashboard-tutor", "/dashboard/tutor/");
  if (isLoading || !data) return <Spinner />;
  const { stats } = data;

  return (
    <>
      <PageHead
        title={`Good to see you, ${user.first_name || user.username}`}
        intro={stats.pending_submissions
          ? `${stats.pending_submissions} submission${stats.pending_submissions > 1 ? "s are" : " is"} waiting for a grade.`
          : "You're up to date with grading."}
        actions={<button className="btn" onClick={() => setCreating(true)}>New course</button>}
      />
      <Stats items={[
        ["Courses", stats.courses],
        ["Students", stats.students],
        ["Materials", stats.materials],
        ["To grade", stats.pending_submissions],
        ["Average grade", stats.average_grade_pct != null ? `${stats.average_grade_pct}%` : null],
      ]} />

      <div className="grid-2">
        <section>
          <SectionHead title="My courses" />
          {data.courses.length ? (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Course</th><th>Seats</th><th>Content</th><th>Avg grade</th><th>Absence rate</th></tr></thead>
                <tbody>
                  {data.courses.map((c) => (
                    <tr key={c.id}>
                      <td>
                        <Link to={`/courses/${c.id}`}><strong>{c.title}</strong></Link>{" "}
                        {!c.is_published && <Badge kind="warn">Draft</Badge>}
                      </td>
                      <td style={{ minWidth: 140 }}>
                        <Meter value={(c.enrolled / c.capacity) * 100} label="Seats filled" />
                        <span className="faint">{c.enrolled} / {c.capacity}</span>
                      </td>
                      <td className="faint">{c.materials} materials, {c.assignments} assignments</td>
                      <td>{c.average_grade_pct != null ? `${c.average_grade_pct}%` : "—"}</td>
                      <td>{c.absence_rate != null ? `${c.absence_rate}%` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty action={<button className="btn" onClick={() => setCreating(true)}>Create your first course</button>}>
              You don't teach any course yet.
            </Empty>
          )}
        </section>

        <section>
          <SectionHead title="Waiting for a grade" link={["Open grading", "/tutor/grading"]} />
          {data.pending_submissions.length ? (
            <ol className="timeline">
              {data.pending_submissions.map((s) => (
                <li key={s.id}>
                  <Link className="list-title" to={`/tutor/grading?assignment=${s.assignment_id}`}>{s.student}</Link>{" "}
                  {s.is_late && <Badge kind="bad">Late</Badge>}
                  <div className="due">{s.assignment_title} · {s.course_title}</div>
                  <div className="due">Submitted {fromNow(s.submitted_at)}</div>
                </li>
              ))}
            </ol>
          ) : <Empty>Nothing to grade.</Empty>}
        </section>
      </div>
      {creating && <CourseForm onClose={() => setCreating(false)} />}
    </>
  );
}
