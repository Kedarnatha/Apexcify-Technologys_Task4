from rest_framework import serializers
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone
from .models import Employer, Candidate, Job, Application, EMPLOYMENT_TYPES, APPLICATION_STATUS

# ---- Profiles ----
class EmployerSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Employer
        fields = ['id', 'user_id', 'company_name', 'website', 'bio']

class CandidateSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    resume = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = Candidate
        fields = ['id', 'user_id', 'full_name', 'location', 'skills', 'resume']

# ---- Jobs ----
class JobSerializer(serializers.ModelSerializer):
    employer_company = serializers.ReadOnlyField(source='employer.company_name')

    class Meta:
        model = Job
        fields = [
            'id','employer','employer_company','title','description','location','is_remote',
            'employment_type','salary_min','salary_max','tags','status','created_at'
        ]
        read_only_fields = ['status','created_at','employer']

class JobCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = ['title','description','location','is_remote','employment_type','salary_min','salary_max','tags']

# ---- Applications ----
class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.ReadOnlyField(source='job.title')
    candidate_name = serializers.ReadOnlyField(source='candidate.full_name')

    class Meta:
        model = Application
        fields = ['id','job','job_title','candidate','candidate_name','cover_letter','resume','status','created_at','updated_at']
        read_only_fields = ['status','created_at','updated_at','candidate','job']
