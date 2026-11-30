import { Link } from "react-router-dom";
import { useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import {
  Badge, Empty, Highlight, Meter, PageHead, SectionHead, Spinner, Stats, fmtDateTime, fromNow, score,
} from "../../components/ui";

export default function StudentDashboard() {
  const { user } = useAuth();
  const { data, isLoading } = useGet("dashboard-student", "/dashboard/student/");
  if (isLoading || !data) return <Spinner />;
  const { stats } = data;

  return (
    <>
      <PageHead
        title={`Hello, ${user.first_name || user.username}`}
        intro={stats.pending_assignments
          ? `You have ${stats.pending_assignments} assignment${stats.pending_assignments > 1 ? "s" : ""} to hand in.`
          : "Nothing due right now. A good moment to catch up on reading."}
      />
      <Stats items={[
        ["Courses", stats.enrolled_courses],
        ["Assignments to hand in", stats.pending_assignments],
        ["Average grade", stats.average_grade_pct != null ? `${stats.average_grade_pct}%` : null],
        ["Documents finished", stats.materials_completed],
        ["Attendance", stats.attendance_rate != null ? `${stats.attendance_rate}%` : null],
      ]} />

      <div className="grid-2">
        <div className="stack-lg">
          <section>
            <SectionHead title="Continue reading" link={["Full history", "/student/history"]} />
            {data.continue_reading.length ? (
              <ul className="list">
                {data.continue_reading.map((m) => (
                  <li key={m.material_id} className="spread">
                    <div>
                      <Link className="list-title" to={`/materials/${m.material_id}`}>
                        <Highlight progress={m.progress}>{m.title}</Highlight>
                      </Link>
                      <div className="faint">{m.course_title} · {Math.round(m.progress)}% · {fromNow(m.last_read_at)}</div>
                    </div>
                    <Link className="btn secondary small" to={`/materials/${m.material_id}`}>Resume</Link>
                  </li>
                ))}
              </ul>
            ) : (
              <Empty>Documents you start reading appear here so you can resume them.</Empty>
            )}
          </section>

          <section>
            <SectionHead title="My courses" link={["Browse catalogue", "/courses"]} />
            {data.courses.length ? (
              <ul className="list">
                {data.courses.map((c) => (
                  <li key={c.id}>
                    <div className="spread">
                      <Link className="list-title" to={`/courses/${c.id}`}>{c.title}</Link>
                      <span className="faint">{c.tutor}</span>
                    </div>
                    <Meter value={c.progress} label={`${c.title} progress`} />
                  </li>
                ))}
              </ul>
            ) : (
              <Empty action={<Link className="btn" to="/courses">Find a course</Link>}>
                You're not enrolled in any course yet.
              </Empty>
            )}
          </section>
        </div>

        <div className="stack-lg">
          <section>
            <SectionHead title="Due next" />
            {data.upcoming_assignments.length ? (
              <ol className="timeline">
                {data.upcoming_assignments.map((a) => {
                  const soon = new Date(a.due_date) - Date.now() < 3 * 86400e3;
                  return (
                    <li key={a.id} className={soon ? "soon" : ""}>
                      <Link className="list-title" to={`/assignments/${a.id}`}>{a.title}</Link>
                      <div className="due">{a.course_title}</div>
                      <div className="due">Due {fmtDateTime(a.due_date)} ({fromNow(a.due_date)})</div>
                    </li>
                  );
                })}
              </ol>
            ) : (
              <Empty>No open assignments.</Empty>
            )}
          </section>

          <section>
            <SectionHead title="Latest grades" link={["All grades", "/student/grades"]} />
            {data.recent_grades.length ? (
              <ul className="list">
                {data.recent_grades.map((g) => (
                  <li key={g.id}>
                    <div className="spread">
                      <Link className="list-title" to={`/assignments/${g.assignment_id}`}>{g.assignment_title}</Link>
                      <Badge kind={g.grade / g.max_score >= 0.5 ? "ok" : "bad"}>{score(g.grade, g.max_score)}</Badge>
                    </div>
                    {g.feedback && <p className="faint">“{g.feedback}”</p>}
                  </li>
                ))}
              </ul>
            ) : (
              <Empty>Grades appear here once your tutor marks your work.</Empty>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
