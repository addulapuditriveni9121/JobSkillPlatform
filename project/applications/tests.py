
from django.test import TestCase
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from datetime import date, time

from jobs.models import Job
from .models import (
    Application,
    ApplicationStatusHistory,
    Interview,
    RecruiterNote,
    CandidateActivity,
)


class ApplicationModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="candidate@gmail.com",
            email="candidate@gmail.com",
            password="Test@123"
        )

        self.job = Job.objects.create(
            title="Python Developer",
            company="ABC Technologies",
            location="Hyderabad",
            salary="4-6 LPA",
            skills="Python, Django, SQL",
            description="Python developer position."
        )

        self.application = Application.objects.create(
            user=self.user,
            job=self.job,
            full_name="Test Candidate",
            email="candidate@gmail.com",
            phone="9876543210",
            skills="Python, Django"
        )

    def test_application_creation(self):
        self.assertEqual(Application.objects.count(), 1)

    def test_default_application_status(self):
        self.assertEqual(self.application.status, "applied")

    def test_application_string(self):
        self.assertEqual(
            str(self.application),
            "Test Candidate - Python Developer"
        )


class ApplicationStatusHistoryTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="history@gmail.com",
            password="Test@123"
        )
        self.job = Job.objects.create(
            title="Django Developer",
            company="ABC",
            location="Hyderabad",
            salary="4 LPA",
            description="Django role."
        )
        self.application = Application.objects.create(
            user=self.user,
            job=self.job,
            full_name="History Candidate",
            email="history@gmail.com",
            phone="9876543210",
            skills="Python"
        )

    def test_status_history_creation(self):
        history = ApplicationStatusHistory.objects.create(
            application=self.application,
            status="shortlisted"
        )
        self.assertEqual(history.status, "shortlisted")
        self.assertEqual(self.application.status_history.count(), 1)


class InterviewModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="interview@gmail.com",
            password="Test@123"
        )
        self.job = Job.objects.create(
            title="Python Developer",
            company="ABC",
            location="Hyderabad",
            salary="5 LPA",
            description="Python role."
        )
        self.application = Application.objects.create(
            user=self.user,
            job=self.job,
            full_name="Interview Candidate",
            email="interview@gmail.com",
            phone="9876543210",
            skills="Python"
        )

    def create_interview(self, **kwargs):
        defaults = {
            "application": self.application,
            "interview_date": date(2027, 1, 15),
            "interview_time": time(10, 30),
            "interview_mode": "online",
        }
        defaults.update(kwargs)
        return Interview.objects.create(**defaults)

    def test_interview_creation(self):
        interview = self.create_interview()
        self.assertEqual(interview.status, "scheduled")
        self.assertEqual(interview.interview_result, "pending")
        self.assertEqual(interview.attendance_response, "pending")

    def test_overall_score(self):
        interview = self.create_interview(
            technical_score=8,
            communication_score=9,
            problem_solving_score=7
        )
        self.assertEqual(interview.overall_score, 8.0)

    def test_performance_rating(self):
        interview = self.create_interview(
            technical_score=9,
            communication_score=9,
            problem_solving_score=9
        )
        self.assertEqual(interview.performance_rating, "Excellent")

    def test_pending_performance_rating(self):
        interview = self.create_interview()
        self.assertEqual(interview.performance_rating, "Pending")

    def test_duplicate_interview_slot_not_allowed(self):
        self.create_interview()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_interview()


class RecruiterNoteTest(TestCase):

    def test_recruiter_note_creation(self):
        user = User.objects.create_user(
            username="recruiter@gmail.com",
            password="Test@123"
        )
        candidate = User.objects.create_user(
            username="note_candidate@gmail.com",
            password="Test@123"
        )
        job = Job.objects.create(
            title="Python Developer",
            company="ABC",
            location="Hyderabad",
            salary="5 LPA",
            description="Python role."
        )
        application = Application.objects.create(
            user=candidate,
            job=job,
            full_name="Note Candidate",
            email="note_candidate@gmail.com",
            phone="9876543210",
            skills="Python"
        )

        note = RecruiterNote.objects.create(
            application=application,
            recruiter=user,
            note="Good Python knowledge."
        )

        self.assertEqual(note.note, "Good Python knowledge.")
        self.assertEqual(application.recruiter_notes.count(), 1)


class CandidateActivityTest(TestCase):

    def test_candidate_activity_creation(self):
        user = User.objects.create_user(
            username="activity@gmail.com",
            password="Test@123"
        )
        job = Job.objects.create(
            title="Python Developer",
            company="ABC",
            location="Hyderabad",
            salary="5 LPA",
            description="Python role."
        )
        application = Application.objects.create(
            user=user,
            job=job,
            full_name="Activity Candidate",
            email="activity@gmail.com",
            phone="9876543210",
            skills="Python"
        )

        activity = CandidateActivity.objects.create(
            application=application,
            activity_type="reviewed",
            description="Application reviewed."
        )

        self.assertEqual(activity.activity_type, "reviewed")
        self.assertEqual(application.activities.count(), 1)

