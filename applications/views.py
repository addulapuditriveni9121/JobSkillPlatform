import io
import logging

from django.contrib import messages
from django.http import FileResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Q
from django.core.paginator import Paginator

from jobs.models import Job, SavedJob
from accounts.models import Profile
from .models import (
    Application,
    ApplicationStatusHistory,
    Interview,
    RecruiterNote,
    CandidateActivity
)
logger = logging.getLogger(__name__)


@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    existing_application = Application.objects.filter(
        user=request.user,
        job=job
    ).first()

    if existing_application:
        return render(
            request,
            'applications/already_applied.html',
            {'job': job}
        )

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    application = Application.objects.create(
        user=request.user,
        job=job,
        full_name=f"{request.user.first_name} {request.user.last_name}".strip(),
        email=request.user.email,
        phone=profile.phone,
        skills=profile.skills,
        cover_letter=""
    )

    log_candidate_activity(
        application=application,
        activity_type="applied",
        description="Candidate submitted an application.",
        user=request.user
    )

    return render(
        request,
        'applications/success.html',
        {'job': job}
    )


@login_required
def my_applications(request):
    applications = Application.objects.filter(
        user=request.user
    ).order_by('-applied_at')

    return render(
        request,
        'applications/my_applications.html',
        {'applications': applications}
    )


@login_required
def track_application(request, application_id):
    application = get_object_or_404(
        Application,
        id=application_id,
        user=request.user
    )

    history = ApplicationStatusHistory.objects.filter(
        application=application
    ).order_by('changed_at')

    review_date = None
    shortlisted_date = None
    interview_date = None
    selected_date = None

    for item in history:
        if item.status == "review":
            review_date = item.changed_at

        elif item.status == "shortlisted":
            shortlisted_date = item.changed_at

        elif item.status == "interview":
            interview_date = item.changed_at

        elif item.status == "selected":
            selected_date = item.changed_at

    context = {
        "application": application,
        "history": history,
        "review_date": review_date,
        "shortlisted_date": shortlisted_date,
        "interview_date": interview_date,
        "selected_date": selected_date,
    }

    return render(
        request,
        "applications/track_application.html",
        context
    )


@login_required
def dashboard(request):

    applications = Application.objects.filter(
        user=request.user
    )

    saved_jobs = SavedJob.objects.filter(
        user=request.user
    )

    # Profile completion calculation
    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    profile_completion = 0

    if profile.phone.strip():
        profile_completion += 15

    if profile.skills.strip():
        profile_completion += 20

    if profile.location.strip():
        profile_completion += 15

    if profile.education.strip():
        profile_completion += 20

    if profile.bio.strip():
        profile_completion += 20

    if profile.profile_picture:
        profile_completion += 10


    context = {
        'total_applications': applications.count(),

        'pending_applications': applications.filter(
            status__in=['applied', 'review']
        ).count(),

        'shortlisted_applications': applications.filter(
            status='shortlisted'
        ).count(),

        'interview_applications': applications.filter(
            status='interview'
        ).count(),

        'selected_applications': applications.filter(
            status='selected'
        ).count(),

        'rejected_applications': applications.filter(
            status='rejected'
        ).count(),

        # Saved Jobs
        'total_saved_jobs': saved_jobs.count(),

        # Recent Applications
        'recent_applications': applications.select_related(
            'job'
        ).order_by('-applied_at')[:5],

        'profile_completion': profile_completion,
    }

    return render(
        request,
        "applications/dashboard.html",
        context
    )

@login_required
def interview_details(request, application_id):
    application = get_object_or_404(
        Application,
        id=application_id,
        user=request.user
    )

    interview = get_object_or_404(
        Interview,
        application=application
    )

    return render(
        request,
        "applications/interview_details.html",
        {'interview': interview}
    )


