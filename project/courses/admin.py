from django.contrib import admin
from .models import (
    Course,
    Lesson,
    LessonProgress,
    Quiz,
    Question,
    QuizAttempt,
    CourseCertificate
)

class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'skills', 'job_roles')
    search_fields = ('title', 'skills')
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order')
    list_filter = ('course',)
    search_fields = ('title',)


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'lesson', 'completed', 'completed_at')
    list_filter = ('completed',)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'lesson')
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('question_text', 'quiz', 'correct_answer')
@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'quiz',
        'score',
        'total_questions',
        'percentage',
        'attempted_at'
    )
    list_filter = ('quiz', 'attempted_at')
    search_fields = ('user__username', 'quiz__title')
@admin.register(CourseCertificate)
class CourseCertificateAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'course',
        'certificate_id',
        'issued_at'
    )
    list_filter = ('course', 'issued_at')
    search_fields = (
        'user__username',
        'course__title',
        'certificate_id'
    )
