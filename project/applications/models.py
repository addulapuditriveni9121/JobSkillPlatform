from django.db import models
from django.conf import settings
from django.contrib.auth.models import User
from jobs.models import Job
from django.core.validators import MinValueValidator, MaxValueValidator


# ==========================================
# APPLICATION MODEL
# ==========================================

class Application(models.Model):

    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('review', 'Under Review'),
        ('shortlisted', 'Shortlisted'),
        ('interview', 'Interview'),
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)

    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    skills = models.CharField(max_length=500)
    cover_letter = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='applied'
    )

    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} - {self.job.title}"


# ==========================================
# APPLICATION STATUS HISTORY
# ==========================================

class ApplicationStatusHistory(models.Model):

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='status_history'
    )

    status = models.CharField(
        max_length=20,
        choices=Application.STATUS_CHOICES
    )

    changed_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.application.job.title} - {self.status}"


# ==========================================
# INTERVIEW MODEL
# ==========================================

class Interview(models.Model):

    attendance_response = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('confirmed', 'Confirmed'),
            ('declined', 'Declined'),
        ],
        default='pending'
    )

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='interviews'
    )

    interview_date = models.DateField()
    interview_time = models.TimeField()

    interview_mode = models.CharField(
        max_length=20,
        choices=[
            ('online', 'Online'),
            ('offline', 'Offline'),
        ]
    )

    meeting_link = models.URLField(blank=True, null=True)
    venue = models.CharField(max_length=255, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    status = models.CharField(
        max_length=20,
        choices=[
            ('scheduled', 'Scheduled'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        default='scheduled'
    )

    interview_result = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('selected', 'Selected'),
            ('rejected', 'Rejected'),
            ('on_hold', 'On Hold'),
        ],
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    # Interview Feedback

    technical_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ]
    )

    communication_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ]
    )

    problem_solving_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ]
    )

    feedback = models.TextField(
        blank=True,
        null=True
    )

    hiring_recommendation = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('hire', 'Recommended for Hire'),
            ('no_hire', 'Not Recommended'),
            ('hold', 'On Hold'),
        ],
        default='pending'
    )

    # Calculate overall interview score

    @property
    def overall_score(self):

        scores = [
            self.technical_score,
            self.communication_score,
            self.problem_solving_score,
        ]

        if any(score is None for score in scores):
            return None

        return round(sum(scores) / len(scores), 2)

    # Performance rating

    @property
    def performance_rating(self):

        score = self.overall_score

        if score is None:
            return "Pending"

        if score >= 9:
            return "Excellent"

        elif score >= 7:
            return "Good"

        elif score >= 5:
            return "Average"

        else:
            return "Needs Improvement"

    # Performance summary

    @property
    def performance_summary(self):

        score = self.overall_score

        if score is None:
            return "Interview scores are not yet completed."

        if score >= 9:
            return "Outstanding interview performance."

        elif score >= 7:
            return "Strong performance with minor improvement areas."

        elif score >= 5:
            return "Meets basic expectations but needs improvement."

        else:
            return "Requires further skill development."

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['application', 'interview_date', 'interview_time'],
                name='unique_application_interview_slot'
            )
        ]

    def __str__(self):
        return f"Interview for {self.application.full_name}"


# ==========================================
# RECRUITER NOTES MODEL
# ==========================================

class RecruiterNote(models.Model):

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="recruiter_notes"
    )

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruiter_notes"
    )

    note = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note by {self.recruiter} - Application #{self.application_id}"


# ==========================================
# CANDIDATE ACTIVITY MODEL
# ==========================================

class CandidateActivity(models.Model):


    ACTIVITY_CHOICES = [
        ("applied", "Application Submitted"),
        ("reviewed", "Application Reviewed"),
        ("shortlisted", "Candidate Shortlisted"),
        ("rejected", "Candidate Rejected"),
        ("interview", "Interview Scheduled"),
        ("status_changed", "Application Status Changed"),
        ("note_added", "Recruiter Note Added"),
        ("note_edited", "Recruiter Note Edited"),
        ("note_deleted", "Recruiter Note Deleted"),
        ("profile_viewed", "Candidate Profile Viewed"),
        ("interview_rescheduled", "Interview Rescheduled"),
        ("interview_cancelled", "Interview Cancelled"),
        ("interview_confirmed", "Interview Confirmed"),
        ("interview_declined", "Interview Declined"),
        ("interview_completed", "Interview Completed"),
        ("interview_result_updated", "Interview Result Updated"),
    ]


    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="activities"
    )

    activity_type = models.CharField(
        max_length=50,
        choices=ACTIVITY_CHOICES
    )

    description = models.TextField()

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidate_activities"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.get_activity_type_display()} "
            f"- Application #{self.application_id}"
        )