import { useState } from "react";
import { api, useAction } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { Field, PageHead, fmtDate } from "../../components/ui";

export default function Profile() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({ first_name: user.first_name, last_name: user.last_name, email: user.email, bio: user.bio || "" });
  const [pw, setPw] = useState({ old_password: "", new_password: "" });
  const save = useAction(() => api.patch("/auth/me/", form), { success: "Profile saved.", onSuccess: setUser });
  const change = useAction(() => api.post("/auth/change-password/", pw), {
    success: "Password changed.", onSuccess: () => setPw({ old_password: "", new_password: "" }),
  });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <>
      <PageHead title="Profile" intro={`Signed in as @${user.username} since ${fmtDate(user.date_joined)}.`} />
      <div className="grid-2">
        <form className="panel form-grid" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
          <Field label="First name">{(id) => <input id={id} className="input" value={form.first_name} onChange={set("first_name")} />}</Field>
          <Field label="Last name">{(id) => <input id={id} className="input" value={form.last_name} onChange={set("last_name")} />}</Field>
          <div className="full"><Field label="Email">{(id) => <input id={id} className="input" type="email" required value={form.email} onChange={set("email")} />}</Field></div>
          <div className="full"><Field label="About you">{(id) => <textarea id={id} className="input" value={form.bio} onChange={set("bio")} />}</Field></div>
          <div className="full"><button className="btn" disabled={save.isPending}>Save profile</button></div>
        </form>
        <form className="panel stack" onSubmit={(e) => { e.preventDefault(); change.mutate(); }}>
          <h3>Change password</h3>
          <Field label="Current password">{(id) => <input id={id} className="input" type="password" required autoComplete="current-password" value={pw.old_password} onChange={(e) => setPw({ ...pw, old_password: e.target.value })} />}</Field>
          <Field label="New password" hint="At least 8 characters.">{(id) => <input id={id} className="input" type="password" required minLength={8} autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />}</Field>
          <button className="btn secondary" disabled={change.isPending} style={{ width: "fit-content" }}>Change password</button>
        </form>
      </div>
    </>
  );
}
