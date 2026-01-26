"""
URL Configuration for interview app
"""

from django.urls import path
from . import views, api_views

urlpatterns = [
    # Template views
    path('', views.landing_page, name='landing'),
    path('setup/', views.setup_page, name='setup'),
    path('interview/', views.interview_page, name='interview'),
    path('results/', views.results_page, name='results'),
    
    # API endpoints
    path('api/interview/start/', api_views.start_interview, name='api_start_interview'),
    path('api/interview/next-question/', api_views.next_question, name='api_next_question'),
    path('api/interview/submit-answer/', api_views.submit_answer, name='api_submit_answer'),
    path('api/interview/complete/', api_views.complete_interview, name='api_complete_interview'),
    path('api/interview/help/', api_views.get_help, name='api_get_help'),
    path('api/interview/session/<int:session_id>/', api_views.get_session, name='api_get_session'),
]
