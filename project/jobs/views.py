from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from .models import Job, SavedJob
from django.views.decorators.http import require_POST

def jobs_list(request):
    jobs = Job.objects.all()

    # 1. Search
    search_query = request.GET.get('q', '').strip()

    if search_query:
        jobs = jobs.filter(
            Q(title__icontains=search_query) |
            Q(company__icontains=search_query) |
            Q(skills__icontains=search_query)
        )

    # 2. Location filter
    location = request.GET.get('location', '').strip()

    if location:
        jobs = jobs.filter(location__icontains=location)

    # 3. Experience filter
    experience = request.GET.get('experience', '').strip()

    if experience:
        jobs = jobs.filter(experience__icontains=experience)

    # 4. Job type filter
    job_type = request.GET.get('job_type', '').strip()

    if job_type:
        jobs = jobs.filter(job_type=job_type)

    # 5. Skills filter
    skills = request.GET.get('skills', '').strip()

    if skills:
        jobs = jobs.filter(skills__icontains=skills)

    jobs = jobs.order_by('-id')

    # 6. Get saved job IDs
    saved_job_ids = []

    if request.user.is_authenticated:
        saved_job_ids = list(
            SavedJob.objects.filter(
                user=request.user
            ).values_list('job_id', flat=True)
        )

    return render(request, 'jobs/jobs.html', {
        'jobs': jobs,
        'search_query': search_query,
        'location': location,
        'experience': experience,
        'job_type': job_type,
        'skills': skills,
        'saved_job_ids': saved_job_ids,
    })


def fresher_jobs(request):
    jobs = Job.objects.filter(job_type='fresher')

    return render(request, 'jobs/fresher_jobs.html', {
        'jobs': jobs
    })


def experienced_jobs(request):
    jobs = Job.objects.filter(job_type='experienced')

    return render(request, 'jobs/experienced_jobs.html', {
        'jobs': jobs
    })

@login_required
@require_POST
def save_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    SavedJob.objects.get_or_create(
        user=request.user,
        job=job
    )

    return redirect(request.META.get('HTTP_REFERER', '/jobs/'))

@login_required
@require_POST
def unsave_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    SavedJob.objects.filter(
        user=request.user,
        job=job
    ).delete()

    return redirect(request.META.get('HTTP_REFERER', '/jobs/'))
@login_required
def saved_jobs(request):

    saved_jobs = SavedJob.objects.filter(
        user=request.user
    ).select_related('job').order_by('-created_at')

    return render(request, 'jobs/saved_jobs.html', {
        'saved_jobs': saved_jobs,
    })