@login_required
@require_POST
def confirm_interview(request, interview_id):
    interview = get_object_or_404(
        Interview,
        id=interview_id,
        application__user=request.user
    )

    if interview.attendance_response == 'pending':
        interview.attendance_response = 'confirmed'
        interview.save(update_fields=['attendance_response'])
        log_candidate_activity(
            application=interview.application,
            activity_type="interview_confirmed",
            description="Candidate confirmed the interview invitation.",
            user=request.user
        )
        application = interview.application

        subject = "Candidate Confirmed Interview - JobSkillPlatform"

        message = f"""
A candidate has confirmed their interview.

Candidate Name: {application.full_name}
Candidate Email: {application.email}

Job Position: {application.job.title}
Company: {application.job.company}

Interview Date: {interview.interview_date}
Interview Time: {interview.interview_time}
Interview Mode: {interview.get_interview_mode_display()}

Candidate Response: CONFIRMED

Please check your JobSkillPlatform Admin panel for details.
"""

        admin_email = settings.EMAIL_HOST_USER

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [admin_email],
                fail_silently=False,
            )

            logger.info(
                "Confirmation notification sent for interview %s",
                interview.pk,
            )

        except Exception:
            logger.exception(
                "Failed to send confirmation notification for interview %s",
                interview.pk,
            )

    return redirect(
        'interview_details',
        application_id=interview.application.id
    )


@login_required
@require_POST
def decline_interview(request, interview_id):
    interview = get_object_or_404(
        Interview,
        id=interview_id,
        application__user=request.user
    )

    if interview.attendance_response == 'pending':
        interview.attendance_response = 'declined'
        interview.save(update_fields=['attendance_response'])
        log_candidate_activity(
            application=interview.application,
            activity_type="interview_declined",
            description="Candidate declined the interview invitation.",
            user=request.user
        )
        application = interview.application

        subject = "Candidate Declined Interview - JobSkillPlatform"

        message = f"""
A candidate has declined their interview invitation.

Candidate Name: {application.full_name}
Candidate Email: {application.email}

Job Position: {application.job.title}
Company: {application.job.company}

Interview Date: {interview.interview_date}
Interview Time: {interview.interview_time}
Interview Mode: {interview.get_interview_mode_display()}

Candidate Response: DECLINED

Please check your JobSkillPlatform Admin panel for details.
"""

        admin_email = settings.EMAIL_HOST_USER

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [admin_email],
                fail_silently=False,
            )

            logger.info(
                "Decline notification sent for interview %s",
                interview.pk,
            )

        except Exception:
            logger.exception(
                "Failed to send decline notification for interview %s",
                interview.pk,
            )

    return redirect(
        'interview_details',
        application_id=interview.application.id
    )


@login_required
def interview_report(request, interview_id):
    interview = get_object_or_404(
        Interview,
        pk=interview_id
    )

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50

    pdf.setTitle("Interview Evaluation Report")

    # Title
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(
        width / 2,
        y,
        "Interview Evaluation Report"
    )

    y -= 40

    pdf.setFont("Helvetica", 11)

    application = interview.application

    report_data = [
        ("Candidate Name", application.full_name),
        ("Email", application.email),
        ("Job Position", application.job.title),
        ("Company", application.job.company),
        ("Interview Date", str(interview.interview_date)),
        ("Interview Time", str(interview.interview_time)),
        ("Interview Mode", interview.get_interview_mode_display()),
        ("Interview Status", interview.get_status_display()),
        ("Interview Result", interview.get_interview_result_display()),
        ("Technical Score", str(interview.technical_score)),
        ("Communication Score", str(interview.communication_score)),
        ("Problem Solving Score", str(interview.problem_solving_score)),
        ("Overall Score", str(interview.overall_score)),
        ("Performance Rating", interview.performance_rating),
        ("Hiring Recommendation", interview.get_hiring_recommendation_display()),
    ]

    for label, value in report_data:
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(50, y, f"{label}:")

        pdf.setFont("Helvetica", 11)
        pdf.drawString(200, y, str(value))

        y -= 22

    y -= 10

    # Interview Feedback
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "Interview Feedback")

    y -= 25

    pdf.setFont("Helvetica", 11)

    feedback = interview.feedback or "No feedback provided."

    for line in feedback.splitlines():
        if y < 60:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 11)

        pdf.drawString(50, y, line[:100])
        y -= 18

    y -= 20

    # Performance Summary
    if y < 60:
        pdf.showPage()
        y = height - 50

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "Performance Summary")

    y -= 25

    pdf.setFont("Helvetica", 11)
    pdf.drawString(
        50,
        y,
        interview.performance_summary[:100]
    )

    pdf.showPage()
    pdf.save()

    buffer.seek(0)

    return FileResponse(
        buffer,
        as_attachment=False,
        filename=f"Interview_Report_{application.full_name}.pdf"
    )


