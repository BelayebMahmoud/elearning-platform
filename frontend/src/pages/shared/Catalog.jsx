import { useDeferredValue, useState } from "react";
import { Link } from "react-router-dom";
import { rows } from "../../api/client";
import { api, useAction, useGet } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Empty, PageHead, Spinner } from "../../components/ui";
import CourseForm from "../tutor/CourseForm";

export default function Catalog() {
  const { user } = useAuth();
  const [search, setSearch] = useState("");
  const [mine, setMine] = useState(false);
  const [creating, setCreating] = useState(false);
  const q = useDeferredValue(search);
  const { data, isLoading } = useGet(["courses", q, mine], "/courses/", { search: q || undefined, mine: mine || undefined, page_size: 100 });
  const enroll = useAction((id) => api.post(`/courses/${id}/enroll/`), {
    invalidate: ["courses", "dashboard-student"], success: "Enrolled. The course materials are now open to you.",
  });
  const courses = rows(data);
  const canCreate = user.role !== "STUDENT";

  return (
    <>
      <PageHead
        title={user.role === "STUDENT" ? "Course catalogue" : "Courses"}
        intro={user.role === "STUDENT" ? "Enroll in a course to open its materials and assignments." : null}
        actions={canCreate && <button className="btn" onClick={() => setCreating(true)}>New course</button>}
      />
      <div className="row" style={{ marginBottom: 24 }}>
        <input className="input" style={{ maxWidth: 360 }} type="search" placeholder="Search by title, topic or tutor"
          aria-label="Search courses" value={search} onChange={(e) => setSearch(e.target.value)} />
        {user.role !== "ADMIN" && (
          <label className="check">
            <input type="checkbox" checked={mine} onChange={(e) => setMine(e.target.checked)} />
            {user.role === "TUTOR" ? "Only courses I teach" : "Only my courses"}
          </label>
        )}
      </div>

      {isLoading ? <Spinner /> : courses.length ? (
        <div className="grid-cards">
          {courses.map((c) => (
            <article key={c.id} className="course-card">
              <div className="spread">
                <span className="faint">{c.category || "General"}</span>
                {!c.is_published && <Badge kind="warn">Draft</Badge>}
                {c.is_enrolled && <Badge kind="ok">Enrolled</Badge>}
              </div>
              <h3><Link to={`/courses/${c.id}`}>{c.title}</Link></h3>
              <p className="desc">{c.description}</p>
              <div className="foot spread">
                <span className="faint">
                  {c.tutor.full_name} · {c.seats_left > 0 ? `${c.seats_left} of ${c.enrollment_capacity} seats left` : "Full"}
                </span>
                {user.role === "STUDENT" && !c.is_enrolled && (
                  <button className="btn small" disabled={!c.seats_left || enroll.isPending} onClick={() => enroll.mutate(c.id)}>
                    {c.seats_left ? "Enroll" : "Full"}
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <Empty>{search ? `No course matches “${search}”.` : "No courses published yet."}</Empty>
      )}
      {creating && <CourseForm onClose={() => setCreating(false)} />}
    </>
  );
}
