from django.urls import path

from .views import AdminDashboardView, StudentDashboardView, TutorDashboardView

urlpatterns = [
    path("student/", StudentDashboardView.as_view(), name="dashboard-student"),
    path("tutor/", TutorDashboardView.as_view(), name="dashboard-tutor"),
    path("admin/", AdminDashboardView.as_view(), name="dashboard-admin"),
]