@login_required
def recruitment_analytics(request):

    applications = Application.objects.all()

    total_applications = applications.count()
    total_selected = applications.filter(status='selected').count()
    total_rejected = applications.filter(status='rejected').count()
    total_shortlisted = applications.filter(status='shortlisted').count()
    total_interviews = Interview.objects.count()
    total_jobs = Job.objects.count()

    selection_rate = (
        (total_selected / total_applications) * 100
        if total_applications > 0 else 0
    )

    context = {
        'total_applications': total_applications,
        'total_selected': total_selected,
        'total_rejected': total_rejected,
        'total_shortlisted': total_shortlisted,
        'total_interviews': total_interviews,
        'total_jobs': total_jobs,
        'selection_rate': round(selection_rate, 1),
    }

    return render(
        request,
        'applications/recruitment_analytics.html',
        context
    )



@login_required
def candidate_search(request):

    candidates = Application.objects.select_related(
        'user',
        'job'
    ).all()

    search_query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    job_id = request.GET.get('job', '').strip()

    # Candidate sorting
    sort_by = request.GET.get('sort', 'newest')

    # Search by name, email, or skills
    if search_query:
        candidates = candidates.filter(
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(skills__icontains=search_query)
        )

    # Validate application status
    valid_statuses = [
        choice[0] for choice in Application.STATUS_CHOICES
    ]

    if status in valid_statuses:
        candidates = candidates.filter(status=status)
    else:
        status = ''

    # Validate job ID before filtering
    if job_id:
        if job_id.isdigit():
            if Job.objects.filter(id=int(job_id)).exists():
                candidates = candidates.filter(job_id=int(job_id))
            else:
                job_id = ''
        else:
            job_id = ''

    # Sorting
    if sort_by == 'oldest':
        candidates = candidates.order_by('applied_at', 'id')

    elif sort_by == 'name_asc':
        candidates = candidates.order_by('full_name', 'id')

    elif sort_by == 'name_desc':
        candidates = candidates.order_by('-full_name', 'id')

    else:
        sort_by = 'newest'
        candidates = candidates.order_by('-applied_at', '-id')

    jobs = Job.objects.all()

    # Pagination: 10 candidates per page
    paginator = Paginator(candidates, 10)

    page_number = request.GET.get('page')
    candidates_page = paginator.get_page(page_number)

    context = {
        'candidates': candidates_page,
        'search_query': search_query,
        'selected_status': status,
        'selected_job': job_id,
        'jobs': jobs,
        'sort_by': sort_by,
    }

    return render(
        request,
        'applications/candidate_search.html',
        context
    )



@login_required
def candidate_profile_preview(request, application_id):

    # Recruiter/Admin access only
    if not (request.user.is_staff or request.user.is_superuser):
        return redirect("home")

    application = get_object_or_404(
        Application.objects.select_related('user', 'job'),
        id=application_id
    )

    profile = Profile.objects.filter(
        user=application.user
    ).first()

    log_candidate_activity(
        application=application,
        activity_type="profile_viewed",
        description="Recruiter viewed the candidate's profile.",
        user=request.user
    )

    context = {
        'application': application,
        'profile': profile,
    }

    return render(
        request,
        'applications/candidate_profile_preview.html',
        context
    )

