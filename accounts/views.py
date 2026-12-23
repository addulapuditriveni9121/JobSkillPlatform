from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.utils import timezone

import random
from datetime import timedelta

from .models import Profile, Resume, EmailOTP, ResumeProject
from .forms import ResumeProjectForm
from django.views.decorators.http import require_POST

from django.http import FileResponse

import io
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
    KeepTogether,
)
from xml.sax.saxutils import escape

# SEND EMAIL OTP
def send_email_otp(user, email):
    otp = str(random.randint(100000, 999999))

    EmailOTP.objects.filter(user=user).delete()

    EmailOTP.objects.create(
        user=user,
        email=email,
        otp=otp
    )

    send_mail(
        subject='JobSkillPlatform Email Verification',
        message=f'Your email verification OTP is {otp}. It expires in 5 minutes.',
        from_email=None,
        recipient_list=[email],
        fail_silently=False,
    )


# LOGIN
def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=email,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('/')

        return render(request, 'accounts/login.html', {
            'error': 'Invalid email or password.'
        })

    return render(request, 'accounts/login.html')


# REGISTER
def register_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if password != confirm_password:
            return render(request, 'accounts/register.html', {
                'error': 'Passwords do not match.'
            })

        if User.objects.filter(username=email).exists():
            return render(request, 'accounts/register.html', {
                'error': 'This email is already registered.'
            })

        User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=full_name
        )

        return redirect('/login/')

    return render(request, 'accounts/register.html')


# LOGOUT
def logout_view(request):
    logout(request)
    return redirect('/')




# USER PROFILE
@login_required
def profile(request):
    user = request.user

    profile, created = Profile.objects.get_or_create(user=user)

    if request.method == 'POST':
        print("========== PROFILE FORM DATA ==========")

        for key, value in request.POST.items():
            print(key, ":", repr(value))

        print("=======================================")


        # 1. REMOVE PROFILE PICTURE
        if request.POST.get('remove_picture') == 'yes':
            profile.profile_picture = None
            profile.save(update_fields=['profile_picture'])

            messages.success(
                request,
                'Profile picture removed successfully!'
            )
            return redirect('profile')

        # 2. GET EMAIL
        email = request.POST.get('email', '').strip()

        # 3. VALIDATE EMAIL
        try:
            validate_email(email)
        except ValidationError:
            messages.error(
                request,
                'Please enter a valid email address.'
            )
            return redirect('profile')

        # 4. CHECK DUPLICATE EMAIL
        if User.objects.exclude(id=user.id).filter(email=email).exists():
            messages.error(
                request,
                'This email address is already in use.'
            )
            return redirect('profile')

        if User.objects.exclude(id=user.id).filter(username=email).exists():
            messages.error(
                request,
                'This email address is already in use.'
            )
            return redirect('profile')

        # 5. SAVE USER DETAILS
        user.first_name = request.POST.get(
            'first_name', ''
        ).strip()

        user.last_name = request.POST.get(
            'last_name', ''
        ).strip()

        user.save()

        # 6. SAVE PROFILE DETAILS
        profile.phone = request.POST.get(
            'phone', ''
        ).strip()

        profile.skills = request.POST.get(
            'skills', ''
        ).strip()

        profile.location = request.POST.get(
            'location', ''
        ).strip()

        profile.education = request.POST.get(
            'education', ''
        ).strip()

        profile.bio = request.POST.get(
            'bio', ''
        ).strip()

        # 7. SAVE PROFILE PICTURE
        if 'profile_picture' in request.FILES:
            profile.profile_picture = request.FILES[
                'profile_picture'
            ]

        # 8. SAVE TO DATABASE FIRST
        profile.save()

        print("PROFILE SAVED SUCCESSFULLY")
        print("USER:", user.username)
        print("BIO:", repr(profile.bio))
        print("SKILLS:", repr(profile.skills))
        print("EDUCATION:", repr(profile.education))

        # 9. SEND OTP IF EMAIL CHANGED
        if email != user.email:
            try:
                send_email_otp(user, email)

                messages.info(
                    request,
                    'Your biodata has been saved. OTP sent to your new email address. Please verify it.'
                )

                return redirect('verify_email_otp')

            except Exception as e:
                print("OTP ERROR:", str(e))

                messages.error(
                    request,
                    'Your biodata was saved, but OTP could not be sent. Please try again.'
                )

                return redirect('profile')

        # 10. SUCCESS
        messages.success(
            request,
            'Your profile and biodata were updated successfully!'
        )

        return redirect('profile')

    # 11. DISPLAY PROFILE
    print("LOGGED-IN USER:", user.username)
    print("USER ID:", user.id)
    print("PROFILE ID:", profile.id)
    print("PROFILE BIO:", repr(profile.bio))

    return render(
        request,
        'accounts/profile.html',
        {
            'profile': profile
        }
    )



