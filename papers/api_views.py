import os
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Paper, Summary, QAInteraction
from .serializers import (
    PaperSerializer, PaperDetailSerializer, PaperUploadSerializer,
    SummarySerializer, QAInteractionSerializer,
    SummarizeRequestSerializer, QuestionRequestSerializer,
)
from .services import extract_text, generate_summary, answer_question, extract_metadata


class PaperViewSet(viewsets.ModelViewSet):
    """
    REST API for managing research papers.
    Supports CRUD, summarization, and Q&A.
    """
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return Paper.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PaperDetailSerializer
        if self.action == 'create':
            return PaperUploadSerializer
        return PaperSerializer

    def perform_create(self, serializer):
        paper = serializer.save(user=self.request.user)

        # Determine file type
        if paper.source_url:
            paper.file_type = 'url'
        elif paper.file:
            ext = os.path.splitext(paper.file.name)[1].lower()
            type_map = {'.pdf': 'pdf', '.docx': 'docx', '.txt': 'txt'}
            paper.file_type = type_map.get(ext, 'txt')

        # Extract text
        try:
            if paper.file_type == 'url':
                text, pages = extract_text(url=paper.source_url, file_type='url')
            else:
                text, pages = extract_text(file=paper.file, file_type=paper.file_type)

            paper.extracted_text = text
            paper.page_count = pages

            if not paper.title or paper.title == 'Untitled Paper':
                title, authors = extract_metadata(text)
                paper.title = title
                paper.authors = authors

            paper.save()
        except Exception as e:
            paper.delete()
            raise Exception(f"Error processing paper: {str(e)}")

    # ---- Custom actions ----

    @action(detail=True, methods=['post'])
    def summarize(self, request, pk=None):
        """POST /api/v1/papers/{id}/summarize/ — generate a summary."""
        paper = self.get_object()
        serializer = SummarizeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        content = generate_summary(
            paper.extracted_text,
            summary_type=serializer.validated_data['summary_type'],
            focus_area=serializer.validated_data.get('focus_area', ''),
            length=serializer.validated_data.get('length_preference', 'medium'),
        )

        summary = Summary.objects.create(
            paper=paper,
            summary_type=serializer.validated_data['summary_type'],
            focus_area=serializer.validated_data.get('focus_area', ''),
            content=content,
            length_preference=serializer.validated_data.get('length_preference', 'medium'),
        )

        return Response(SummarySerializer(summary).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def summaries(self, request, pk=None):
        """GET /api/v1/papers/{id}/summaries/ — list all summaries."""
        paper = self.get_object()
        serializer = SummarySerializer(paper.summaries.all(), many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def ask(self, request, pk=None):
        """POST /api/v1/papers/{id}/ask/ — ask a question about the paper."""
        paper = self.get_object()
        serializer = QuestionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        answer_text = answer_question(
            paper.extracted_text,
            serializer.validated_data['question'],
        )

        qa = QAInteraction.objects.create(
            paper=paper,
            question=serializer.validated_data['question'],
            answer=answer_text,
        )

        return Response(QAInteractionSerializer(qa).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'], url_path='qa-history')
    def qa_history(self, request, pk=None):
        """GET /api/v1/papers/{id}/qa-history/ — full Q&A history."""
        paper = self.get_object()
        serializer = QAInteractionSerializer(paper.qa_interactions.all(), many=True)
        return Response(serializer.data)
