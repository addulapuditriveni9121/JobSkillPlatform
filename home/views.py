from datetime import timedelta

from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.models import User
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from jobs.models import Job
from applications.models import Application, Interview, CandidateActivity

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer


def home(request):
    return render(request, 'home/index.html')


@user_passes_test(lambda user: user.is_staff, login_url='login')
def admin_dashboard(request):

    # =====================================
    # BASIC STATISTICS
    # =====================================

    total_candidates = User.objects.filter(
        is_staff=False,
        is_superuser=False
    ).count()

    total_jobs = Job.objects.count()
    total_applications = Application.objects.count()
    total_interviews = Interview.objects.count()

    # =====================================
    # APPLICATION STATUS STATISTICS
    # =====================================

    applied_count = Application.objects.filter(status='applied').count()
    review_count = Application.objects.filter(status='review').count()
    shortlisted_count = Application.objects.filter(status='shortlisted').count()
    interview_count = Application.objects.filter(status='interview').count()
    selected_count = Application.objects.filter(status='selected').count()
    rejected_count = Application.objects.filter(status='rejected').count()

    # =====================================
    # INTERVIEW STATISTICS
    # =====================================

    scheduled_interviews = Interview.objects.filter(status='scheduled').count()
    completed_interviews = Interview.objects.filter(status='completed').count()
    cancelled_interviews = Interview.objects.filter(status='cancelled').count()

    # =====================================
    # MONTHLY APPLICATION ANALYTICS
    # =====================================

    six_months_ago = timezone.now() - timedelta(days=180)

    monthly_applications = (
        Application.objects.filter(applied_at__gte=six_months_ago)
        .annotate(month=TruncMonth('applied_at'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    chart_labels = [
        item['month'].strftime('%b %Y')
        for item in monthly_applications
    ]

    chart_values = [
        item['total']
        for item in monthly_applications
    ]

    # =====================================
    # ADVANCED ANALYTICS FILTERS
    # =====================================

    filtered_applications = (
        Application.objects
        .select_related('user', 'job')
        .all()
    )

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    selected_job = request.GET.get('job', '')
    selected_status = request.GET.get('status', '')
    selected_job_type = request.GET.get('job_type', '')

    filter_error = ''

    start_date_obj = parse_date(start_date) if start_date else None
    end_date_obj = parse_date(end_date) if end_date else None

    if start_date and not start_date_obj:
        filter_error = 'Please enter a valid start date.'

    if end_date and not end_date_obj:
        filter_error = 'Please enter a valid end date.'

    if start_date_obj and end_date_obj and start_date_obj > end_date_obj:
        filter_error = 'Start date cannot be after end date.'

    if not filter_error:
        if start_date_obj:
            filtered_applications = filtered_applications.filter(
                applied_at__date__gte=start_date_obj
            )

        if end_date_obj:
            filtered_applications = filtered_applications.filter(
                applied_at__date__lte=end_date_obj
            )

    # Job filter
    if selected_job:
        if selected_job.isdigit():
            filtered_applications = filtered_applications.filter(
                job_id=int(selected_job)
            )
        else:
            selected_job = ''

    # Application status filter
    valid_statuses = [choice[0] for choice in Application.STATUS_CHOICES]

    if selected_status:
        if selected_status in valid_statuses:
            filtered_applications = filtered_applications.filter(
                status=selected_status
            )
        else:
            selected_status = ''

    # Experience type filter
    valid_job_types = [choice[0] for choice in Job.JOB_TYPE_CHOICES]

    if selected_job_type:
        if selected_job_type in valid_job_types:
            filtered_applications = filtered_applications.filter(
                job__job_type=selected_job_type
            )
        else:
            selected_job_type = ''

    filtered_application_count = filtered_applications.count()

    filtered_applications = filtered_applications.order_by(
        '-applied_at'
    )[:50]

    # =====================================
    # RECENT APPLICATIONS
    # =====================================

    recent_applications = (
        Application.objects
        .select_related('user', 'job')
        .order_by('-applied_at')[:8]
    )

    # =====================================
    # RECENT ACTIVITIES
    # =====================================

    recent_activities = (
        CandidateActivity.objects
        .select_related('application', 'performed_by')
        .order_by('-created_at')[:8]
    )

    # =====================================
    # DATE-WISE APPLICATION REPORTS
    # =====================================

    today = timezone.localdate()

    # Daily report (last 7 days)
    daily_start = today - timedelta(days=6)

    daily_reports = (
        Application.objects.filter(
            applied_at__date__gte=daily_start,
            applied_at__date__lte=today
        )
        .annotate(report_date=TruncDay('applied_at'))
        .values('report_date')
        .annotate(total=Count('id'))
        .order_by('report_date')
    )

    # Weekly report (last 8 weeks)
    weekly_start = today - timedelta(weeks=8)

    weekly_reports = (
        Application.objects.filter(
            applied_at__date__gte=weekly_start,
            applied_at__date__lte=today
        )
        .annotate(report_week=TruncWeek('applied_at'))
        .values('report_week')
        .annotate(total=Count('id'))
        .order_by('report_week')
    )

    # Monthly report (last 12 months)
    monthly_start = today - timedelta(days=365)

    monthly_reports = (
        Application.objects.filter(
            applied_at__date__gte=monthly_start,
            applied_at__date__lte=today
        )
        .annotate(report_month=TruncMonth('applied_at'))
        .values('report_month')
        .annotate(total=Count('id'))
        .order_by('report_month')
    )

    # Status-wise report
    status_reports = (
        Application.objects
        .values('status')
        .annotate(total=Count('id'))
        .order_by('status')
    )

    # Job-wise report
    job_reports = (
        Application.objects
        .values('job__title')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    # =====================================
    # INTERVIEW STATUS REPORT
    # =====================================

    interview_status_reports = (
        Interview.objects
        .values('status')
        .annotate(total=Count('id'))
        .order_by('status')
    )

    # =====================================
    # ADVANCED CHART DATA
    # =====================================

    # 1. Application status doughnut chart
    status_chart_labels = [
        item['status'].title()
        for item in status_reports
    ]

    status_chart_values = [
        item['total']
        for item in status_reports
    ]

    # 2. Job-wise applications bar chart (top 10 jobs)
    top_job_reports = list(job_reports[:10])

    job_chart_labels = [
        item['job__title'] or 'Untitled Job'
        for item in top_job_reports
    ]

    job_chart_values = [
        item['total']
        for item in top_job_reports
    ]

    # 3. Daily applications line chart
    daily_chart_labels = [
        timezone.localtime(item['report_date']).strftime('%d-%m')
        if timezone.is_aware(item['report_date'])
        else item['report_date'].strftime('%d-%m')
        for item in daily_reports
    ]

    daily_chart_values = [
        item['total']
        for item in daily_reports
    ]

    # 4. Interview status pie chart
    interview_chart_labels = [
        item['status'].title()
        for item in interview_status_reports
    ]

    interview_chart_values = [
        item['total']
        for item in interview_status_reports
    ]

    # =====================================
    # CONTEXT
    # =====================================

    context = {
        'total_candidates': total_candidates,
        'total_jobs': total_jobs,
        'total_applications': total_applications,
        'total_interviews': total_interviews,

        'applied_count': applied_count,
        'review_count': review_count,
        'shortlisted_count': shortlisted_count,
        'interview_count': interview_count,
        'selected_count': selected_count,
        'rejected_count': rejected_count,

        'scheduled_interviews': scheduled_interviews,
        'completed_interviews': completed_interviews,
        'cancelled_interviews': cancelled_interviews,

        'chart_labels': chart_labels,
        'chart_values': chart_values,

        'recent_applications': recent_applications,
        'recent_activities': recent_activities,

        # Advanced filters
        'jobs': Job.objects.order_by('title'),
        'status_choices': Application.STATUS_CHOICES,
        'job_type_choices': Job.JOB_TYPE_CHOICES,

        'start_date': start_date,
        'end_date': end_date,
        'selected_job': selected_job,
        'selected_status': selected_status,
        'selected_job_type': selected_job_type,

        'filtered_applications': filtered_applications,
        'filtered_application_count': filtered_application_count,
        'filter_error': filter_error,

        # Date-wise reports
        'daily_reports': daily_reports,
        'weekly_reports': weekly_reports,
        'monthly_reports': monthly_reports,
        'status_reports': status_reports,
        'job_reports': job_reports,

        # Advanced chart data
        'status_chart_labels': status_chart_labels,
        'status_chart_values': status_chart_values,
        'job_chart_labels': job_chart_labels,
        'job_chart_values': job_chart_values,
        'daily_chart_labels': daily_chart_labels,
        'daily_chart_values': daily_chart_values,
        'interview_chart_labels': interview_chart_labels,
        'interview_chart_values': interview_chart_values,
    }

    return render(
        request,
        'home/admin_dashboard.html',
        context
    )


@user_passes_test(lambda user: user.is_staff, login_url='login')
def export_applications_excel(request):

    applications = (
        Application.objects
        .select_related('user', 'job')
        .all()
    )

    # Date filters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    start_date_obj = parse_date(start_date) if start_date else None
    end_date_obj = parse_date(end_date) if end_date else None

    if start_date and not start_date_obj:
        return HttpResponse("Invalid start date.", status=400)

    if end_date and not end_date_obj:
        return HttpResponse("Invalid end date.", status=400)

    if start_date_obj and end_date_obj and start_date_obj > end_date_obj:
        return HttpResponse(
            "Start date cannot be after end date.",
            status=400
        )

    if start_date_obj:
        applications = applications.filter(
            applied_at__date__gte=start_date_obj
        )

    if end_date_obj:
        applications = applications.filter(
            applied_at__date__lte=end_date_obj
        )

    # Job filter
    selected_job = request.GET.get('job', '')

    if selected_job:
        if not selected_job.isdigit():
            return HttpResponse("Invalid job selection.", status=400)

        applications = applications.filter(job_id=int(selected_job))

    # Status filter
    selected_status = request.GET.get('status', '')
    valid_statuses = [choice[0] for choice in Application.STATUS_CHOICES]

    if selected_status:
        if selected_status not in valid_statuses:
            return HttpResponse("Invalid application status.", status=400)

        applications = applications.filter(status=selected_status)

    # Experience filter
    selected_job_type = request.GET.get('job_type', '')
    valid_job_types = [choice[0] for choice in Job.JOB_TYPE_CHOICES]

    if selected_job_type:
        if selected_job_type not in valid_job_types:
            return HttpResponse("Invalid experience type.", status=400)

        applications = applications.filter(job__job_type=selected_job_type)

    applications = applications.order_by('-applied_at')

    # Create workbook
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Applications Report"

    sheet.merge_cells('A1:H1')
    sheet['A1'] = "JobSkillPlatform - Application Report"
    sheet['A1'].font = Font(bold=True, size=16, color="FFFFFF")
    sheet['A1'].fill = PatternFill(
        start_color="263B80",
        end_color="263B80",
        fill_type="solid"
    )
    sheet['A1'].alignment = Alignment(horizontal="center")

    sheet.append([])

    headers = [
        "Application ID",
        "Candidate Name",
        "Email",
        "Phone",
        "Job Title",
        "Experience Type",
        "Application Status",
        "Applied Date"
    ]

    sheet.append(headers)

    for cell in sheet[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="263B80",
            end_color="263B80",
            fill_type="solid"
        )
        cell.alignment = Alignment(horizontal="center")

    for application in applications:
        sheet.append([
            application.id,
            application.full_name or "",
            application.email or "",
            application.phone or "",
            application.job.title,
            application.job.get_job_type_display(),
            application.get_status_display(),
            timezone.localtime(
                application.applied_at
            ).strftime("%d-%m-%Y %I:%M %p")
        ])

    column_widths = {
        'A': 16,
        'B': 25,
        'C': 30,
        'D': 18,
        'E': 28,
        'F': 20,
        'G': 22,
        'H': 25,
    }

    for column, width in column_widths.items():
        sheet.column_dimensions[column].width = width

    sheet.freeze_panes = "A4"
    sheet.auto_filter.ref = f"A3:H{sheet.max_row}"

    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )
    response['Content-Disposition'] = (
        'attachment; filename="applications_report.xlsx"'
    )

    workbook.save(response)
    return response


@user_passes_test(lambda user: user.is_staff, login_url='login')
def export_applications_pdf(request):

    applications = (
        Application.objects
        .select_related('user', 'job')
        .all()
    )

    # Apply the same filters as the Excel export
    start_date_text = request.GET.get('start_date', '')
    end_date_text = request.GET.get('end_date', '')
    selected_job = request.GET.get('job', '')
    selected_status = request.GET.get('status', '')
    selected_job_type = request.GET.get('job_type', '')

    start_date = parse_date(start_date_text) if start_date_text else None
    end_date = parse_date(end_date_text) if end_date_text else None

    if start_date_text and not start_date:
        return HttpResponse("Invalid start date.", status=400)

    if end_date_text and not end_date:
        return HttpResponse("Invalid end date.", status=400)

    if start_date and end_date and start_date > end_date:
        return HttpResponse(
            "Start date cannot be after end date.",
            status=400
        )

    if start_date:
        applications = applications.filter(applied_at__date__gte=start_date)

    if end_date:
        applications = applications.filter(applied_at__date__lte=end_date)

    if selected_job:
        if not selected_job.isdigit():
            return HttpResponse("Invalid job selection.", status=400)
        applications = applications.filter(job_id=int(selected_job))

    valid_statuses = [choice[0] for choice in Application.STATUS_CHOICES]
    if selected_status:
        if selected_status not in valid_statuses:
            return HttpResponse("Invalid application status.", status=400)
        applications = applications.filter(status=selected_status)

    valid_job_types = [choice[0] for choice in Job.JOB_TYPE_CHOICES]
    if selected_job_type:
        if selected_job_type not in valid_job_types:
            return HttpResponse("Invalid experience type.", status=400)
        applications = applications.filter(job__job_type=selected_job_type)

    applications = applications.order_by('-applied_at')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="applications_report.pdf"'
    )

    pdf = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=25,
        bottomMargin=25
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph(
            "JobSkillPlatform - Application Report",
            styles['Title']
        )
    )
    elements.append(Spacer(1, 15))

    data = [[
        "ID",
        "Candidate",
        "Email",
        "Phone",
        "Job",
        "Experience",
        "Status",
        "Applied Date"
    ]]

    for application in applications:
        data.append([
            str(application.id),
            application.full_name or "",
            application.email or "",
            application.phone or "",
            application.job.title,
            application.job.get_job_type_display(),
            application.get_status_display(),
            timezone.localtime(
                application.applied_at
            ).strftime("%d-%m-%Y")
        ])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[35, 100, 125, 75, 110, 75, 75, 75]
    )

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor('#F1F5F9')
        ]),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
    ]))

    elements.append(table)
    pdf.build(elements)

    return response
