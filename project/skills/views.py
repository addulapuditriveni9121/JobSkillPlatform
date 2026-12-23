from django.shortcuts import render

from django.shortcuts import render


def skills_list(request):
    return render(request, 'skills/skills.html')
