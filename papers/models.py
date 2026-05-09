import uuid
from django.db import models
from django.conf import settings


class Paper(models.Model):
    """Stores uploaded research paper data and extracted text."""

    FILE_TYPE_CHOICES = [
        ('pdf', 'PDF'),
        ('docx', 'DOCX'),
        ('txt', 'TXT'),
        ('url', 'URL'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='papers'
    )
    title = models.CharField(max_length=500, default='Untitled Paper')
    authors = models.TextField(blank=True, default='')
    file = models.FileField(upload_to='papers/', blank=True, null=True)
    source_url = models.URLField(max_length=2000, blank=True, null=True)
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES, default='pdf')
    extracted_text = models.TextField(blank=True, default='')
    page_count = models.IntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title

    @property
    def summary_count(self):
        return self.summaries.count()

    @property
    def qa_count(self):
        return self.qa_interactions.count()

    @property
    def text_preview(self):
        """Return first 500 chars of extracted text."""
        return self.extracted_text[:500] + '...' if len(self.extracted_text) > 500 else self.extracted_text


class Summary(models.Model):
    """Stores AI-generated summaries linked to a paper."""

    SUMMARY_TYPE_CHOICES = [
        ('quick', 'Quick Overview'),
        ('detailed', 'Detailed Technical'),
        ('layperson', 'Layperson-Friendly'),
        ('focused', 'Focus-Specific'),
    ]

    LENGTH_CHOICES = [
        ('brief', 'Brief'),
        ('medium', 'Medium'),
        ('detailed', 'Detailed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    paper = models.ForeignKey(Paper, on_delete=models.CASCADE, related_name='summaries')
    summary_type = models.CharField(max_length=20, choices=SUMMARY_TYPE_CHOICES)
    focus_area = models.CharField(max_length=200, blank=True, default='')
    content = models.TextField()
    length_preference = models.CharField(max_length=20, choices=LENGTH_CHOICES, default='medium')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'summaries'

    def __str__(self):
        return f"{self.get_summary_type_display()} — {self.paper.title[:50]}"


class QAInteraction(models.Model):
    """Stores question-answer pairs for a paper."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    paper = models.ForeignKey(Paper, on_delete=models.CASCADE, related_name='qa_interactions')
    question = models.TextField()
    answer = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Q: {self.question[:80]}"
