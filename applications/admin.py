import logging

from django import forms
from django.contrib import admin
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import (
    Application,
    ApplicationStatusHistory,
    Interview,
    CandidateActivity,
)

logger = logging.getLogger(__name__)


# ==================================================
# COMMON FUNCTION: LOG CANDIDATE ACTIVITY
# ==================================================

def log_candidate_activity(
    application,
    activity_type,
    description,
    user=None
):
    CandidateActivity.objects.create(
        application=application,
        activity_type=activity_type,
        description=description,
        performed_by=user
    )


# ==================================================
# INTERVIEW ADMIN FORM
# ==================================================

class InterviewAdminForm(forms.ModelForm):

    def clean(self):
        cleaned_data = super().clean()

        application = cleaned_data.get("application")
        interview_date = cleaned_data.get("interview_date")
        interview_time = cleaned_data.get("interview_time")

        if application and interview_date and interview_time:

            duplicate = Interview.objects.filter(
                application=application,
                interview_date=interview_date,
                interview_time=interview_time
            )

            if self.instance.pk:
                duplicate = duplicate.exclude(
                    pk=self.instance.pk
                )

            if duplicate.exists():
                raise ValidationError(
                    "This candidate already has an interview "
                    "scheduled for the same date and time."
                )

        return cleaned_data


# ==================================================
# APPLICATION ADMIN
# ==================================================

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "email",
        "job",
        "status",
        "applied_at",
    )

    list_filter = (
        "status",
        "job",
        "applied_at",
    )

    search_fields = (
        "full_name",
        "email",
        "job__title",
        "job__company",
    )

    ordering = ("-applied_at",)

    def save_model(self, request, obj, form, change):

        old_status = None

        if change:
            old_application = Application.objects.get(
                pk=obj.pk
            )
            old_status = old_application.status

        super().save_model(
            request,
            obj,
            form,
            change
        )

        # Track application status changes
        if change and old_status != obj.status:

            ApplicationStatusHistory.objects.create(
                application=obj,
                status=obj.status
            )

            log_candidate_activity(
                application=obj,
                activity_type="status_changed",
                description=(
                    f"Application status changed to "
                    f"{obj.get_status_display()}."
                ),
                user=request.user
            )

            job_title = obj.job.title
            company_name = obj.job.company
            new_status = obj.get_status_display()

            if obj.status == "interview":
                logger.info(
                    "Application %s is ready for interview scheduling",
                    obj.pk
                )

            subject = (
                f"Application Status Update - {job_title}"
            )

            message = f"""
Dear {obj.full_name},

Your job application status has been updated.

Job Position: {job_title}
Company: {company_name}
New Status: {new_status}

You can log in to JobSkillPlatform to track your application.

Thank you for using JobSkillPlatform.

Best regards,
JobSkillPlatform Team
"""

            if obj.email:
                try:
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [obj.email],
                        fail_silently=False,
                    )

                    logger.info(
                        "Status notification sent to %s for application %s",
                        obj.email,
                        obj.pk
                    )

                except Exception:
                    logger.exception(
                        "Failed to send status notification "
                        "for application %s",
                        obj.pk
                    )


# ==================================================
# INTERVIEW ADMIN
# ==================================================

