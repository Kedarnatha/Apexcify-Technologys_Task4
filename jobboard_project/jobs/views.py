from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Q, Count
from django.utils import timezone

from .models import Employer, Candidate, Job, Application, APPLICATION_STATUS
from .serializers import (
    EmployerSerializer, CandidateSerializer, JobSerializer, JobCreateSerializer, ApplicationSerializer
)
from .permissions import IsEmployer, IsCandidate, IsJobOwnerOrReadOnly

# ---------- Profile endpoints ----------
class MeEmployerProfile(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not hasattr(request.user, 'employer_profile'):
            return Response({"detail":"No employer profile. Use PUT to create."}, status=404)
        return Response(EmployerSerializer(request.user.employer_profile).data)

    def put(self, request):
        profile = getattr(request.user, 'employer_profile', None)
        if profile:
            ser = EmployerSerializer(profile, data=request.data, partial=True)
        else:
            ser = EmployerSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save(user=request.user) if not profile else ser.save()
        return Response(EmployerSerializer(obj).data, status=201 if not profile else 200)

class MeCandidateProfile(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]  # support resume upload here

    def get(self, request):
        if not hasattr(request.user, 'candidate_profile'):
            return Response({"detail":"No candidate profile. Use PUT to create."}, status=404)
        return Response(CandidateSerializer(request.user.candidate_profile).data)

    def put(self, request):
        profile = getattr(request.user, 'candidate_profile', None)
        if profile:
            ser = CandidateSerializer(profile, data=request.data, partial=True)
        else:
            ser = CandidateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save(user=request.user) if not profile else ser.save()
        return Response(CandidateSerializer(obj).data, status=201 if not profile else 200)

# ---------- Jobs ----------
class JobListCreateView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        # Filters: ?q=&location=&remote=true/false&min_salary=&type=&employer_id=&posted_after=YYYY-MM-DD
        qs = Job.objects.filter(status='OPEN').order_by('-created_at')
        q = request.query_params.get('q')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(tags__icontains=q))
        loc = request.query_params.get('location')
        if loc:
            qs = qs.filter(location__icontains=loc)
        remote = request.query_params.get('remote')
        if remote in ['true', 'false']:
            qs = qs.filter(is_remote=(remote == 'true'))
        min_salary = request.query_params.get('min_salary')
        if min_salary:
            qs = qs.filter(salary_max__gte=min_salary)
        emp_type = request.query_params.get('type')
        if emp_type:
            qs = qs.filter(employment_type=emp_type)
        employer_id = request.query_params.get('employer_id')
        if employer_id:
            qs = qs.filter(employer_id=employer_id)
        posted_after = request.query_params.get('posted_after')
        if posted_after:
            qs = qs.filter(created_at__date__gte=posted_after)

        page = self.paginate_queryset(qs, request)
        ser = JobSerializer(page, many=True)
        return self.get_paginated_response(ser.data)

    # Helpers to use DRF pagination in APIView
    from rest_framework.pagination import PageNumberPagination
    class _Paginator(PageNumberPagination):
        page_size_query_param = 'page_size'
    paginator = _Paginator()
    def paginate_queryset(self, queryset, request):
        return self.paginator.paginate_queryset(queryset, request, view=self)
    def get_paginated_response(self, data):
        return self.paginator.get_paginated_response(data)

    def post(self, request):
        # Only employers can post
        if not (request.user.is_authenticated and hasattr(request.user, 'employer_profile')):
            return Response({"detail":"Only employers can post jobs."}, status=403)
        ser = JobCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        job = Job.objects.create(employer=request.user.employer_profile, **ser.validated_data)
        return Response(JobSerializer(job).data, status=201)

class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [IsJobOwnerOrReadOnly]

    def perform_update(self, serializer):
        # only employer owner can update (enforced by permission)
        serializer.save()

# open/close job
class JobStatusView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        if job.employer != request.user.employer_profile:
            return Response({"detail":"Not your job."}, status=403)
        new_status = request.data.get('status')
        if new_status not in ['OPEN','CLOSED']:
            return Response({"detail":"status must be OPEN or CLOSED"}, status=400)
        job.status = new_status
        job.save(update_fields=['status'])
        return Response(JobSerializer(job).data)

# ---------- Apply ----------
class ApplyJobView(APIView):
    permission_classes = [IsCandidate]
    parser_classes = [MultiPartParser, FormParser]  # to allow resume upload here too

    def post(self, request, pk):
        job = get_object_or_404(Job, pk=pk, status='OPEN')
        candidate = request.user.candidate_profile
        # Prevent duplicates (unique_together also protects)
        if Application.objects.filter(job=job, candidate=candidate).exists():
            return Response({"detail":"You already applied to this job."}, status=400)
        cover_letter = request.data.get('cover_letter', '')
        resume_file = request.data.get('resume')  # optional; if not provided we use candidate.resume
        app = Application(job=job, candidate=candidate, cover_letter=cover_letter)
        if resume_file:
            app.resume = resume_file
        elif candidate.resume:
            # copy? simplest: reference candidate.resume (OK for dev)
            app.resume = candidate.resume
        app.save()

        # notify employer via email (console backend in dev)
        send_mail(
            subject=f"New application for '{job.title}'",
            message=f"{candidate.full_name} applied to {job.title}.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[job.employer.user.email] if job.employer.user.email else [],
            fail_silently=True
        )
        return Response(ApplicationSerializer(app).data, status=201)

# ---------- Application tracking ----------
class CandidateApplicationsView(generics.ListAPIView):
    permission_classes = [IsCandidate]
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        return Application.objects.filter(candidate=self.request.user.candidate_profile) \
            .select_related('job','candidate').order_by('-created_at')

class EmployerApplicationsView(generics.ListAPIView):
    permission_classes = [IsEmployer]
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        # All applications to jobs owned by this employer
        return Application.objects.filter(job__employer=self.request.user.employer_profile) \
            .select_related('job','candidate').order_by('-created_at')

class ApplicationStatusUpdateView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        app = get_object_or_404(Application, pk=pk)
        if app.job.employer != request.user.employer_profile:
            return Response({"detail":"Not your job application."}, status=403)
        new_status = request.data.get('status')
        if new_status not in dict(APPLICATION_STATUS):
            return Response({"detail":"Invalid status."}, status=400)
        app.status = new_status
        app.save(update_fields=['status','updated_at'])
        return Response(ApplicationSerializer(app).data)

# ---------- Reports (optional) ----------
class JobApplicationStatsView(APIView):
    permission_classes = [IsEmployer]
    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk, employer=request.user.employer_profile)
        counts = job.applications.values('status').annotate(total=models.Count('id'))
        totals = {row['status']: row['total'] for row in counts}
        totals['_all'] = job.applications.count()
        return Response({"job": job.id, "title": job.title, "counts": totals})
