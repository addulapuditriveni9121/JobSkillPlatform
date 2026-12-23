from .views import export_applications_excel
from django.urls import path

urlpatterns = [
    path(
        'export/excel/',
        export_applications_excel,
        name='export_applications_excel'
    ),
]
