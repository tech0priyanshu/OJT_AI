from django import forms
from .models import Paper


class PaperUploadForm(forms.ModelForm):
    """Form for uploading a research paper (file or URL)."""

    class Meta:
        model = Paper
        fields = ['title', 'file', 'source_url']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Paper title (auto-detected if left blank)',
                'id': 'id_title',
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-file',
                'accept': '.pdf,.docx,.txt',
                'id': 'id_file',
            }),
            'source_url': forms.URLInput(attrs={
                'class': 'form-input',
                'placeholder': 'https://arxiv.org/abs/...',
                'id': 'id_source_url',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].required = False
        self.fields['file'].required = False
        self.fields['source_url'].required = False

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get('file')
        source_url = cleaned_data.get('source_url')

        if not file and not source_url:
            raise forms.ValidationError('Please upload a file or provide a URL.')

        if file:
            ext = file.name.rsplit('.', 1)[-1].lower()
            if ext not in ['pdf', 'docx', 'txt']:
                raise forms.ValidationError('Supported formats: PDF, DOCX, TXT')

        return cleaned_data


class SummarizeForm(forms.Form):
    """Form to request a summary generation."""

    SUMMARY_TYPES = [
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

    summary_type = forms.ChoiceField(
        choices=SUMMARY_TYPES,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'id_summary_type',
        })
    )
    focus_area = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'e.g., Methodology, Results, Key Findings...',
            'id': 'id_focus_area',
        })
    )
    length_preference = forms.ChoiceField(
        choices=LENGTH_CHOICES,
        initial='medium',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'id_length_preference',
        })
    )


class QuestionForm(forms.Form):
    """Form to ask a question about a paper."""

    question = forms.CharField(
        max_length=2000,
        widget=forms.Textarea(attrs={
            'class': 'form-input chat-input',
            'placeholder': 'Ask a question about this paper...',
            'rows': 2,
            'id': 'id_question',
        })
    )
