from django.urls import path
from . import views

urlpatterns = [
    path('', views.jobs_list, name='jobs_list'),
    path('fresher/', views.fresher_jobs, name='fresher_jobs'),
    path('experienced/', views.experienced_jobs, name='experienced_jobs'),
    path('save/<int:job_id>/', views.save_job, name='save_job'),
    path('unsave/<int:job_id>/', views.unsave_job, name='unsave_job'),
    path('saved/', views.saved_jobs, name='saved_jobs'),
]