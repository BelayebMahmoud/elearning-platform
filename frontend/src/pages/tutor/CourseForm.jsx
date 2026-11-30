import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { Field, Modal } from "../../components/ui";

/** Create (no `course`) or edit a course. */
export default function CourseForm({ course, onClose }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: course?.title ?? "",
    description: course?.description ?? "",
    category: course?.category ?? "",
    enrollment_capacity: course?.enrollment_capacity ?? 30,
    is_published: course?.is_published ?? true,
    tutor_id: course?.tutor?.id ?? "",
  });
  const tutors = useGet("tutors", user.role === "ADMIN" ? "/auth/users/" : null, { role: "TUTOR", page_size: 200 });
  const save = useAction(
    (body) => (course ? api.patch(`/courses/${course.id}/`, body) : api.post("/courses/", body)),
    {
      invalidate: ["courses", "course", "dashboard-tutor"],
      success: course ? "Course saved." : "Course created.",
      onSuccess: (data) => { onClose(); if (!course) navigate(`/courses/${data.id}`); },
    },
  );
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  const submit = (e) => {
    e.preventDefault();
    const body = { ...form, enrollment_capacity: Number(form.enrollment_capacity) };
    if (user.role !== "ADMIN" || !body.tutor_id) delete body.tutor_id;
    save.mutate(body);
  };

  return (
    <Modal title={course ? "Edit course" : "New course"} onClose={onClose}>
      <form className="form-grid" onSubmit={submit}>
        <div className="full">
          <Field label="Title">{(id) => <input id={id} className="input" required value={form.title} onChange={set("title")} />}</Field>
        </div>
        <div className="full">
          <Field label="Description">
            {(id) => <textarea id={id} className="input" required value={form.description} onChange={set("description")} />}
          </Field>
        </div>
        <Field label="Category">{(id) => <input id={id} className="input" value={form.category} onChange={set("category")} />}</Field>
        <Field label="Enrollment capacity">
          {(id) => <input id={id} className="input" type="number" min={1} required value={form.enrollment_capacity} onChange={set("enrollment_capacity")} />}
        </Field>
        {user.role === "ADMIN" && (
          <div className="full">
            <Field label="Tutor">
              {(id) => (
                <select id={id} className="input" required={!course} value={form.tutor_id} onChange={set("tutor_id")}>
                  <option value="">Choose a tutor</option>
                  {rows(tutors.data).map((t) => <option key={t.id} value={t.id}>{t.first_name} {t.last_name} ({t.username})</option>)}
                </select>
              )}
            </Field>
          </div>
        )}
        <label className="check full">
          <input type="checkbox" checked={form.is_published} onChange={set("is_published")} />
          Published (students can see and enroll)
        </label>
        <div className="full row">
          <button className="btn" disabled={save.isPending}>{course ? "Save course" : "Create course"}</button>
          <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
        </div>
      </form>
    </Modal>
  );
}
