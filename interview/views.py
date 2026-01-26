"""
Template views for the interview application
"""

from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from .models import InterviewSession


def landing_page(request):
    """Landing page view"""
    return render(request, 'interview/landing.html')


def setup_page(request):
    """Interview setup page"""
    return render(request, 'interview/setup.html')


def interview_page(request):
    """Main interview interface"""
    session_id = request.session.get('interview_session_id')
    if not session_id:
        return redirect('setup')
    
    try:
        session = InterviewSession.objects.get(id=session_id)
        context = {
            'session': session,
            'interview_type': session.interview_type
        }
        return render(request, 'interview/interview.html', context)
    except InterviewSession.DoesNotExist:
        return redirect('setup')


def results_page(request):
    """Results and feedback page"""
    feedback_report = request.session.get('feedback_report')
    qa_history = request.session.get('qa_history', [])
    
    if not feedback_report:
        return redirect('landing')
    
    context = {
        'feedback_report': feedback_report,
        'qa_history': qa_history
    }
    return render(request, 'interview/results.html', context)
