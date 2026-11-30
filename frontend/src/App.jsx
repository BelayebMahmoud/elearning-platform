import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { HOME_BY_ROLE, useAuth } from "./auth/AuthContext";
import RequireRole from "./auth/RequireRole";
import Layout from "./components/Layout";
import { Spinner } from "./components/ui";
import Login from "./pages/shared/Login";
import Register from "./pages/shared/Register";

const StudentDashboard = lazy(() => import("./pages/student/StudentDashboard"));
const Grades = lazy(() => import("./pages/student/Grades"));
const History = lazy(() => import("./pages/student/History"));
const MaterialViewer = lazy(() => import("./pages/student/MaterialViewer"));
const AssignmentPage = lazy(() => import("./pages/student/AssignmentPage"));
const TutorDashboard = lazy(() => import("./pages/tutor/TutorDashboard"));
const Grading = lazy(() => import("./pages/tutor/Grading"));
const CallRoom = lazy(() => import("./pages/shared/CallRoom"));
const AdminDashboard = lazy(() => import("./pages/admin/AdminDashboard"));
const Users = lazy(() => import("./pages/admin/Users"));
const Activity = lazy(() => import("./pages/admin/Activity"));
const AdminTickets = lazy(() => import("./pages/admin/AdminTickets"));
const Catalog = lazy(() => import("./pages/shared/Catalog"));
const CourseDetail = lazy(() => import("./pages/shared/CourseDetail"));
const Support = lazy(() => import("./pages/shared/Support"));
const Profile = lazy(() => import("./pages/shared/Profile"));

function Home() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner full />;
  return <Navigate to={user ? HOME_BY_ROLE[user.role] : "/login"} replace />;
}

export default function App() {
  return (
    <Suspense fallback={<Spinner full />}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route element={<RequireRole />}>
          <Route element={<Layout />}>
            <Route path="/courses" element={<Catalog />} />
            <Route path="/courses/:courseId" element={<CourseDetail />} />
            <Route path="/calls/:callId" element={<CallRoom />} />
            <Route path="/support" element={<Support />} />
            <Route path="/profile" element={<Profile />} />

            <Route element={<RequireRole roles={["STUDENT"]} />}>
              <Route path="/student" element={<StudentDashboard />} />
              <Route path="/student/grades" element={<Grades />} />
              <Route path="/student/history" element={<History />} />
              <Route path="/materials/:materialId" element={<MaterialViewer />} />
              <Route path="/assignments/:assignmentId" element={<AssignmentPage />} />
            </Route>

            <Route element={<RequireRole roles={["TUTOR"]} />}>
              <Route path="/tutor" element={<TutorDashboard />} />
            </Route>
            <Route element={<RequireRole roles={["TUTOR", "ADMIN"]} />}>
              <Route path="/tutor/grading" element={<Grading />} />
            </Route>

            <Route element={<RequireRole roles={["ADMIN"]} />}>
              <Route path="/admin" element={<AdminDashboard />} />
              <Route path="/admin/users" element={<Users />} />
              <Route path="/admin/activity" element={<Activity />} />
              <Route path="/admin/tickets" element={<AdminTickets />} />
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<Home />} />
      </Routes>
    </Suspense>
  );
}
