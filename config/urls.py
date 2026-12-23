"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from home.views import (
    home,
    admin_dashboard,
    export_applications_excel,
    export_applications_pdf,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),

    path('jobs/', include('jobs.urls')),
    path('courses/', include('courses.urls')),
    path('login/', include('accounts.urls')),
    path('skills/', include('skills.urls')),
    path('apply/', include('applications.urls')),
    path('recommendations/', include('recommendations.urls')),

    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),

    path('export/excel/', export_applications_excel, name='export_applications_excel'),
    path('export/pdf/', export_applications_pdf, name='export_applications_pdf'),

    path('', include('home.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
