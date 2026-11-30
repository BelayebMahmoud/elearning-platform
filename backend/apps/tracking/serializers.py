from rest_framework import serializers

from .models import InteractionHistory, ReadingState


class InteractionSerializer(serializers.ModelSerializer):
    student_username = serializers.CharField(source="student.username", read_only=True)
    material_title = serializers.CharField(source="material.title", read_only=True)
    document_type = serializers.CharField(source="material.document_type", read_only=True)
    course_id = serializers.IntegerField(source="material.course_id", read_only=True)
    course_title = serializers.CharField(source="material.course.title", read_only=True)

    class Meta:
        model = InteractionHistory
        fields = (
            "id",
            "student",
            "student_username",
            "material",
            "material_title",
            "document_type",
            "course_id",
            "course_title",
            "interaction_type",
            "interaction_date",
            "metadata",
        )


class ReadingStateSerializer(serializers.ModelSerializer):
    material_title = serializers.CharField(source="material.title", read_only=True)
    document_type = serializers.CharField(source="material.document_type", read_only=True)
    course_id = serializers.IntegerField(source="material.course_id", read_only=True)
    course_title = serializers.CharField(source="material.course.title", read_only=True)

    class Meta:
        model = ReadingState
        fields = (
            "id",
            "material",
            "material_title",
            "document_type",
            "course_id",
            "course_title",
            "progress",
            "position",
            "completed",
            "last_read_at",
        )


class TrackInputSerializer(serializers.Serializer):
    interaction_type = serializers.ChoiceField(choices=InteractionHistory.InteractionType.choices)
    metadata = serializers.DictField(required=False, default=dict)


class ProgressInputSerializer(serializers.Serializer):
    progress = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    position = serializers.DictField(required=False, default=dict)
