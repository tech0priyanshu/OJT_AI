from rest_framework import serializers
from .models import Paper, Summary, QAInteraction


class SummarySerializer(serializers.ModelSerializer):
    summary_type_display = serializers.CharField(
        source='get_summary_type_display', read_only=True
    )

    class Meta:
        model = Summary
        fields = [
            'id', 'summary_type', 'summary_type_display',
            'focus_area', 'content', 'length_preference', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class QAInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = QAInteraction
        fields = ['id', 'question', 'answer', 'created_at']
        read_only_fields = ['id', 'created_at']


class PaperSerializer(serializers.ModelSerializer):
    summary_count = serializers.IntegerField(read_only=True)
    qa_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Paper
        fields = [
            'id', 'title', 'authors', 'file_type',
            'page_count', 'summary_count', 'qa_count', 'uploaded_at',
        ]
        read_only_fields = ['id', 'uploaded_at']


class PaperDetailSerializer(serializers.ModelSerializer):
    summaries = SummarySerializer(many=True, read_only=True)
    qa_interactions = QAInteractionSerializer(many=True, read_only=True)
    summary_count = serializers.IntegerField(read_only=True)
    qa_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Paper
        fields = [
            'id', 'title', 'authors', 'file', 'source_url', 'file_type',
            'extracted_text', 'page_count', 'summary_count', 'qa_count',
            'summaries', 'qa_interactions', 'uploaded_at', 'updated_at',
        ]
        read_only_fields = ['id', 'uploaded_at', 'updated_at']


class PaperUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paper
        fields = ['id', 'title', 'file', 'source_url']
        read_only_fields = ['id']
        extra_kwargs = {
            'title': {'required': False, 'default': 'Untitled Paper'},
            'file': {'required': False},
            'source_url': {'required': False},
        }

    def validate(self, data):
        if not data.get('file') and not data.get('source_url'):
            raise serializers.ValidationError(
                "Either a file or source URL must be provided."
            )
        return data


class SummarizeRequestSerializer(serializers.Serializer):
    summary_type = serializers.ChoiceField(
        choices=['quick', 'detailed', 'layperson', 'focused']
    )
    focus_area = serializers.CharField(
        required=False, default='', allow_blank=True
    )
    length_preference = serializers.ChoiceField(
        choices=['brief', 'medium', 'detailed'], default='medium'
    )


class QuestionRequestSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=2000)
