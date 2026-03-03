from django.db import models
from rest_framework import status, generics, permissions, views
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from .models import Job, Match, CandidateProfile, RecruiterProfile, JobApplication
from .serializers import (
    RegisterSerializer, UserSerializer, JobSerializer, MatchSerializer, 
    CandidateProfileSerializer, CandidateProfileUpdateSerializer, JobApplicationSerializer
)

User = get_user_model()

from rest_framework_simplejwt.tokens import RefreshToken

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = RegisterSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        refresh = RefreshToken.for_user(user)
        
        return Response({
            "user": UserSerializer(user).data,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "message": "User registered successfully"
        }, status=status.HTTP_201_CREATED)

class LoginView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        # Map email to username for SimpleJWT compatibility
        if 'email' in request.data and 'username' not in request.data:
            request.data['username'] = request.data['email']
            
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            # Use username as lookup key
            username = request.data.get('username')
            user = User.objects.get(username=username)
            response.data['user'] = UserSerializer(user).data
        return response

class ProfileView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        serializer = CandidateProfileSerializer(profile)
        return Response(serializer.data)

    def patch(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        serializer = CandidateProfileUpdateSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(CandidateProfileSerializer(profile).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ResumeUploadView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if 'resume' not in request.FILES:
            return Response({"error": "No file uploaded"}, status=status.HTTP_400_BAD_REQUEST)
        
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        profile.resume = request.FILES['resume']
        # Mock some skills extraction
        profile.skills = ["React", "Python", "Tailwind"]
        profile.save()
        
        return Response({"message": "Resume uploaded and processed successfully"})

class JobListCreateView(generics.ListCreateAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(recruiter=self.request.user)

class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

class MatchListView(generics.ListAPIView):
    serializer_class = MatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'candidate':
            return Match.objects.filter(candidate__user=user).order_by('-overall_score')
        return Match.objects.filter(job__recruiter=user).order_by('-overall_score')

class MatchForJobView(generics.ListAPIView):
    serializer_class = MatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        job_id = self.request.query_params.get('job_id')
        if not job_id:
            return Match.objects.none()
        return Match.objects.filter(job_id=job_id).order_by('-overall_score')

class InterviewPrepareView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        job_id = request.query_params.get('job_id')
        # In a real app, this would use AI to generate questions
        return Response({
            "questions": [
                "Can you describe your experience with the technologies mentioned in the job description?",
                "How do you handle challenging problems in a fast-paced environment?",
                "What are your expectations from this role?"
            ],
            "tips": [
                "Highlight your React experience",
                "Focus on your problem-solving skills"
            ]
        })

class AnalyticsDashboardView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.user_type == 'recruiter':
            jobs = Job.objects.filter(recruiter=user)
            matches = Match.objects.filter(job__in=jobs)
            
            # Simple thresholding for demonstration
            shortlisted = matches.filter(overall_score__gte=80).count()
            rejected = matches.filter(overall_score__lt=40).count()
            interview_scheduled = matches.filter(overall_score__gte=70, overall_score__lt=80).count()
            
            avg_score = matches.aggregate(models.Avg('overall_score'))['overall_score__avg'] or 0
            
            # Mock popular skills for now or compute from actual data if available
            # In a real app, this would be computed from candidate profiles
            popular_skills = [
                {"skill": "React", "count": shortlisted},
                {"skill": "Python", "count": interview_scheduled},
                {"skill": "TypeScript", "count": 5},
            ]

            # Get recent applications
            recent_applications = matches.order_by('-created_at')[:5]
            recent_data = MatchSerializer(recent_applications, many=True).data

            return Response({
                "total_jobs": jobs.count(),
                "total_applications": matches.count(),
                "shortlisted": shortlisted,
                "rejected": rejected,
                "interview_scheduled": interview_scheduled,
                "average_match_score": round(avg_score, 1),
                "popular_skills": popular_skills,
                "recent_applications": recent_data
            })
        return Response({"detail": "Not authorized"}, status=status.HTTP_403_FORBIDDEN)

class JobApplyView(views.APIView):
    """POST /api/jobs/<job_id>/apply/ — Candidate applies to a job"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, job_id):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        try:
            job = Job.objects.get(pk=job_id, is_active=True)
        except Job.DoesNotExist:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if JobApplication.objects.filter(candidate=profile, job=job).exists():
            return Response({"detail": "You have already applied to this job."}, status=status.HTTP_400_BAD_REQUEST)

        application = JobApplication.objects.create(
            candidate=profile,
            job=job,
            cover_letter=request.data.get("cover_letter", "")
        )
        serializer = JobApplicationSerializer(application)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyApplicationsView(views.APIView):
    """GET /api/applications/ — List all applications for the logged-in candidate"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        applications = JobApplication.objects.filter(candidate=profile)
        serializer = JobApplicationSerializer(applications, many=True)
        return Response(serializer.data)


class WithdrawApplicationView(views.APIView):
    """DELETE /api/applications/<id>/ — Withdraw an application"""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        try:
            application = JobApplication.objects.get(pk=pk, candidate=profile)
        except JobApplication.DoesNotExist:
            return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
        application.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
