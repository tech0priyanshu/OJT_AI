import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse

from .models import Paper, Summary, QAInteraction
from .forms import PaperUploadForm, SummarizeForm, QuestionForm
from .services import extract_text, generate_summary, answer_question, extract_metadata


@login_required
def dashboard(request):
    """Dashboard — lists all uploaded papers with stats."""
    papers = Paper.objects.filter(user=request.user)
    context = {
        'papers': papers,
        'total_papers': papers.count(),
        'total_summaries': Summary.objects.filter(paper__user=request.user).count(),
        'total_questions': QAInteraction.objects.filter(paper__user=request.user).count(),
    }
    return render(request, 'papers/dashboard.html', context)


@login_required
def upload_paper(request):
    """Handle paper upload (file or URL)."""
    if request.method == 'POST':
        form = PaperUploadForm(request.POST, request.FILES)
        if form.is_valid():
            paper = form.save(commit=False)
            paper.user = request.user

            # Determine file type
            if paper.source_url:
                paper.file_type = 'url'
            elif paper.file:
                ext = os.path.splitext(paper.file.name)[1].lower()
                type_map = {'.pdf': 'pdf', '.docx': 'docx', '.txt': 'txt'}
                paper.file_type = type_map.get(ext, 'txt')

            paper.save()

            # Extract text from the paper
            try:
                if paper.file_type == 'url':
                    text, pages = extract_text(url=paper.source_url, file_type='url')
                else:
                    text, pages = extract_text(file=paper.file, file_type=paper.file_type)

                paper.extracted_text = text
                paper.page_count = pages

                # Auto-detect title and authors if not provided
                if not paper.title or paper.title == 'Untitled Paper':
                    title, authors = extract_metadata(text)
                    paper.title = title
                    paper.authors = authors

                paper.save()
                messages.success(request, f'Paper "{paper.title}" uploaded and processed successfully!')
                return redirect('paper_detail', paper_id=paper.id)

            except Exception as e:
                messages.error(request, f'Error processing paper: {str(e)}')
                paper.delete()
                return redirect('upload')
    else:
        form = PaperUploadForm()

    return render(request, 'papers/upload.html', {'form': form})


@login_required
def paper_detail(request, paper_id):
    """Paper detail — view info, summaries, and generate new summaries."""
    paper = get_object_or_404(Paper, id=paper_id, user=request.user)
    summaries = paper.summaries.all()
    summarize_form = SummarizeForm()

    if request.method == 'POST':
        summarize_form = SummarizeForm(request.POST)
        if summarize_form.is_valid():
            summary_type = summarize_form.cleaned_data['summary_type']
            focus_area = summarize_form.cleaned_data.get('focus_area', '')
            length = summarize_form.cleaned_data.get('length_preference', 'medium')

            content = generate_summary(
                paper.extracted_text,
                summary_type=summary_type,
                focus_area=focus_area,
                length=length
            )

            Summary.objects.create(
                paper=paper,
                summary_type=summary_type,
                focus_area=focus_area,
                content=content,
                length_preference=length,
            )
            messages.success(request, 'Summary generated successfully!')
            return redirect('paper_detail', paper_id=paper.id)

    context = {
        'paper': paper,
        'summaries': summaries,
        'summarize_form': summarize_form,
    }
    return render(request, 'papers/detail.html', context)


@login_required
def paper_qa(request, paper_id):
    """Q&A chat interface for a specific paper."""
    paper = get_object_or_404(Paper, id=paper_id, user=request.user)
    qa_history = paper.qa_interactions.all()
    form = QuestionForm()

    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.cleaned_data['question']
            answer_text = answer_question(paper.extracted_text, question)

            qa = QAInteraction.objects.create(
                paper=paper,
                question=question,
                answer=answer_text,
            )

            # Return JSON for AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'success',
                    'question': question,
                    'answer': answer_text,
                    'created_at': qa.created_at.strftime('%b %d, %Y %I:%M %p'),
                })

            return redirect('paper_qa', paper_id=paper.id)

    context = {
        'paper': paper,
        'qa_history': qa_history,
        'form': form,
    }
    return render(request, 'papers/qa.html', context)


@login_required
def delete_paper(request, paper_id):
    """Delete a paper and all associated data."""
    paper = get_object_or_404(Paper, id=paper_id, user=request.user)
    if request.method == 'POST':
        title = paper.title
        paper.delete()
        messages.success(request, f'Paper "{title}" deleted successfully!')
    return redirect('dashboard')
