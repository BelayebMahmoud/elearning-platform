from rest_framework.routers import DefaultRouter

from .views import (
    AssignmentViewSet,
    CourseViewSet,
    EnrollmentViewSet,
    GradeViewSet,
    MaterialViewSet,
    SubmissionViewSet,
)

router = DefaultRouter()
router.register("courses", CourseViewSet, basename="courses")
router.register("enrollments", EnrollmentViewSet, basename="enrollments")
router.register("materials", MaterialViewSet, basename="materials")
router.register("assignments", AssignmentViewSet, basename="assignments")
router.register("submissions", SubmissionViewSet, basename="submissions")
router.register("grades", GradeViewSet, basename="grades")

urlpatterns = router.urls
