from django.urls import path
from . import views
from .views import apply_job, my_applications, track_application, interview_report

urlpatterns = [
    path('dashboard/',
         views.dashboard,
         name='dashboard'),

    path('my-applications/',
         my_applications,
         name='my_applications'),

    path(
        'track/<int:application_id>/',
        track_application,
        name='track_application'
    ),

    path('<int:job_id>/',
         apply_job, name='apply_job'),

    path(
        'interview/<int:application_id>/',
        views.interview_details,
        name='interview_details'
    ),
    path(
        'interview-response/<int:application_id>/',
        views.interview_details,
        name='interview_response'
    ),
    path(
        'interview/<int:interview_id>/confirm/',
        views.confirm_interview,
        name='confirm_interview'
    ),

    path(
        'interview/<int:interview_id>/decline/',
        views.decline_interview,
        name='decline_interview'
    ),
    path(
        'interview/<int:interview_id>/report/',
        views.interview_report,
        name='interview_report'
    ),
    path(
        'recruitment-analytics/',
        views.recruitment_analytics,
        name='recruitment_analytics'
    ),
    path(
        'candidate-search/',
        views.candidate_search,
        name='candidate_search'
    ),
    path(
        'candidate/<int:application_id>/profile/',
        views.candidate_profile_preview,
        name='candidate_profile_preview'
    ),
    path(
        'candidates/bulk-action/',
        views.bulk_candidate_action,
        name='bulk_candidate_action'
    ),
    path(
        "recruiter-notes/<int:application_id>/",
        views.recruiter_notes,
        name="recruiter_notes"
    ),

    path(
        "recruiter-notes/edit/<int:note_id>/",
        views.edit_recruiter_note,
        name="edit_recruiter_note"
    ),

    path(
        "recruiter-notes/delete/<int:note_id>/",
        views.delete_recruiter_note,
        name="delete_recruiter_note"
    ),
    path(
        "candidate-activity/<int:application_id>/",
        views.candidate_activity,
        name="candidate_activity"
    ),
    path(
        'apply/<int:job_id>/',
        views.apply_job,
        name='apply_job'
    ),
]
