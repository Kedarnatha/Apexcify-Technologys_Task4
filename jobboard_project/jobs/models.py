from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal

EMPLOYMENT_TYPES = (
    ('FULL_TIME', 'Full-time'),
    ('PART_TIME', 'Part-time'),
    ('CONTRACT',  'Contract'),
    ('INTERNSHIP','Internship'),
    ('FREELANCE', 'Freelance'),
)

JOB_STATUS = (('OPEN', 'Open'), ('CLOSED', 'Closed'))

APPLICATION_STATUS = (
    ('APPLIED', 'Applied'),
    ('REVIEWING', 'Reviewing'),
    ('INTERVIEW', 'Interview'),
    ('OFFERED', 'Offered'),
    ('REJECTED', 'Rejected'),
    ('WITHDRAWN','Withdrawn'),
)

class Employer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employer_profile')
    company_name = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    bio = models.TextField(blank=True)

    def __str__(self):
        return f"{self.company_name} ({self.user.username})"

class Candidate(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='candidate_profile')
    full_name = models.CharField(max_length=200)
    location = models.CharField(max_length=120, blank=True)
    skills = models.TextField(blank=True)  # comma/line separated
    resume = models.FileField(upload_to='resumes/', blank=True, null=True)

    def __str__(self):
        return f"{self.full_name} ({self.user.username})"

class Job(models.Model):
    employer = models.ForeignKey(Employer, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=120, blank=True)
    is_remote = models.BooleanField(default=False)
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPES)
    salary_min = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    salary_max = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tags = models.CharField(max_length=250, blank=True)    # e.g. "python,django,aws"
    status = models.CharField(max_length=12, choices=JOB_STATUS, default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} @ {self.employer.company_name}"

class Application(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='applications')
    cover_letter = models.TextField(blank=True)
    resume = models.FileField(upload_to='applications/resumes/', null=True, blank=True)  # freeze a copy if uploaded
    status = models.CharField(max_length=12, choices=APPLICATION_STATUS, default='APPLIED')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (('job', 'candidate'),)  # prevent duplicate applies

    def __str__(self):
        return f"{self.candidate.full_name} -> {self.job.title} [{self.status}]"