# RESUME BUILDER
@login_required
def resume(request):

    # 1. GET USER PROFILE
    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    # 2. GET USER FULL NAME
    user_full_name = request.user.get_full_name().strip()

    if not user_full_name:
        user_full_name = request.user.first_name.strip()

    # 3. GET OR CREATE RESUME
    saved_resume, created = Resume.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': user_full_name,
            'email': request.user.email,
            'phone': profile.phone,
            'location': profile.location,
            'education': profile.education,
            'skills': profile.skills,
            'bio': profile.bio,
            'template': 'simple',
        }
    )

    # 4. REPAIR EMPTY RESUME INFORMATION
    changed = False

    if not saved_resume.full_name.strip() and user_full_name:
        saved_resume.full_name = user_full_name
        changed = True

    if not saved_resume.email.strip() and request.user.email:
        saved_resume.email = request.user.email
        changed = True

    if changed:
        saved_resume.save()

    # 5. SAVE RESUME
    if request.method == 'POST':

        # HANDLE EXISTING RESUME FILE UPLOAD
        if 'resume_file' in request.FILES:

            uploaded_file = request.FILES['resume_file']

            allowed_extensions = ('.pdf', '.doc', '.docx')

            if not uploaded_file.name.lower().endswith(allowed_extensions):

                messages.error(
                    request,
                    'Only PDF, DOC and DOCX files are allowed.'
                )

                return redirect('resume')

            if uploaded_file.size > 5 * 1024 * 1024:

                messages.error(
                    request,
                    'Resume file size must not exceed 5 MB.'
                )

                return redirect('resume')

            saved_resume.resume_file = uploaded_file
            saved_resume.save()

            messages.success(
                request,
                'Resume uploaded successfully!'
            )

            return redirect('resume')

        posted_name = request.POST.get(
            'full_name', ''
        ).strip()

        posted_email = request.POST.get(
            'email', ''
        ).strip()

        # Never overwrite an existing name with an empty value
        if posted_name:
            saved_resume.full_name = posted_name
        elif not saved_resume.full_name.strip():
            saved_resume.full_name = user_full_name

        if posted_email:
            saved_resume.email = posted_email

        saved_resume.phone = request.POST.get(
            'phone', saved_resume.phone
        )

        saved_resume.location = request.POST.get(
            'location', saved_resume.location
        )

        saved_resume.education = request.POST.get(
            'education', saved_resume.education
        )

        saved_resume.skills = request.POST.get(
            'skills', saved_resume.skills
        )

        saved_resume.bio = request.POST.get(
            'bio', saved_resume.bio
        )

        selected_template = request.POST.get(
            'template', saved_resume.template
        )

        if selected_template in ['simple', 'modern']:
            saved_resume.template = selected_template

        saved_resume.save()

        messages.success(
            request,
            'Resume saved successfully!'
        )

        return redirect('resume')

    # 6. SELECT TEMPLATE
    selected_template = request.GET.get(
        'template',
        saved_resume.template
    )

    if selected_template not in ['simple', 'modern']:
        selected_template = 'simple'

    # 7. GET SAVED PROJECTS
    projects = saved_resume.projects.all()

    # 8. RESUME COMPLETION CHECK
    validation_items = [

        {
            'label': 'Full Name',
            'completed': bool(saved_resume.full_name.strip())
        },

        {
            'label': 'Email Address',
            'completed': bool(saved_resume.email.strip())
        },

        {
            'label': 'Phone Number',
            'completed': bool(saved_resume.phone.strip())
        },

        {
            'label': 'Location',
            'completed': bool(saved_resume.location.strip())
        },

        {
            'label': 'Education',
            'completed': bool(saved_resume.education.strip())
        },

        {
            'label': 'Technical Skills',
            'completed': bool(saved_resume.skills.strip())
        },

        {
            'label': 'Career Profile',
            'completed': bool(saved_resume.bio.strip())
        },

        {
            'label': 'At least one Project',
            'completed': projects.exists()
        }

    ]

    # 9. CALCULATE COMPLETION
    completed_count = sum(
        1 for item in validation_items
        if item['completed']
    )

    completion_percentage = round(
        completed_count / len(validation_items) * 100
    )

    # 10. RESUME QUALITY SCORE

    quality_checks = [
        bool(saved_resume.full_name.strip()),
        bool(saved_resume.email.strip()),
        bool(saved_resume.phone.strip()),
        bool(saved_resume.location.strip()),
        bool(saved_resume.education.strip()),
        len(saved_resume.skills.split(',')) >= 3
        if saved_resume.skills.strip() else False,
        len(saved_resume.bio.strip()) >= 50,
        projects.exists(),
        any(len(p.description.strip()) >= 50 for p in projects),
        any(p.technologies.strip() for p in projects),
    ]

    quality_score = round(
        sum(quality_checks) / len(quality_checks) * 100
    )

    # 11. IMPROVEMENT SUGGESTIONS

    quality_suggestions = []

    if not saved_resume.full_name.strip():
        quality_suggestions.append(
            "Add your full name."
        )

    if not saved_resume.phone.strip():
        quality_suggestions.append(
            "Add your phone number."
        )

    if not saved_resume.location.strip():
        quality_suggestions.append(
            "Add your current location."
        )

    if not saved_resume.education.strip():
        quality_suggestions.append(
            "Add your educational qualification."
        )

    if len(saved_resume.skills.split(',')) < 3:
        quality_suggestions.append(
            "Add at least three technical skills, separated by commas."
        )

    if len(saved_resume.bio.strip()) < 50:
        quality_suggestions.append(
            "Write a professional career profile of at least 50 characters."
        )

    if not projects.exists():
        quality_suggestions.append(
            "Add at least one project to your resume."
        )
    else:
        for project in projects:
            if len(project.description.strip()) < 50:
                quality_suggestions.append(
                    f"Improve the description of {project.project_title}."
                )

            if not project.technologies.strip():
                quality_suggestions.append(
                    f"Add technologies used in {project.project_title}."
                )

    # 12. DISPLAY RESUME
    return render(
        request,
        'accounts/resume.html',
        {
            'profile': profile,
            'saved_resume': saved_resume,
            'template': selected_template,
            'projects': projects,
            'validation_items': validation_items,
            'completed_count': completed_count,
            'completion_percentage': completion_percentage,
            'quality_score': quality_score,
            'quality_suggestions': quality_suggestions,
        }
    )


