from django.urls import path

from .views import (
    courses_list,
    course_detail,
    lesson_detail,
    mark_lesson_completed,
    learning_dashboard,
    take_quiz,
    quiz_history,
    generate_certificate,
    verify_certificate
)

urlpatterns = [
    path('', courses_list, name='courses'),
    path('<int:course_id>/', course_detail, name='course_detail'),
    path('lesson/<int:lesson_id>/', lesson_detail, name='lesson_detail'),
    path('lesson/<int:lesson_id>/complete/', mark_lesson_completed, name='mark_lesson_completed'),
    path('dashboard/', learning_dashboard, name='learning_dashboard'),
    path('quiz/<int:quiz_id>/', take_quiz, name='take_quiz'),
    path('quiz-history/', quiz_history, name='quiz_history'),
    path(
        'certificate/<int:course_id>/',
        generate_certificate,
        name='generate_certificate'
    ),
    path(
        'verify-certificate/',
        verify_certificate,
        name='verify_certificate'
    ),
]