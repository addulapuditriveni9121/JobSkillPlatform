from django.urls import path
from .views import recommended_jobs

urlpatterns = [
    path('', recommended_jobs, name='recommended_jobs'),
]