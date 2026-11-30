import { Link, useParams } from "react-router-dom";
import { api, useAction, useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { Badge, PageHead, Spinner, fmtDateTime } from "../../components/ui";

export default function CallRoom() {
  const { callId } = useParams();
  const { user } = useAuth();
  const isTutor = user.role !== "STUDENT";
  const { data: call, isLoading, error } = useGet(["call", callId], `/calls/${callId}/`, undefined, {
    refetchInterval: (q) => (q.state.data?.status === "ACTIVE" ? 5000 : false),
  });
  const invalidate = ["call", "calls", "calls-active", "course-analytics"];
  const end = useAction(() => api.post(`/calls/${callId}/end/`), {
    invalidate, success: (c) => `Call ended. ${c.absent_count} student${c.absent_count === 1 ? "" : "s"} marked absent.`,
  });
  const mark = useAction(({ student, status }) => api.post(`/calls/${callId}/mark/`, { student, status }), { invalidate });
  const join = useAction(() => api.post(`/calls/${callId}/join/`), { invalidate });

  if (isLoading) return <Spinner />;
  if (error) return <p className="notice error">This call isn't available to you.</p>;
  const active = call.status === "ACTIVE";

  return (
    <>
      <PageHead
        crumbs={[[call.course_title, `/courses/${call.course}`], ["Voice call"]]}
        title={call.title || "Voice call"}
        intro={active ? `Started ${fmtDateTime(call.started_at)} by ${call.tutor_username}.`
          : `Ended ${fmtDateTime(call.ended_at)}. ${call.present_count} present, ${call.absent_count} absent.`}
        actions={isTutor && active && (
          <button className="btn danger" disabled={end.isPending}
            onClick={() => window.confirm("End the call? Students who haven't joined will be marked absent.") && end.mutate()}>
            End call and record absences
          </button>
        )}
      />

      <div className="call-room">
        <div className="stack">
          {active ? (
            !isTutor && call.my_status !== "PRESENT" ? (
              <div className="empty">
                <p>Join to be marked present. Your microphone is used; the camera stays off.</p>
                <button className="btn" onClick={() => join.mutate()} disabled={join.isPending}>Join call</button>
              </div>
            ) : (
              <>
                <iframe className="call-frame" src={call.join_url} title="Voice call"
                  allow="microphone; camera; display-capture; autoplay; clipboard-write" />
                <p className="faint">
                  Audio not starting? <a href={call.join_url} target="_blank" rel="noreferrer">Open the call in a new tab</a>.
                </p>
              </>
            )
          ) : (
            <div className="empty"><p>This call has ended.</p>
              <Link className="btn secondary" to={`/courses/${call.course}`}>Back to course</Link>
            </div>
          )}
        </div>

        <aside className="panel stack" aria-live="polite">
          {isTutor ? (
            <>
              <div className="spread">
                <h3>Attendance</h3>
                <span className="faint">{call.present_count} / {call.total_count} present</span>
              </div>
              <ul className="list">
                {call.records.map((r) => (
                  <li key={r.id} className="spread">
                    <div>
                      <strong>{r.student_name}</strong>
                      <div><Badge>{r.status}</Badge>{r.marked_manually && <span className="faint"> edited</span>}</div>
                    </div>
                    <button className="btn ghost small" disabled={mark.isPending}
                      onClick={() => mark.mutate({ student: r.student, status: r.status === "PRESENT" ? "ABSENT" : "PRESENT" })}>
                      Mark {r.status === "PRESENT" ? "absent" : "present"}
                    </button>
                  </li>
                ))}
              </ul>
              {!call.records.length && <p className="faint">No students are enrolled in this course.</p>}
            </>
          ) : (
            <>
              <h3>Your attendance</h3>
              <Badge>{call.my_status || "PENDING"}</Badge>
              <p className="faint">You stay marked present even if you leave the call early.</p>
            </>
          )}
        </aside>
      </div>
    </>
  );
}
