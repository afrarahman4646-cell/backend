from rest_framework import serializers, validators
from django.contrib.auth import get_user_model
from .models import CandidateProfile, RecruiterProfile, Job, Match, JobApplication

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'user_type')

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    email = serializers.EmailField(
        required=True,
        validators=[validators.UniqueValidator(queryset=User.objects.all(), message="A user with this email already exists.")]
    )

    class Meta:
        model = User
        fields = ('email', 'password', 'full_name', 'user_type')

    def validate(self, data):
        email = data.get('email')
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError({"email": "A user with this email already exists."})
        return data

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['email'],
            email=validated_data['email'],
            password=validated_data['password'],
            full_name=validated_data['full_name'],
            user_type=validated_data['user_type']
        )
        if user.user_type == 'candidate':
            CandidateProfile.objects.create(user=user)
        else:
            RecruiterProfile.objects.create(user=user, company_name="Default Company")
        return user

class CandidateProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    skills = serializers.JSONField()

    class Meta:
        model = CandidateProfile
        fields = '__all__'

class CandidateProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CandidateProfile
        fields = ('skills', 'experience_years', 'current_role', 'current_company', 'education', 'bio')

class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = '__all__'
        read_only_fields = ('recruiter', 'created_at')

class MatchSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)
    candidate = serializers.SerializerMethodField()

    class Meta:
        model = Match
        fields = ('id', 'job', 'candidate', 'overall_score', 'skill_match_score', 'experience_match_score', 'created_at')

    def get_candidate(self, obj):
        return {
            'id': obj.candidate.user.id,
            'full_name': obj.candidate.user.full_name,
            'email': obj.candidate.user.email,
            'current_role': obj.candidate.current_role,
            'experience_years': obj.candidate.experience_years
        }

class JobApplicationSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)
    job_id = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(), source='job', write_only=True
    )

    class Meta:
        model = JobApplication
        fields = ('id', 'job', 'job_id', 'status', 'cover_letter', 'applied_at')
        read_only_fields = ('id', 'status', 'applied_at')