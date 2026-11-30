import { useDeferredValue, useState } from "react";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Empty, Field, Modal, PageHead, Spinner, fmtDate } from "../../components/ui";

const ROLES = [["STUDENT", "Student"], ["TUTOR", "Tutor"], ["ADMIN", "Administrator"]];

function NewUser({ onClose }) {
  const [form, setForm] = useState({ username: "", email: "", first_name: "", last_name: "", password: "", role: "STUDENT" });
  const save = useAction(() => api.post("/auth/users/", form), { invalidate: ["users"], success: "Account created.", onSuccess: onClose });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  return (
    <Modal title="Create an account" onClose={onClose}>
      <form className="form-grid" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
        <Field label="First name">{(id) => <input id={id} className="input" value={form.first_name} onChange={set("first_name")} />}</Field>
        <Field label="Last name">{(id) => <input id={id} className="input" value={form.last_name} onChange={set("last_name")} />}</Field>
        <Field label="Username">{(id) => <input id={id} className="input" required value={form.username} onChange={set("username")} />}</Field>
        <Field label="Email">{(id) => <input id={id} className="input" type="email" required value={form.email} onChange={set("email")} />}</Field>
        <Field label="Role">{(id) => (
          <select id={id} className="input" value={form.role} onChange={set("role")}>
            {ROLES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        )}</Field>
        <Field label="Temporary password">{(id) => <input id={id} className="input" type="password" required minLength={8} value={form.password} onChange={set("password")} />}</Field>
        <div className="full row">
          <button className="btn" disabled={save.isPending}>Create account</button>
          <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
        </div>
      </form>
    </Modal>
  );
}

export default function Users() {
  const { user: me } = useAuth();
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("");
  const [creating, setCreating] = useState(false);
  const q = useDeferredValue(search);
  const { data, isLoading } = useGet(["users", q, role], "/auth/users/", { search: q || undefined, role: role || undefined, page_size: 200 });
  const setUserRole = useAction(({ id, role }) => api.patch(`/auth/users/${id}/`, { role }), {
    invalidate: ["users", "dashboard-admin"], success: (u) => `${u.username} is now ${u.role.toLowerCase()}.`,
  });
  const toggle = useAction((id) => api.post(`/auth/users/${id}/toggle_active/`), {
    invalidate: ["users"], success: (u) => `${u.username} ${u.is_active ? "can sign in again" : "can no longer sign in"}.`,
  });
  const users = rows(data);

  return (
    <>
      <PageHead title="Users & roles" intro="Change roles, suspend accounts or create accounts for staff."
        actions={<button className="btn" onClick={() => setCreating(true)}>Create account</button>} />
      <div className="row" style={{ marginBottom: 20 }}>
        <input className="input" type="search" style={{ maxWidth: 320 }} placeholder="Search name, username or email"
          aria-label="Search users" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input" style={{ width: "auto" }} aria-label="Role" value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="">All roles</option>
          {ROLES.map(([v, l]) => <option key={v} value={v}>{l}s</option>)}
        </select>
      </div>
      {isLoading ? <Spinner /> : users.length ? (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Joined</th><th>Status</th><th /></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td><strong>{u.first_name} {u.last_name}</strong> <span className="faint">@{u.username}</span></td>
                  <td>{u.email}</td>
                  <td>
                    <select className="input" style={{ width: "auto", padding: "4px 8px" }} aria-label={`Role of ${u.username}`}
                      value={u.role} disabled={u.id === me.id} onChange={(e) => setUserRole.mutate({ id: u.id, role: e.target.value })}>
                      {ROLES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                    </select>
                  </td>
                  <td className="faint">{fmtDate(u.date_joined)}</td>
                  <td>{u.is_active ? <Badge kind="ok">Active</Badge> : <Badge kind="bad">Suspended</Badge>}</td>
                  <td>
                    {u.id !== me.id && (
                      <button className={`btn small ${u.is_active ? "danger" : "secondary"}`} onClick={() => toggle.mutate(u.id)}>
                        {u.is_active ? "Suspend" : "Reactivate"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <Empty>No account matches these filters.</Empty>}
      {creating && <NewUser onClose={() => setCreating(false)} />}
    </>
  );
}
