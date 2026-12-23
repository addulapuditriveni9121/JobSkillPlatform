from django.urls import path
from .views import (
    login_view,
    register_view,
    logout_view,
    profile,
    resume,
    verify_email_otp,
    add_project,
    edit_project,
    delete_project,
    download_resume_pdf,
)

urlpatterns = [
    path('', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),
    path('profile/', profile, name='profile'),
    path('resume/', resume, name='resume'),
    path('verify-email-otp/', verify_email_otp, name='verify_email_otp'),
    path('add-project/', add_project, name='add_project'),
    path('edit-projcet/<int:project_id>/', edit_project, name='edit_project'),
    path('delete-projcet/<int:project_id>/', delete_project, name='delete_project'),
    path('resume/download/', download_resume_pdf, name='download_resume_pdf'),
]