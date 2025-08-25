from django.urls import path
from .views import (
    MeEmployerProfile, MeCandidateProfile,
    JobListCreateView, JobDetailView, JobStatusView,
    ApplyJobView, CandidateApplicationsView, EmployerApplicationsView, ApplicationStatusUpdateView,
    JobApplicationStatsView
)

urlpatterns = [
    # Profiles
    path('me/employer', MeEmployerProfile.as_view(), name='me-employer'),
    path('me/candidate', MeCandidateProfile.as_view(), name='me-candidate'),

    # Jobs
    path('jobs', JobListCreateView.as_view(), name='job-list'),
    path('jobs/<int:pk>', JobDetailView.as_view(), name='job-detail'),
    path('jobs/<int:pk>/status', JobStatusView.as_view(), name='job-status'),

    # Apply
    path('jobs/<int:pk>/apply', ApplyJobView.as_view(), name='job-apply'),

    # Applications
    path('me/applications', CandidateApplicationsView.as_view(), name='candidate-applications'),
    path('employer/applications', EmployerApplicationsView.as_view(), name='employer-applications'),
    path('applications/<int:pk>/status', ApplicationStatusUpdateView.as_view(), name='application-status'),

    # Reports
    path('jobs/<int:pk>/stats', JobApplicationStatsView.as_view(), name='job-stats'),
]
