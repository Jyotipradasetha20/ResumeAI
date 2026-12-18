
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from pypdf import PdfReader
from docx import Document

from ml_engine import analyze_resume
from .models import ResumeAnalysis


# Homepage
def home(request):
    return render(request, 'analyzer/home.html')


# Extract text from PDF
def extract_pdf_text(uploaded_file):
    pdf = PdfReader(uploaded_file)
    text = ""

    for page in pdf.pages:
        text += page.extract_text() or ""

    return text


# Extract text from DOCX
def extract_docx_text(uploaded_file):
    document = Document(uploaded_file)
    text_parts = []

    for paragraph in document.paragraphs:
        text_parts.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                text_parts.append(cell.text)

    return "\n".join(text_parts)


# Resume Analysis
@login_required(login_url='login')
def analyze_resume_view(request):

    if request.method != 'POST':
        return redirect('home')

    uploaded_file = request.FILES.get('resume')

    if not uploaded_file:
        messages.error(request, 'Please select a resume file.')
        return redirect('home')

    # File size validation
    if uploaded_file.size > 5 * 1024 * 1024:
        messages.error(request, 'File size must not exceed 5 MB.')
        return redirect('home')

    # File extension validation
    file_name = uploaded_file.name.lower()

    try:
        if file_name.endswith('.pdf'):
            resume_text = extract_pdf_text(uploaded_file)

        elif file_name.endswith('.docx'):
            resume_text = extract_docx_text(uploaded_file)

        else:
            messages.error(
                request,
                'Only PDF and DOCX files are supported.'
            )
            return redirect('home')

        # Check extracted text
        if not resume_text.strip():
            messages.error(
                request,
                'No readable text found in the resume.'
            )
            return redirect('home')

        # Run ML analysis
        result = analyze_resume(resume_text, top_n=5)

        # Save analysis in database
        ResumeAnalysis.objects.create(
            user=request.user,
            uploaded_filename=uploaded_file.name,
            predicted_category=result['predicted_category'],
            resume_skills=result['resume_skills'],
            recommendations=result['recommendations']
        )

        # Display results
        return render(
            request,
            'analyzer/results.html',
            {
                'result': result,
                'file_name': uploaded_file.name
            }
        )

    except Exception as e:
        messages.error(
            request,
            f'Unable to analyze this resume. Details: {str(e)}'
        )
        return redirect('home')


# User Registration
def register_view(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if not all([username, email, password, confirm_password]):
            return render(request, 'registration/register.html', {
                'error': 'Please fill in all fields.'
            })

        if password != confirm_password:
            return render(request, 'registration/register.html', {
                'error': 'Passwords do not match.'
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'registration/register.html', {
                'error': 'Username already exists.'
            })

        if User.objects.filter(email=email).exists():
            return render(request, 'registration/register.html', {
                'error': 'Email already registered.'
            })

        if len(password) < 8:
            return render(request, 'registration/register.html', {
                'error': 'Password must contain at least 8 characters.'
            })

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        login(request, user)
        return redirect('dashboard')

    return render(request, 'registration/register.html')


# User Login
def login_view(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')

        return render(request, 'registration/login.html', {
            'error': 'Invalid username or password.'
        })

    return render(request, 'registration/login.html')


# User Logout
@login_required
def logout_view(request):

    if request.method == 'POST':
        logout(request)
        return redirect('home')

    return redirect('dashboard')


# User Dashboard
@login_required
def dashboard_view(request):
    return render(request, 'analyzer/dashboard.html')


# Resume Analysis History
@login_required(login_url='login')
def history_view(request):

    analyses = ResumeAnalysis.objects.filter(user=request.user)

    return render(
        request,
        'analyzer/history.html',
        {'analyses': analyses}
    )
