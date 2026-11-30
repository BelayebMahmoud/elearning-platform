import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../../api/client";
import { HOME_BY_ROLE, useAuth } from "../../auth/AuthContext";
import { Field, Highlight } from "../../components/ui";

const DEMO = ["student1", "tutor1", "admin"];

export function AuthAside() {
  return (
    <section className="auth-side">
      <div className="brand-wrap">
        <span className="brand"><span>Margin</span></span>
      </div>
      <div>
        <h1>
          Pick up <Highlight progress={100}>where you left off.</Highlight>
        </h1>
        <p>
          Courses, labs and lectures in one place. Every PDF, video and reading remembers your page, so the next
          session starts exactly where the last one ended.
        </p>
      </div>
      <p className="faint" style={{ color: "#9aa6bd" }}>Higher Institute of Management of Tunis</p>
    </section>
  );
}

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={HOME_BY_ROLE[user.role]} replace />;

  const submit = async (e, creds = form) => {
    e?.preventDefault();
    setBusy(true);
    setError("");
    try {
      const u = await login(creds.username, creds.password);
      navigate(location.state?.from || HOME_BY_ROLE[u.role], { replace: true });
    } catch (err) {
      setError(err.response?.status === 401 ? "That username and password don't match an account." : errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth">
      <AuthAside />
      <form className="auth-form" onSubmit={submit}>
        <div>
          <h2>Sign in</h2>
          <p className="muted">
            New here? <Link to="/register">Create an account</Link>
          </p>
        </div>
        {error && <div className="notice error">{error}</div>}
        <Field label="Username">
          {(id) => (
            <input id={id} className="input" autoComplete="username" required value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })} />
          )}
        </Field>
        <Field label="Password">
          {(id) => (
            <input id={id} className="input" type="password" autoComplete="current-password" required
              value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          )}
        </Field>
        <button className="btn" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        <div className="demo-accounts">
          Demo data loaded? Sign in as
          <div>
            {DEMO.map((u) => (
              <button key={u} type="button" className="btn ghost small"
                onClick={() => submit(null, { username: u, password: "Passw0rd!" })}>
                {u}
              </button>
            ))}
          </div>
        </div>
      </form>
    </div>
  );
}
