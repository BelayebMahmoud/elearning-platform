import { useDeferredValue, useState } from "react";
import { rows } from "../../api/client";
import { useGet } from "../../api/hooks";
import { Empty, PageHead, Spinner, fmtDateTime } from "../../components/ui";

const ACTIONS = [
  ["", "All actions"], ["user.registered", "Registrations"], ["course.created", "Courses created"],
  ["course.enrolled", "Enrollments"], ["material.uploaded", "Uploads"], ["assignment.submitted", "Submissions"],
  ["assignment.graded", "Grades"], ["call.ended", "Voice calls"], ["ticket.opened", "Issues opened"],
];

export default function Activity() {
  const [action, setAction] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const q = useDeferredValue(search);
  const { data, isLoading } = useGet(["activity", action, q, page], "/activity/", {
    action: action || undefined, search: q || undefined, page, page_size: 50,
  });
  const items = rows(data);

  return (
    <>
      <PageHead title="Activity log" intro="Everything that changes on the platform, newest first." />
      <div className="row" style={{ marginBottom: 20 }}>
        <select className="input" style={{ width: "auto" }} aria-label="Action" value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }}>
          {ACTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        <input className="input" type="search" style={{ maxWidth: 300 }} placeholder="Search descriptions or users"
          aria-label="Search activity" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
      </div>
      {isLoading ? <Spinner /> : items.length ? (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>When</th><th>Who</th><th>What happened</th><th>Action</th></tr></thead>
              <tbody>
                {items.map((a) => (
                  <tr key={a.id}>
                    <td className="faint" style={{ whiteSpace: "nowrap" }}>{fmtDateTime(a.created_at)}</td>
                    <td>{a.actor_username || "system"}</td>
                    <td>{a.description}</td>
                    <td className="faint">{a.action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="row" style={{ marginTop: 16 }}>
            <button className="btn secondary small" disabled={!data.previous} onClick={() => setPage(page - 1)}>Newer</button>
            <span className="faint">Page {page} of {Math.max(1, Math.ceil(data.count / 50))}</span>
            <button className="btn secondary small" disabled={!data.next} onClick={() => setPage(page + 1)}>Older</button>
          </div>
        </>
      ) : <Empty>No activity matches these filters.</Empty>}
    </>
  );
}
