import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { HOME_BY_ROLE, useAuth } from "../auth/AuthContext";
import { useAction, useGet, api } from "../api/hooks";

const NAV = {
  STUDENT: [
    ["/student", "Dashboard"],
    ["/courses", "Course catalogue"],
    ["/student/grades", "Grades"],
    ["/student/history", "Reading history"],
    ["/support", "Help & disputes"],
  ],
  TUTOR: [
    ["/tutor", "Dashboard"],
    ["/tutor/grading", "Grading"],
    ["/courses", "All courses"],
    ["/support", "Support"],
  ],
  ADMIN: [
    ["/admin", "Dashboard"],
    ["/admin/users", "Users & roles"],
    ["/courses", "Courses"],
    ["/admin/tickets", "Issues & disputes"],
    ["/admin/activity", "Activity log"],
  ],
};

function Brand() {
  return (
    <div className="brand-wrap">
      <Link to="/" className="brand">
        <span>Margin</span>
      </Link>
    </div>
  );
}

/** Students see a banner whenever a tutor has a call open for one of their courses. */
function CallBanner() {
  const navigate = useNavigate();
  const { data } = useGet("calls-active", "/calls/active/", undefined, { refetchInterval: 15000 });
  const join = useAction((id) => api.post(`/calls/${id}/join/`), {
    invalidate: ["calls-active"],
    onSuccess: (call) => navigate(`/calls/${call.id}`),
  });
  const call = data?.find((c) => c.my_status !== "PRESENT") || data?.[0];
  if (!call) return null;
  return (
    <div className="call-banner" role="alert">
      <span>
        <span className="pulse" aria-hidden="true" />
        <strong>{call.tutor_username}</strong> started a voice call for <strong>{call.course_title}</strong>.
        {call.my_status === "PRESENT" ? " You're marked present." : " Join to be marked present."}
      </span>
      {call.my_status === "PRESENT" ? (
        <Link className="btn secondary small" to={`/calls/${call.id}`}>Return to call</Link>
      ) : (
        <button className="btn small" onClick={() => join.mutate(call.id)} disabled={join.isPending}>
          Join call
        </button>
      )}
    </div>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  useEffect(() => setOpen(false), [location.pathname]);

  return (
    <div className="shell">
      <aside className={`sidebar${open ? "" : " collapsed"}`}>
        <div className="mobile-bar">
          <Brand />
          <button className="menu-toggle" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
            {open ? "Close" : "Menu"}
          </button>
        </div>
        <Brand />
        <nav className="nav" aria-label="Main">
          {NAV[user.role].map(([to, label]) => (
            <NavLink key={to} to={to} end={to === HOME_BY_ROLE[user.role]}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          <div>
            <strong>{user.first_name ? `${user.first_name} ${user.last_name}` : user.username}</strong>
            <span className="role-tag">{user.role === "ADMIN" ? "Administrator" : user.role === "TUTOR" ? "Tutor" : "Student"}</span>
          </div>
          <Link to="/profile" style={{ color: "inherit" }}>Profile</Link>
          <button className="link-button" onClick={logout}>Sign out</button>
        </div>
      </aside>
      <main className="main" id="main">
        {user.role === "STUDENT" && <CallBanner />}
        <Outlet />
      </main>
    </div>
  );
}