# VERIFY EMAIL OTP
@login_required
def verify_email_otp(request):

    user = request.user

    print("LOGGED IN USER ID:", user.id)
    print("LOGGED IN USERNAME:", user.username)
    print("LOGGED IN EMAIL:", user.email)

    if request.method == 'POST':

        entered_otp = request.POST.get(
            'otp', ''
        ).strip()

        otp_record = EmailOTP.objects.filter(
            user=user
        ).order_by('-created_at').first()

        if not otp_record:

            messages.error(
                request,
                'OTP not found. Please request a new OTP.'
            )

            return redirect('profile')

        # CHECK OTP EXPIRY
        if timezone.now() - otp_record.created_at > timedelta(minutes=5):

            otp_record.delete()

            messages.error(
                request,
                'OTP expired. Please request a new OTP.'
            )

            return redirect('profile')

        # CHECK OTP
        if otp_record.otp != entered_otp:

            messages.error(
                request,
                'Incorrect OTP. Please try again.'
            )

            return redirect('verify_email_otp')

        email = otp_record.email

        # CHECK DUPLICATE EMAIL
        if User.objects.exclude(id=user.id).filter(email=email).exists():

            messages.error(
                request,
                'This email is already in use.'
            )

            return redirect('profile')

        if User.objects.exclude(id=user.id).filter(username=email).exists():

            messages.error(
                request,
                'This email is already in use.'
            )

            return redirect('profile')

        # UPDATE EMAIL
        user.email = email
        user.username = email
        user.save()

        otp_record.delete()

        messages.success(
            request,
            'Email verified successfully!'
        )

        return redirect('profile')

    return render(
        request,
        'accounts/verify_email_otp.html'
    )


# ADD AND DISPLAY PROJECTS
@login_required
def add_project(request):

    saved_resume, created = Resume.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': f"{request.user.first_name} {request.user.last_name}".strip(),
            'email': request.user.email,
        }
    )

    if request.method == 'POST':

        form = ResumeProjectForm(request.POST)
        if form.is_valid():

            project = form.save(commit=False)
            project.resume = saved_resume
            project.save()

            messages.success(
                request,
                'Project added successfully!'
            )

            return redirect('add_project')

    else:
        form = ResumeProjectForm()

    projects = saved_resume.projects.all()

    return render(
        request,
        'accounts/add_project.html',
        {
            'form': form,
            'projects': projects,
        }
    )

