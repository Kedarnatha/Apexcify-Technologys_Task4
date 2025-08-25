from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsEmployer(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and hasattr(request.user, 'employer_profile'))

class IsCandidate(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and hasattr(request.user, 'candidate_profile'))

class IsJobOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        # obj is a Job
        if request.method in SAFE_METHODS:
            return True
        return hasattr(request.user, 'employer_profile') and obj.employer == request.user.employer_profile