@login_required
@require_POST
def bulk_candidate_action(request):

    selected_ids = request.POST.getlist('selected_candidates')
    action = request.POST.get('bulk_action')

    if not selected_ids:
        messages.warning(request, "Please select at least one candidate.")
        return redirect('candidate_search')

    if action not in ['shortlisted', 'rejected']:
        messages.error(request, "Invalid action selected.")
        return redirect('candidate_search')

    applications = Application.objects.filter(
        id__in=selected_ids
    )

    updated_count = 0

    for application in applications:

        if application.status == action:
            continue

        application.status = action
        application.save(update_fields=['status'])

        log_candidate_activity(
            application=application,
            activity_type="status_changed",
            description=f"Application status changed to {application.get_status_display()}.",
            user=request.user
        )

        ApplicationStatusHistory.objects.create(
            application=application,
            status=action
        )

        updated_count += 1

    if action == 'shortlisted':
        messages.success(
            request,
            f"{updated_count} candidate(s) shortlisted successfully!"
        )
    else:
        messages.success(
            request,
            f"{updated_count} candidate(s) rejected successfully!"
        )

    return redirect('candidate_search')

# ==========================================
# RECRUITER NOTES
# ==========================================

@login_required
def recruiter_notes(request, application_id):

    # Recruiter-only access
    if not (request.user.is_staff or request.user.is_superuser):
        return redirect("home")

    application = get_object_or_404(Application, id=application_id)

    notes = RecruiterNote.objects.filter(
        application=application
    ).select_related("recruiter")

    if request.method == "POST":

        note_text = request.POST.get("note", "").strip()

        if note_text:

            RecruiterNote.objects.create(
                application=application,
                recruiter=request.user,
                note=note_text
            )
            log_candidate_activity(
                application=application,
                activity_type="note_added",
                description="Recruiter added a note to the candidate.",
                user=request.user
            )

            messages.success(request, "Recruiter note added successfully!")

            return redirect("recruiter_notes", application_id=application.id)

        else:
            messages.error(request, "Note cannot be empty.")

    return render(request, "applications/recruiter_notes.html", {
        "application": application,
        "notes": notes,
    })


# ==========================================
# EDIT RECRUITER NOTE
# ==========================================

@login_required
@require_POST
def edit_recruiter_note(request, note_id):

    if not (request.user.is_staff or request.user.is_superuser):
        return redirect("home")

    note = get_object_or_404(RecruiterNote, id=note_id)

    note_text = request.POST.get("note", "").strip()

    if note_text:

        note.note = note_text
        note.save()

        log_candidate_activity(
            application=note.application,
            activity_type="note_edited",
            description="Recruiter edited a note.",
            user=request.user
        )

        messages.success(request, "Note updated successfully!")

    else:
        messages.error(request, "Note cannot be empty.")

    return redirect(
        "recruiter_notes",
        application_id=note.application_id
    )
# ==========================================
# DELETE RECRUITER NOTE
# ==========================================

@login_required
@require_POST
def delete_recruiter_note(request, note_id):

    if not (request.user.is_staff or request.user.is_superuser):
        return redirect("home")

    note = get_object_or_404(RecruiterNote, id=note_id)

    application_id = note.application_id

    log_candidate_activity(
        application=note.application,
        activity_type="note_deleted",
        description="Recruiter deleted a note.",
        user=request.user
    )

    note.delete()

    messages.success(request, "Note deleted successfully!")

    return redirect(
        "recruiter_notes",
        application_id=application_id
    )
# ==========================================
# CANDIDATE ACTIVITY HELPER
# ==========================================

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


# ==========================================
# CANDIDATE ACTIVITY TIMELINE
# ==========================================

@login_required
def candidate_activity(request, application_id):

    # Recruiter/Admin access only
    if not (request.user.is_staff or request.user.is_superuser):
        return redirect("home")

    application = get_object_or_404(
        Application,
        id=application_id
    )

    activities = CandidateActivity.objects.filter(
        application=application
    ).select_related("performed_by").order_by("-created_at")

    return render(
        request,
        "applications/candidate_activity.html",
        {
            "application": application,
            "activities": activities,
        }
    )