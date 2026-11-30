import { useState } from "react";
import { Link } from "react-router-dom";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { Badge, Empty, Highlight, Meter, PageHead, Spinner, Tabs, fmtDateTime, fromNow, pretty } from "../../components/ui";

export default function History() {
  const [tab, setTab] = useState("states");
  const [type, setType] = useState("");
  const states = useGet("reading-states", "/reading-states/", { page_size: 200 });
  const history = useGet(["interactions", type], "/interactions/", { page_size: 100, interaction_type: type || undefined });
  const reset = useAction((id) => api.delete(`/reading-states/${id}/`), {
    invalidate: ["reading-states", "dashboard-student"], success: "Progress reset. The document starts from the beginning next time.",
  });

  return (
    <>
      <PageHead title="Reading history" intro="Where you are in each document, and everything you've opened." />
      <Tabs value={tab} onChange={setTab} tabs={[["states", "Reading progress"], ["log", "Activity log"]]} />

      {tab === "states" && (states.isLoading ? <Spinner /> : rows(states.data).length ? (
        <ul className="list">
          {rows(states.data).map((s) => (
            <li key={s.id}>
              <div className="spread">
                <div>
                  <Link className="list-title" to={`/materials/${s.material}`}>
                    <Highlight progress={Number(s.progress)}>{s.material_title}</Highlight>
                  </Link>
                  <div className="faint">{s.course_title} · {pretty(s.document_type)} · {fromNow(s.last_read_at)}</div>
                </div>
                <div className="row">
                  <Link className="btn secondary small" to={`/materials/${s.material}`}>{s.completed ? "Open" : "Resume"}</Link>
                  <button className="btn ghost small" onClick={() => reset.mutate(s.id)}>Reset</button>
                </div>
              </div>
              <Meter value={s.progress} />
            </li>
          ))}
        </ul>
      ) : <Empty>Open a course document to start tracking your progress.</Empty>)}

      {tab === "log" && (
        <>
          <div className="row" style={{ marginBottom: 16 }}>
            <label className="faint" htmlFor="type">Show</label>
            <select id="type" className="input" style={{ width: "auto" }} value={type} onChange={(e) => setType(e.target.value)}>
              <option value="">All activity</option>
              <option value="READ">Opened</option>
              <option value="DOWNLOAD">Downloaded</option>
              <option value="COMPLETE">Completed</option>
            </select>
          </div>
          {history.isLoading ? <Spinner /> : rows(history.data).length ? (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>When</th><th>Document</th><th>Course</th><th>Action</th></tr></thead>
                <tbody>
                  {rows(history.data).map((i) => (
                    <tr key={i.id}>
                      <td className="faint">{fmtDateTime(i.interaction_date)}</td>
                      <td><Link to={`/materials/${i.material}`}>{i.material_title}</Link></td>
                      <td>{i.course_title}</td>
                      <td><Badge>{i.interaction_type}</Badge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <Empty>No activity yet.</Empty>}
        </>
      )}
    </>
  );
}
