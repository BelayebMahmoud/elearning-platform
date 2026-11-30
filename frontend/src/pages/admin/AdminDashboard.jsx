import { Link } from "react-router-dom";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useGet } from "../../api/hooks";
import { Badge, Empty, Meter, PageHead, SectionHead, Spinner, Stats, fromNow, pretty } from "../../components/ui";

const axis = { fontSize: 12, fill: "#4a5873" };
const short = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" });

export default function AdminDashboard() {
  const { data, isLoading } = useGet("dashboard-admin", "/dashboard/admin/", undefined, { refetchInterval: 30000 });
  if (isLoading || !data) return <Spinner />;
  const { stats } = data;
  const series = data.signups_per_day.map((d, i) => ({ date: short(d.date), signups: d.count, activity: data.activity_per_day[i].count }));

  return (
    <>
      <PageHead title="Platform overview" intro={`${stats.users} accounts, ${stats.courses} courses and ${stats.open_tickets} open issue${stats.open_tickets === 1 ? "" : "s"}.`} />
      <Stats items={[
        ["Students", stats.students], ["Tutors", stats.tutors], ["Courses", stats.courses],
        ["Enrollments", stats.enrollments], ["Submissions", stats.submissions],
        ["Open issues", stats.open_tickets], ["Live calls", stats.active_calls],
      ]} />

      <div className="grid-2">
        <div className="stack-lg">
          <section>
            <SectionHead title="Last 30 days" />
            <div className="chart-box" role="img" aria-label="New accounts and platform actions per day over the last 30 days">
              <ResponsiveContainer>
                <LineChart data={series} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="#e9edf4" vertical={false} />
                  <XAxis dataKey="date" tick={axis} tickLine={false} interval={6} axisLine={{ stroke: "#d8dee9" }} />
                  <YAxis tick={axis} tickLine={false} axisLine={false} allowDecimals={false} />
                  <Legend iconType="plainline" wrapperStyle={{ fontSize: 13 }} />
                <Tooltip />
                  <Line type="monotone" dataKey="activity" name="Platform actions" stroke="#2f5bea" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="signups" name="New accounts" stroke="#e0a800" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section>
            <SectionHead title="Most enrolled courses" link={["All courses", "/courses"]} />
            <ul className="list">
              {data.top_courses.map((c) => (
                <li key={c.id}>
                  <div className="spread">
                    <Link className="list-title" to={`/courses/${c.id}`}>{c.title}</Link>
                    <span className="faint">{c.tutor}</span>
                  </div>
                  <Meter value={(c.enrolled / c.capacity) * 100} label="Seats filled" />
                </li>
              ))}
            </ul>
          </section>
        </div>

        <div className="stack-lg">
          <section>
            <SectionHead title="Open issues" link={["Handle issues", "/admin/tickets"]} />
            {data.open_tickets.length ? (
              <ul className="list">
                {data.open_tickets.map((t) => (
                  <li key={t.id}>
                    <div className="spread">
                      <Link className="list-title" to="/admin/tickets">{t.subject}</Link>
                      <Badge>{t.priority}</Badge>
                    </div>
                    <div className="faint">{pretty(t.category)} · {t.created_by} · {fromNow(t.created_at)}</div>
                  </li>
                ))}
              </ul>
            ) : <Empty>No open issues.</Empty>}
          </section>

          <section>
            <SectionHead title="Recent activity" link={["Full log", "/admin/activity"]} />
            <ul className="list">
              {data.recent_activity.slice(0, 10).map((a) => (
                <li key={a.id}>
                  <div>{a.description}</div>
                  <div className="faint">{a.actor} · {fromNow(a.created_at)}</div>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </>
  );
}
