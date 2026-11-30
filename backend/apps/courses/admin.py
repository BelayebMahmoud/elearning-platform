from django.contrib import admin

from .models import Assignment, Course, Enrollment, Grade, Material, Submission


class MaterialInline(admin.TabularInline):
    model = Material
    extra = 0


class AssignmentInline(admin.TabularInline):
    model = Assignment
    extra = 0


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "tutor", "enrollment_capacity", "is_published", "created_at")
    list_filter = ("is_published", "category")
    search_fields = ("title", "description", "tutor__username")
    inlines = (MaterialInline, AssignmentInline)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "enrolled_at")
    list_filter = ("course",)


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "document_type", "uploaded_at")
    list_filter = ("document_type", "course")


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "due_date", "max_score")
    list_filter = ("course",)


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("student", "assignment", "submitted_at")
    list_filter = ("assignment__course",)


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("student", "assignment", "grade", "graded_by", "graded_at")
    list_filter = ("assignment__course",)
