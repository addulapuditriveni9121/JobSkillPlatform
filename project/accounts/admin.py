from django.contrib import admin
from .models import Profile, Resume


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'location', 'education')
    search_fields = ('user__username', 'phone', 'location')


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'template')
    search_fields = ('full_name', 'email')
