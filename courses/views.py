
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Q
from .models import (
    Course,
    Lesson,
    LessonProgress,
    Quiz,
    QuizAttempt,
    CourseCertificate
)

def courses_list(request):
    courses = Course.objects.all()

    return render(
        request,
        'courses/courses.html',
        {'courses': courses}
    )


def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    lessons = course.lessons.all()

    return render(
        request,
        'courses/course_detail.html',
        {
            'course': course,
            'lessons': lessons
        }
    )


def lesson_detail(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)

    completed = False

    if request.user.is_authenticated:
        completed = LessonProgress.objects.filter(
            user=request.user,
            lesson=lesson,
            completed=True
        ).exists()

    return render(
        request,
        'courses/lesson_detail.html',
        {
            'lesson': lesson,
            'completed': completed
        }
    )


@login_required
def quiz_history(request):
    attempts = QuizAttempt.objects.filter(
        user=request.user
    ).select_related('quiz').order_by('-attempted_at')

    return render(
        request,
        'courses/quiz_history.html',
        {
            'attempts': attempts
        }
    )


@login_required
def mark_lesson_completed(request, lesson_id):
    if request.method == 'POST':
        lesson = get_object_or_404(Lesson, id=lesson_id)

        progress, created = LessonProgress.objects.get_or_create(
            user=request.user,
            lesson=lesson
        )

        progress.completed = True
        progress.completed_at = timezone.now()
        progress.save()

        return redirect('lesson_detail', lesson_id=lesson.id)

    return redirect('courses')


@login_required
def learning_dashboard(request):
    courses = Course.objects.annotate(
        total_lessons=Count('lessons', distinct=True),
        completed_lessons=Count(
            'lessons',
            filter=Q(
                lessons__progress_records__user=request.user,
                lessons__progress_records__completed=True
            ),
            distinct=True
        )
    )

    for course in courses:
        if course.total_lessons > 0:
            course.progress_percentage = round(
                course.completed_lessons / course.total_lessons * 100
            )
        else:
            course.progress_percentage = 0

    return render(
        request,
        'courses/learning_dashboard.html',
        {'courses': courses}
    )


@login_required
def take_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.all()

    if request.method == 'POST':
        score = 0
        total = questions.count()
        results = []

        for question in questions:
            selected = request.POST.get(f'question_{question.id}')
            is_correct = selected == question.correct_answer

            if is_correct:
                score += 1

            option_texts = {
                'A': question.option_a,
                'B': question.option_b,
                'C': question.option_c,
                'D': question.option_d,
            }

            results.append({
                'question': question,
                'selected': selected,
                'selected_text': option_texts.get(selected, 'Not answered'),
                'is_correct': is_correct,
                'correct_answer': question.correct_answer,
                'correct_answer_text': option_texts.get(
                    question.correct_answer
                ),
            })

        percentage = round(score / total * 100) if total else 0

        QuizAttempt.objects.create(
            user=request.user,
            quiz=quiz,
            score=score,
            total_questions=total,
            percentage=percentage
        )

        return render(
            request,
            'courses/quiz_result.html',
            {
                'quiz': quiz,
                'score': score,
                'total': total,
                'percentage': percentage,
                'results': results,
            }
        )

    return render(
        request,
        'courses/take_quiz.html',
        {
            'quiz': quiz,
            'questions': questions,
        }
    )
@login_required
def generate_certificate(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    total_lessons = course.lessons.count()

    completed_lessons = LessonProgress.objects.filter(
        user=request.user,
        lesson__course=course,
        completed=True
    ).count()

    if total_lessons == 0 or completed_lessons != total_lessons:
        return render(
            request,
            'courses/certificate_not_available.html',
            {'course': course}
        )

    certificate, created = CourseCertificate.objects.get_or_create(
        user=request.user,
        course=course,
        defaults={
            'certificate_id': f"CERT-{request.user.id}-{course.id}"
        }
    )

    return render(
        request,
        'courses/certificate.html',
        {
            'course': course,
            'certificate': certificate
        }
    )

def verify_certificate(request):
    certificate = None
    searched = False

    if request.method == 'POST':
        certificate_id = request.POST.get('certificate_id', '').strip()
        searched = True

        if certificate_id:
            certificate = CourseCertificate.objects.filter(
                certificate_id=certificate_id
            ).select_related('user', 'course').first()

    return render(
        request,
        'courses/verify_certificate.html',
        {
            'certificate': certificate,
            'searched': searched
        }
    )

