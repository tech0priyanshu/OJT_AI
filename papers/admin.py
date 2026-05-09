from django.contrib import admin
from .models import Paper, Summary, QAInteraction


@admin.register(Paper)
class PaperAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'file_type', 'page_count', 'uploaded_at']
    list_filter = ['file_type', 'uploaded_at']
    search_fields = ['title', 'authors']
    readonly_fields = ['id', 'uploaded_at', 'updated_at']


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
    list_display = ['paper', 'summary_type', 'length_preference', 'created_at']
    list_filter = ['summary_type', 'length_preference']
    readonly_fields = ['id', 'created_at']


@admin.register(QAInteraction)
class QAInteractionAdmin(admin.ModelAdmin):
    list_display = ['paper', 'question_preview', 'created_at']
    readonly_fields = ['id', 'created_at']

    def question_preview(self, obj):
        return obj.question[:80] + '...' if len(obj.question) > 80 else obj.question
    question_preview.short_description = 'Question'