@login_required
def edit_project(request, project_id):

    saved_resume = get_object_or_404(
        Resume,
        user=request.user
    )

    project = get_object_or_404(
        ResumeProject,
        id=project_id,
        resume=saved_resume
    )

    if request.method == 'POST':

        form = ResumeProjectForm(
            request.POST,
            instance=project
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Project updated successfully!'
            )

            return redirect('add_project')

    else:
        form = ResumeProjectForm(instance=project)

    return render(
        request,
        'accounts/edit_project.html',
        {
            'form': form,
            'project': project
        }
    )


# DELETE PROJECT
@login_required
@require_POST
def delete_project(request, project_id):

    saved_resume = get_object_or_404(
        Resume,
        user=request.user
    )

    project = get_object_or_404(
        ResumeProject,
        id=project_id,
        resume=saved_resume
    )

    project.delete()

    messages.success(
        request,
        'Project deleted successfully!'
    )

    return redirect('add_project')


# DOWNLOAD RESUME AS PROFESSIONAL A4 PDF
@login_required
def download_resume_pdf(request):

    buffer = io.BytesIO()

    # Get logged-in user's resume
    saved_resume = get_object_or_404(
        Resume,
        user=request.user
    )

    # A4 PDF document
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Professional Resume",
        author=saved_resume.full_name,
    )

    styles = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "CandidateName",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=26,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=8,
    )

    contact_style = ParagraphStyle(
        "ContactDetails",
        parent=styles["Normal"],
        fontSize=9,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#555555"),
    )

    heading_style = ParagraphStyle(
        "ResumeHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=5,
    )

    body_style = ParagraphStyle(
        "ResumeBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#333333"),
        spaceAfter=5,
    )

    story = []

    # Helper to safely display text
    def safe_text(value):
        return escape(str(value or "")).replace("\n", "<br/>")

    # 1. Candidate name
    story.append(
        Paragraph(
            safe_text(saved_resume.full_name or "Candidate"),
            name_style
        )
    )

    # 2. Contact information
    contact_details = [
        saved_resume.email,
        saved_resume.phone,
        saved_resume.location,
    ]

    contact = " | ".join(
        escape(str(item))
        for item in contact_details
        if item
    )

    if contact:
        story.append(
            Paragraph(contact, contact_style)
        )

    story.append(Spacer(1, 12))

    story.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=colors.HexColor("#17365D")
        )
    )

    # 3. Career Profile
    if saved_resume.bio.strip():

        story.append(
            Paragraph("CAREER PROFILE", heading_style)
        )

        story.append(
            Paragraph(
                safe_text(saved_resume.bio),
                body_style
            )
        )

    # 4. Education
    if saved_resume.education.strip():

        story.append(
            Paragraph("EDUCATION", heading_style)
        )

        story.append(
            Paragraph(
                safe_text(saved_resume.education),
                body_style
            )
        )

    # 5. Technical Skills
    if saved_resume.skills.strip():

        story.append(
            Paragraph("TECHNICAL SKILLS", heading_style)
        )

        story.append(
            Paragraph(
                safe_text(saved_resume.skills),
                body_style
            )
        )

    # 6. Projects
    projects = saved_resume.projects.all()

    if projects.exists():

        story.append(
            Paragraph("PROJECTS", heading_style)
        )

        for project in projects:

            project_content = []

            project_content.append(
                Paragraph(
                    f"<b>{safe_text(project.project_title)}</b>",
                    body_style
                )
            )

            if project.technologies.strip():

                project_content.append(
                    Paragraph(
                        "<b>Technologies:</b> "
                        + safe_text(project.technologies),
                        body_style
                    )
                )

            if project.description.strip():

                project_content.append(
                    Paragraph(
                        safe_text(project.description),
                        body_style
                    )
                )

            story.append(
                KeepTogether(project_content)
            )

            story.append(Spacer(1, 6))

    # Generate PDF
    doc.build(story)

    buffer.seek(0)

    # Professional filename
    safe_name = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        saved_resume.full_name.strip()
    ).strip("_")

    if not safe_name:
        safe_name = "Candidate"

    filename = f"{safe_name}_Resume.pdf"

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=filename,
        content_type="application/pdf"
    )
