
from django.db import models
from django.conf import settings
from skills.models import Skill


class Job(models.Model):

    JOB_TYPE_CHOICES = [
        ('fresher', 'Fresher'),
        ('experienced', 'Experienced'),
    ]

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=100)
    salary = models.CharField(max_length=100)
    skills = models.CharField(max_length=500, default='')
    experience = models.CharField(max_length=100, default='0-2 Years')

    job_type = models.CharField(
        max_length=20,
        choices=JOB_TYPE_CHOICES,
        default='fresher'
    )

    description = models.TextField()

    def __str__(self):
        return self.title


class SavedJob(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_jobs'
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='saved_by'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'job'],
                name='unique_saved_job_per_user'
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.job.title}"
