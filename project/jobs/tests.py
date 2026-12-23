
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import Job, SavedJob

User = get_user_model()


class SavedJobTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='Test@12345'
        )

        self.job = Job.objects.create(
            title='Python Developer',
            company='ABC Technologies',
            location='Hyderabad',
            salary='4-6 LPA',
            skills='Python, Django, SQL',
            experience='0-2 Years',
            job_type='fresher',
            description='Python Developer fresher job.'
        )

        self.client.login(
            username='testuser',
            password='Test@12345'
        )

    def test_save_job(self):
        response = self.client.post(
            reverse('save_job', args=[self.job.id])
        )

        self.assertEqual(SavedJob.objects.count(), 1)
        self.assertTrue(
            SavedJob.objects.filter(
                user=self.user,
                job=self.job
            ).exists()
        )

    def test_duplicate_saved_job(self):
        self.client.post(
            reverse('save_job', args=[self.job.id])
        )

        self.client.post(
            reverse('save_job', args=[self.job.id])
        )

        self.assertEqual(SavedJob.objects.count(), 1)

    def test_unsave_job(self):
        SavedJob.objects.create(
            user=self.user,
            job=self.job
        )

        response = self.client.post(
            reverse('unsave_job', args=[self.job.id])
        )

        self.assertFalse(
            SavedJob.objects.filter(
                user=self.user,
                job=self.job
            ).exists()
        )

    def test_saved_jobs_page(self):
        SavedJob.objects.create(
            user=self.user,
            job=self.job
        )

        response = self.client.get(
            reverse('saved_jobs')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Python Developer')

    def test_jobs_list_displays_saved_job(self):
        SavedJob.objects.create(
            user=self.user,
            job=self.job
        )

        response = self.client.get(
            reverse('jobs_list')
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.job.id, response.context['saved_job_ids'])
