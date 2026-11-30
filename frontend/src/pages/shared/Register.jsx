import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, errorMessage } from "../../api/client";
import { HOME_BY_ROLE, useAuth } from "../../auth/AuthContext";
import { Field } from "../../components/ui";
import { AuthAside } from "./Login";

export default function Register() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    username: "", email: "", first_name: "", last_name: "", password: "", role: "STUDENT",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/auth/register/", form);
      const user = await login(form.username, form.password);
      navigate(HOME_BY_ROLE[user.role], { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const input = (key, props = {}) => (id) => (
    <input id={id} className="input" value={form[key]} onChange={set(key)} required {...props} />
  );

  return (
    <div className="auth">
      <AuthAside />
      <form className="auth-form" onSubmit={submit}>
        <div>
          <h2>Create your account</h2>
          <p className="muted">
            Already registered? <Link to="/login">Sign in</Link>
          </p>
        </div>
        {error && <div className="notice error">{error}</div>}
        <fieldset className="row" style={{ border: 0, padding: 0, margin: 0 }}>
          <legend className="field" style={{ fontWeight: 700, fontSize: "var(--t-sm)", marginBottom: 6 }}>I am a</legend>
          {[["STUDENT", "Student"], ["TUTOR", "Tutor"]].map(([value, label]) => (
            <label key={value} className="check">
              <input type="radio" name="role" value={value} checked={form.role === value} onChange={set("role")} />
              {label}
            </label>
          ))}
        </fieldset>
        <div className="form-grid">
          <Field label="First name">{input("first_name", { autoComplete: "given-name" })}</Field>
          <Field label="Last name">{input("last_name", { autoComplete: "family-name" })}</Field>
        </div>
        <Field label="Username">{input("username", { autoComplete: "username" })}</Field>
        <Field label="Email">{input("email", { type: "email", autoComplete: "email" })}</Field>
        <Field label="Password" hint="At least 8 characters, not only numbers.">
          {input("password", { type: "password", autoComplete: "new-password", minLength: 8 })}
        </Field>
        <button className="btn" disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
        <p className="faint">Administrator accounts are created by an existing administrator.</p>
      </form>
    </div>
  );
}
