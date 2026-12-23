from django.urls import path
from .views import skills_list

urlpatterns = [
    path('', skills_list, name='skills'),
]