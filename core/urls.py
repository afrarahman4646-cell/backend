from django.urls import path
from .views import (
    RegisterView, LoginView, ProfileView, ResumeUploadView,
    JobListCreateView, JobDetailView, MatchListView, MatchForJobView, 
    AnalyticsDashboardView, InterviewPrepareView,
    JobApplyView, MyApplicationsView, WithdrawApplicationView
)
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('resumes/upload/', ResumeUploadView.as_view(), name='resume-upload'),
    path('jobs/', JobListCreateView.as_view(), name='job-list-create'),
    path('jobs/<int:pk>/', JobDetailView.as_view(), name='job-detail'),
    path('matches/all/', MatchListView.as_view(), name='match-all'),
    path('matches/for_job/', MatchForJobView.as_view(), name='match-for-job'),
    path('analytics/dashboard/', AnalyticsDashboardView.as_view(), name='analytics-dashboard'),
    path('interview/prepare/', InterviewPrepareView.as_view(), name='interview-prepare'),
    path('jobs/<int:job_id>/apply/', JobApplyView.as_view(), name='job-apply'),
    path('applications/', MyApplicationsView.as_view(), name='my-applications'),
    path('applications/<int:pk>/', WithdrawApplicationView.as_view(), name='withdraw-application'),
]
