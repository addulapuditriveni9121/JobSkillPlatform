
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from jobs.models import Job
from accounts.models import Profile


@login_required
def recommended_jobs(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    user_skills = {
        skill.strip().lower()
        for skill in (profile.skills or "").split(",")
        if skill.strip()
    }

    user_education = (profile.education or "").strip().lower()
    user_location = (profile.location or "").strip().lower()

    jobs = Job.objects.all()
    recommendations = []

    for job in jobs:

        job_skills = {
            skill.strip().lower()
            for skill in (job.skills or "").split(",")
            if skill.strip()
        }

        matched_skills = user_skills.intersection(job_skills)
        missing_skills = job_skills - user_skills

        # Skills score: 60%
        skill_percentage = (
            len(matched_skills) / len(job_skills) * 100
        ) if job_skills else 0

        # Education score: 25%
        education_match = bool(
            user_education
            and user_education in job.title.lower()
        )

        # Location score: 15%
        location_match = bool(
            user_location
            and user_location in (job.location or "").lower()
        )

        # Overall score
        recommendation_score = (
            skill_percentage * 0.60
            + (25 if education_match else 0)
            + (15 if location_match else 0)
        )

        if matched_skills or education_match or location_match:

            recommendations.append({
                "job": job,
                "matched_skills": sorted(matched_skills),
                "missing_skills": sorted(missing_skills),
                "match_count": len(matched_skills),
                "skill_percentage": round(skill_percentage),
                "education_match": education_match,
                "location_match": location_match,
                "match_percentage": round(recommendation_score),
            })

    recommendations.sort(
        key=lambda x: x["match_percentage"],
        reverse=True
    )

    return render(
        request,
        "recommendations/recommended_jobs.html",
        {
            "recommended_jobs": recommendations,
            "profile": profile
        }
    )