@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):

    form = InterviewAdminForm

    list_display = (
        "application",
        "interview_date",
        "interview_time",
        "interview_mode",
        "attendance_response",
        "response_badge",
        "status",
        "interview_result",
        "technical_score",
        "communication_score",
        "problem_solving_score",
        "hiring_recommendation",
        "feedback",
        "overall_score",
        "performance_rating",
        "performance_summary",
    )

    list_filter = (
        "attendance_response",
        "interview_mode",
        "status",
        "interview_date",
        "interview_result",
        "hiring_recommendation",
    )

    search_fields = (
        "application__full_name",
        "application__email",
        "application__job__title",
    )

    fieldsets = (
        ("Interview Details", {
            "fields": (
                "application",
                "interview_date",
                "interview_time",
                "interview_mode",
                "meeting_link",
                "venue",
                "notes",
            )
        }),

        ("Candidate Response", {
            "fields": (
                "attendance_response",
            )
        }),

        ("Interview Status & Result", {
            "fields": (
                "status",
                "interview_result",
            )
        }),

        ("Interview Feedback & Scores", {
            "fields": (
                "technical_score",
                "communication_score",
                "problem_solving_score",
                "hiring_recommendation",
                "feedback",
            )
        }),
    )

    ordering = ("-interview_date",)

    # ----------------------------------------------
    # RESPONSE BADGE
    # ----------------------------------------------

    @admin.display(description="Response Alert")
    def response_badge(self, obj):

        if obj.attendance_response == "declined":
            return "⚠️ Candidate Declined"

        elif obj.attendance_response == "confirmed":
            return "✅ Candidate Confirmed"

        return "⏳ Awaiting Response"

    # ----------------------------------------------
    # SAVE INTERVIEW AND TRACK ACTIVITIES
    # ----------------------------------------------

    def save_model(self, request, obj, form, change):

        is_new_interview = not change

        old_status = None
        old_result = None
        old_attendance = None

        result_changed = False
        attendance_changed = False

        if change:

            old_interview = Interview.objects.get(
                pk=obj.pk
            )

            old_status = old_interview.status
            old_result = old_interview.interview_result
            old_attendance = old_interview.attendance_response

            result_changed = (
                "interview_result" in form.changed_data
            )

            attendance_changed = (
                "attendance_response" in form.changed_data
            )

        # Detect cancellation
        is_cancelled = (
            change
            and obj.status == "cancelled"
            and old_status != "cancelled"
        )

        # Detect completion
        is_completed = (
            change
            and obj.status == "completed"
            and old_status != "completed"
        )

        # Detect schedule changes
        schedule_fields = (
            "interview_date",
            "interview_time",
            "interview_mode",
            "meeting_link",
            "venue",
        )

        is_rescheduled = (
            change
            and any(
                field in form.changed_data
                for field in schedule_fields
            )
            and obj.status != "cancelled"
        )

        super().save_model(
            request,
            obj,
            form,
            change
        )

        application = obj.application

        # ==========================================
        # 1. INTERVIEW ACTIVITY LOGGING
        # ==========================================

        if is_new_interview:

            if obj.status == "cancelled":

                log_candidate_activity(
                    application,
                    "interview_cancelled",
                    "An interview was created with cancelled status.",
                    request.user
                )

            else:

                log_candidate_activity(
                    application,
                    "interview",
                    "Recruiter scheduled an interview.",
                    request.user
                )

        elif is_cancelled:

            log_candidate_activity(
                application,
                "interview_cancelled",
                "Recruiter cancelled the interview.",
                request.user
            )

        elif is_rescheduled:

            log_candidate_activity(
                application,
                "interview_rescheduled",
                "Recruiter rescheduled the interview.",
                request.user
            )

        if is_completed:

            log_candidate_activity(
                application,
                "interview_completed",
                "Interview marked as completed.",
                request.user
            )

        # ==========================================
        # 2. CANDIDATE ATTENDANCE RESPONSE
        # ==========================================

        if attendance_changed:

            if obj.attendance_response == "confirmed":

                log_candidate_activity(
                    application,
                    "interview_confirmed",
                    "Interview attendance confirmed.",
                    request.user
                )

            elif obj.attendance_response == "declined":

                log_candidate_activity(
                    application,
                    "interview_declined",
                    "Interview attendance declined.",
                    request.user
                )

        # ==========================================
        # 3. UPDATE APPLICATION STATUS ON SCHEDULING
        # ==========================================

        if is_new_interview and obj.status != "cancelled":

            if application.status != "interview":

                application.status = "interview"
                application.save()

                ApplicationStatusHistory.objects.create(
                    application=application,
                    status="interview"
                )

                log_candidate_activity(
                    application,
                    "status_changed",
                    "Application status changed to Interview.",
                    request.user
                )

        # ==========================================
        # 4. TRACK INTERVIEW RESULT
        # ==========================================

        if result_changed:

            log_candidate_activity(
                application,
                "interview_result_updated",
                (
                    "Interview result updated to "
                    f"{obj.get_interview_result_display()}."
                ),
                request.user
            )

        # ==========================================
        # 5. UPDATE APPLICATION BASED ON RESULT
        # ==========================================

        result_status_map = {
            "selected": "selected",
            "rejected": "rejected",
            "on_hold": "review",
        }

        if result_changed:

            new_application_status = result_status_map.get(
                obj.interview_result
            )

            if new_application_status:

                if application.status != new_application_status:

                    application.status = new_application_status
                    application.save()

                    ApplicationStatusHistory.objects.create(
                        application=application,
                        status=new_application_status
                    )

                    log_candidate_activity(
                        application,
                        "status_changed",
                        (
                            "Application status changed to "
                            f"{application.get_status_display()} "
                            "based on interview result."
                        ),
                        request.user
                    )

                    logger.info(
                        "Application %s updated from interview result: %s",
                        application.pk,
                        new_application_status
                    )

        # ==========================================
        # 6. SEND INTERVIEW SCHEDULING EMAIL
        # ==========================================

        should_send_email = (
            is_new_interview
            or is_rescheduled
            or is_cancelled
        )

        if should_send_email and application.email:

            if is_new_interview:

                subject = (
                    f"Interview Invitation - {application.job.title}"
                )

                text_template = (
                    "applications/interview_invitation.txt"
                )

                html_template = (
                    "applications/interview_invitation.html"
                )

            elif is_cancelled:

                subject = (
                    f"Interview Cancelled - {application.job.title}"
                )

                text_template = (
                    "applications/interview_cancelled.txt"
                )

                html_template = (
                    "applications/interview_cancelled.html"
                )

            else:

                subject = (
                    f"Interview Rescheduled - {application.job.title}"
                )

                text_template = (
                    "applications/interview_rescheduled.txt"
                )

                html_template = (
                    "applications/interview_rescheduled.html"
                )

            location = (
                obj.meeting_link
                if obj.interview_mode == "online"
                else obj.venue
            )

            email_context = {
                "candidate_name": application.full_name,
                "job_title": application.job.title,
                "company_name": application.job.company,
                "interview_date": obj.interview_date,
                "interview_time": obj.interview_time,
                "interview_mode": obj.get_interview_mode_display(),
                "location": location or "Not provided",
                "meeting_link": obj.meeting_link,
                "venue": obj.venue,
                "notes": obj.notes,
            }

            try:

                text_content = render_to_string(
                    text_template,
                    email_context
                )

                html_content = render_to_string(
                    html_template,
                    email_context
                )

                email = EmailMultiAlternatives(
                    subject=subject,
                    body=text_content,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[application.email],
                )

                email.attach_alternative(
                    html_content,
                    "text/html"
                )

                email.send(fail_silently=False)

                logger.info(
                    "Interview notification sent to %s",
                    application.email
                )

            except Exception:

                logger.exception(
                    "Failed to send interview email for interview %s",
                    obj.pk
                )

        # ==========================================
        # 7. SEND INTERVIEW RESULT EMAIL
        # ==========================================

        if result_changed and application.email:

            result_messages = {
                "selected": (
                    "Congratulations! You have been selected "
                    "for the next stage of the recruitment process."
                ),

                "rejected": (
                    "Thank you for attending the interview. "
                    "Unfortunately, we will not be proceeding "
                    "with your application at this time."
                ),

                "on_hold": (
                    "Your interview result is currently on hold. "
                    "Our recruitment team is reviewing your application."
                ),
            }

            message = result_messages.get(
                obj.interview_result
            )

            if message:

                result_subjects = {
                    "selected": "Congratulations! Interview Selection",
                    "rejected": "Interview Result Notification",
                    "on_hold": "Interview Update - Under Review",
                }

                try:

                    result_email = EmailMultiAlternatives(
                        subject=result_subjects[obj.interview_result],

                        body=(
                            f"Dear {application.full_name},\n\n"
                            f"{message}\n\n"
                            f"Position: {application.job.title}\n"
                            f"Company: {application.job.company}\n\n"
                            "Best regards,\n"
                            "Recruitment Team\n"
                            "JobSkillPlatform"
                        ),

                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=[application.email],
                    )

                    send_result = result_email.send(
                        fail_silently=False
                    )

                    logger.info(
                        "Interview result email sent to %s. "
                        "Email return value: %s",
                        application.email,
                        send_result
                    )

                except Exception:

                    logger.exception(
                        "Failed to send interview result email for %s",
                        obj.pk
                    )
