from django.contrib import admin
from .models import Employer, Candidate, Job, Application

@admin.register(Employer)
class EmployerAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'user', 'website')

@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'location')

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'employer', 'employment_type', 'location', 'is_remote', 'status', 'created_at')
    list_filter = ('employment_type', 'is_remote', 'status', 'created_at')
    search_fields = ('title', 'description', 'location', 'tags')

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'candidate', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    search_fields = ('job__title', 'candidate__full_name')
