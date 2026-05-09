"""
Service layer for text extraction and Gemini AI integration.
Handles PDF/DOCX/TXT parsing, URL scraping, summarization, and Q&A.
"""
import io
import google.generativeai as genai
import pdfplumber
from docx import Document
import requests
from bs4 import BeautifulSoup
from django.conf import settings

# Configure Gemini on module load
genai.configure(api_key=settings.GEMINI_API_KEY)

# ---------------------------------------------------------------------------
# Text Extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(file):
    """Extract text from a PDF file using pdfplumber."""
    # Ensure we read from the start and get raw bytes
    file.seek(0)
    file_bytes = file.read()
    pdf_stream = io.BytesIO(file_bytes)

    text = ''
    page_count = 0
    with pdfplumber.open(pdf_stream) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + '\n'
    return text.strip(), page_count


def extract_text_from_docx(file):
    """Extract text from a DOCX file."""
    doc = Document(file)
    text = '\n'.join([para.text for para in doc.paragraphs if para.text.strip()])
    page_estimate = max(1, len(text) // 3000)
    return text.strip(), page_estimate


def extract_text_from_txt(file):
    """Extract text from a plain text file."""
    content = file.read()
    if isinstance(content, bytes):
        content = content.decode('utf-8', errors='ignore')
    page_estimate = max(1, len(content) // 3000)
    return content.strip(), page_estimate


def extract_text_from_url(url):
    """Extract text from a URL."""
    response = requests.get(url, timeout=30, headers={
        'User-Agent': 'Mozilla/5.0 (Research Paper Summarizer)'
    })
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    # Remove non-content elements
    for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
        tag.decompose()

    text = soup.get_text(separator='\n', strip=True)
    return text.strip(), 1


def extract_text(file=None, file_type=None, url=None):
    """Route to the correct extraction method based on file type."""
    if file_type == 'url' and url:
        return extract_text_from_url(url)
    elif file_type == 'pdf':
        return extract_text_from_pdf(file)
    elif file_type == 'docx':
        return extract_text_from_docx(file)
    elif file_type == 'txt':
        return extract_text_from_txt(file)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


# ---------------------------------------------------------------------------
# Gemini AI — Summarization
# ---------------------------------------------------------------------------

def _get_summary_prompt(text, summary_type, focus_area='', length='medium'):
    """Build the prompt for the requested summary style."""
    length_map = {
        'brief': 'Keep the summary concise — around 3-5 sentences.',
        'medium': 'Provide a moderate-length summary — around 2-3 paragraphs.',
        'detailed': 'Provide a comprehensive, thorough summary covering all key aspects.',
    }
    length_instruction = length_map.get(length, length_map['medium'])

    # Truncate to stay within token limits
    paper_text = text[:15000]

    prompts = {
        'quick': f"""You are an expert research paper analyst. Provide a **Quick Overview** of the following research paper.

Instructions:
- Highlight the paper's main contribution and novelty
- Describe the core method / approach in one sentence
- State the key result or finding
- Mention the significance / impact
- {length_instruction}
- Use markdown formatting (headings, bullet points, bold)

Research Paper Text:
{paper_text}

Provide the Quick Overview:""",

        'detailed': f"""You are an expert research paper analyst. Provide a **Detailed Technical Breakdown** of the following research paper.

Instructions:
- Structure with clear headings: Introduction, Literature Context, Methodology, Results, Discussion, Limitations, Future Work
- Cover algorithms, datasets, and experimental setup in detail
- Include specific quantitative results where available
- Highlight key contributions and novelty
- {length_instruction}
- Use markdown formatting

Research Paper Text:
{paper_text}

Provide the Detailed Technical Breakdown:""",

        'layperson': f"""You are a science communicator who explains complex research in simple terms. Provide a **Layperson-Friendly Explanation** of the following research paper.

Instructions:
- Use simple, everyday language — avoid jargon
- Use analogies and real-world examples to explain concepts
- Focus on: What problem does this solve? How did they solve it? Why does it matter?
- Make it engaging and accessible to someone with no technical background
- {length_instruction}
- Use markdown formatting

Research Paper Text:
{paper_text}

Provide the Layperson-Friendly Explanation:""",

        'focused': f"""You are an expert research paper analyst. Provide a **Focus-Specific Summary** of the following research paper, concentrating on: **{focus_area or 'key findings'}**.

Instructions:
- Focus primarily on: {focus_area or 'key findings'}
- Provide depth and detail on this specific aspect
- Include relevant context from other sections as needed
- {length_instruction}
- Use markdown formatting

Research Paper Text:
{paper_text}

Provide the Focus-Specific Summary on "{focus_area or 'key findings'}":""",
    }

    return prompts.get(summary_type, prompts['quick'])


def generate_summary(text, summary_type='quick', focus_area='', length='medium'):
    """Generate a summary using Google Gemini API."""
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = _get_summary_prompt(text, summary_type, focus_area, length)
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"**Error generating summary:** {str(e)}"


# ---------------------------------------------------------------------------
# Gemini AI — Question Answering
# ---------------------------------------------------------------------------

def answer_question(text, question):
    """Answer a question about the paper using Gemini, grounded in the text."""
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = f"""You are an expert research paper analyst. Answer the following question based **strictly** on the provided research paper text.

Rules:
- Only use information present in the paper text below
- If the answer cannot be found in the paper, clearly state that
- Provide specific references to sections or findings from the paper
- Be accurate, detailed, and well-structured
- Use markdown formatting (bold, bullets, headings where appropriate)

Research Paper Text:
{text[:15000]}

Question: {question}

Answer:"""
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"**Error generating answer:** {str(e)}"


# ---------------------------------------------------------------------------
# Gemini AI — Metadata Extraction
# ---------------------------------------------------------------------------

def extract_metadata(text):
    """Attempt to extract title and authors from paper text via Gemini."""
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = f"""Extract the title and authors from this research paper text.
Return ONLY in this exact format (no extra text):
TITLE: <paper title>
AUTHORS: <comma-separated author names>

If you cannot determine them, use:
TITLE: Untitled Paper
AUTHORS: Unknown

Paper text (first 3000 chars):
{text[:3000]}"""
        response = model.generate_content(prompt)
        result = response.text.strip()

        title = 'Untitled Paper'
        authors = 'Unknown'

        for line in result.split('\n'):
            if line.strip().upper().startswith('TITLE:'):
                title = line.split(':', 1)[1].strip()
            elif line.strip().upper().startswith('AUTHORS:'):
                authors = line.split(':', 1)[1].strip()

        return title, authors
    except Exception:
        return 'Untitled Paper', 'Unknown'
