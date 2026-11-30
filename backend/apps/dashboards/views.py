from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdmin, IsStudent, IsTutor

from . import selectors


class StudentDashboardView(APIView):
    permission_classes = (IsStudent,)

    def get(self, request):
        return Response(selectors.student_dashboard(request.user))


class TutorDashboardView(APIView):
    permission_classes = (IsTutor,)

    def get(self, request):
        return Response(selectors.tutor_dashboard(request.user))


class AdminDashboardView(APIView):
    permission_classes = (IsAdmin,)

    def get(self, request):
        return Response(selectors.admin_dashboard())
