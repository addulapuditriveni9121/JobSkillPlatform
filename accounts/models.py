
from django.db import models
from django.contrib.auth.models import User


class Profile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    phone = models.CharField(max_length=20, blank=True)
    skills = models.CharField(max_length=500, blank=True)
    location = models.CharField(max_length=100, blank=True)
    education = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True, default="")

    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )

    def __str__(self):
        return self.user.username


class Resume(models.Model):

    TEMPLATE_CHOICES = [
        ('simple', 'Simple Resume'),
        ('modern', 'Modern Resume'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=100, blank=True)
    education = models.CharField(max_length=100, blank=True)
    skills = models.TextField(blank=True)
    bio = models.TextField(blank=True)

    resume_file = models.FileField(
        upload_to='resumes/',
        blank=True,
        null=True
    )

    template = models.CharField(
        max_length=20,
        choices=TEMPLATE_CHOICES,
        default='simple'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name} - Resume"


class ResumeProject(models.Model):

    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name='projects'
    )

    project_title = models.CharField(max_length=200)

    technologies = models.CharField(
        max_length=500,
        blank=True
    )

    description = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.project_title

    class Meta:
        ordering = ['id']


class EmailOTP(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    email = models.EmailField()

    otp = models.CharField(max_length=6)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"OTP for {self.email}"
