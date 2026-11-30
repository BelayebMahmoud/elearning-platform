import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useGet } from "../../api/hooks";
import { Empty, Meter, SectionHead, Spinner, pretty } from "../../components/ui";

const axis = { fontSize: 12, fill: "#4a5873" };

export default function CourseAnalytics({ courseId }) {
  const { data, isLoading } = useGet(["course-analytics", courseId], `/courses/${courseId}/analytics/`);
  if (isLoading || !data) return <Spinner />;
  const chart = data.assignments.map((a) => ({ name: a.title.length > 22 ? `${a.title.slice(0, 21)}…` : a.title, average: a.average_pct ?? 0, submitted: a.submission_rate }));

  return (
    <div className="stack-lg">
      <section>
        <SectionHead title="Assignment results" />
        {chart.length ? (
          <div className="chart-box" role="img" aria-label="Average grade and submission rate per assignment">
            <ResponsiveContainer>
              <BarChart data={chart} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid stroke="#e9edf4" vertical={false} />
                <XAxis dataKey="name" tick={axis} tickLine={false} axisLine={{ stroke: "#d8dee9" }} />
                <YAxis domain={[0, 100]} tick={axis} tickLine={false} axisLine={false} unit="%" />
                <Legend iconType="plainline" wrapperStyle={{ fontSize: 13 }} />
                <Tooltip formatter={(v) => `${v}%`} />
                <Bar dataKey="submitted" name="Submitted" fill="#2f5bea" radius={[3, 3, 0, 0]} />
                <Bar dataKey="average" name="Average grade" fill="#f2c400" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <Empty>No assignments yet.</Empty>}
      </section>

      <section>
        <SectionHead title={`Students (${data.students.length} of ${data.course.capacity})`} />
        {data.students.length ? (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Student</th><th>Reading progress</th><th>Documents finished</th><th>Average grade</th><th>Present</th><th>Absent</th></tr></thead>
              <tbody>
                {data.students.map((s) => (
                  <tr key={s.id}>
                    <td><strong>{s.name}</strong> <span className="faint">@{s.username}</span></td>
                    <td style={{ minWidth: 180 }}><Meter value={s.progress} /></td>
                    <td>{s.materials_completed} / {data.course.materials}</td>
                    <td>{s.average_grade_pct != null ? `${s.average_grade_pct}%` : "—"}</td>
                    <td>{s.present}</td>
                    <td style={{ color: s.absent ? "var(--bad)" : undefined }}>{s.absent}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <Empty>No students enrolled yet.</Empty>}
      </section>

      <section>
        <SectionHead title="Material engagement" />
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Material</th><th>Type</th><th>Times opened</th><th>Finished</th><th>Average progress</th></tr></thead>
            <tbody>
              {data.materials.map((m) => (
                <tr key={m.id}>
                  <td>{m.title}</td>
                  <td><span className="type-chip">{pretty(m.document_type)}</span></td>
                  <td>{m.reads}</td>
                  <td>{m.completed}</td>
                  <td style={{ minWidth: 160 }}><Meter value={m.average_progress ?? 0} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
