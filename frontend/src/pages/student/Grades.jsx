import { Link } from "react-router-dom";
import { rows } from "../../api/client";
import { useGet } from "../../api/hooks";
import { Badge, Empty, PageHead, Spinner, fmtDate, score } from "../../components/ui";

export default function Grades() {
  const { data, isLoading } = useGet("grades", "/grades/", { page_size: 200 });
  const { data: summary } = useGet("grades-summary", "/grades/summary/");
  if (isLoading) return <Spinner />;
  const grades = rows(data);

  return (
    <>
      <PageHead title="Grades" intro="Every marked assignment with your tutor's feedback." />
      {summary?.length > 0 && (
        <dl className="stats">
          {summary.map((s) => (
            <div className="stat" key={s.course_id}>
              <dd className="stat-value" style={{ margin: 0 }}>{s.average}</dd>
              <dt className="stat-label">{s.course_title} · average of {s.count}</dt>
            </div>
          ))}
        </dl>
      )}
      {grades.length ? (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr><th>Assignment</th><th>Course</th><th>Grade</th><th>Feedback</th><th>Marked</th></tr>
            </thead>
            <tbody>
              {grades.map((g) => (
                <tr key={g.id}>
                  <td><Link to={`/assignments/${g.assignment}`}>{g.assignment_title}</Link></td>
                  <td>{g.course_title}</td>
                  <td><Badge kind={g.grade / g.max_score >= 0.5 ? "ok" : "bad"}>{score(g.grade, g.max_score)}</Badge></td>
                  <td style={{ maxWidth: 360 }}>{g.feedback || <span className="faint">No comment</span>}</td>
                  <td className="faint">{fmtDate(g.graded_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty>No grades yet. Submitted work shows up here once it's marked.</Empty>
      )}
    </>
  );
}
