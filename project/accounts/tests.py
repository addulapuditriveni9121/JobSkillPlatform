from django.test import TestCase
from django.contrib.auth.models import User
from accounts.models import Profile, Resume, ResumeProject, EmailOTP

class UserRegistrationTest(TestCase):

    def test_user_creation(self):
        user = User.objects.create_user(
            username="testuser",
            email="testuser@gmail.com",
            password="Test@12345"
        )

        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "testuser@gmail.com")
        self.assertTrue(
            user.check_password("Test@12345")
        )

    def test_user_login(self):
        User.objects.create_user(
            username="loginuser",
            password="Test@12345"
        )

        result = self.client.login(
            username="loginuser",
            password="Test@12345"
        )

        self.assertTrue(result)

    def test_invalid_login(self):
        result = self.client.login(
            username="wronguser",
            password="Wrong@123"
        )

        self.assertFalse(result)

    def test_user_logout(self):
        user = User.objects.create_user(
            username="logoutuser",
            password="Test@12345"
        )

        self.client.force_login(user)
        self.client.logout()

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

class ProfileModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="profileuser@gmail.com",
            email="profileuser@gmail.com",
            password="Test@12345"
        )

    def test_profile_creation(self):
        profile = Profile.objects.create(
            user=self.user,
            phone="9876543210",
            skills="Python, Django, SQL",
            location="Hyderabad",
            education="B.Tech",
            bio="Python developer"
        )

        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.phone, "9876543210")
        self.assertEqual(profile.location, "Hyderabad")

    def test_profile_empty_fields(self):
        profile = Profile.objects.create(user=self.user)

        self.assertEqual(profile.skills, "")
        self.assertEqual(profile.bio, "")


class ResumeModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="resumeuser@gmail.com",
            email="resumeuser@gmail.com",
            password="Test@12345"
        )

    def test_resume_creation(self):
        resume = Resume.objects.create(
            user=self.user,
            full_name="Test Candidate",
            email="resumeuser@gmail.com",
            phone="9876543210",
            location="Hyderabad",
            education="B.Tech",
            skills="Python, Django, SQL",
            bio="I am a Python developer.",
            template="simple"
        )

        self.assertEqual(resume.full_name, "Test Candidate")
        self.assertEqual(resume.template, "simple")

    def test_modern_resume_template(self):
        resume = Resume.objects.create(
            user=self.user,
            full_name="Test Candidate",
            email=self.user.email,
            template="modern"
        )

        self.assertEqual(resume.template, "modern")

    def test_default_resume_template(self):
        resume = Resume.objects.create(
            user=self.user,
            full_name="Test Candidate",
            email=self.user.email
        )

        self.assertEqual(resume.template, "simple")


class ResumeProjectModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="projectuser@gmail.com",
            email="projectuser@gmail.com",
            password="Test@12345"
        )

        self.resume = Resume.objects.create(
            user=self.user,
            full_name="Project Candidate",
            email=self.user.email
        )

    def test_project_creation(self):
        project = ResumeProject.objects.create(
            resume=self.resume,
            project_title="Job Portal",
            technologies="Python, Django, SQLite",
            description="A job portal developed using Django."
        )

        self.assertEqual(project.project_title, "Job Portal")
        self.assertEqual(project.resume, self.resume)

    def test_multiple_projects(self):
        ResumeProject.objects.create(
            resume=self.resume,
            project_title="Project A",
            technologies="Python",
            description="First project"
        )

        ResumeProject.objects.create(
            resume=self.resume,
            project_title="Project B",
            technologies="Django",
            description="Second project"
        )

        self.assertEqual(self.resume.projects.count(), 2)

    def test_project_ordering(self):
        first = ResumeProject.objects.create(
            resume=self.resume,
            project_title="First Project",
            description="First"
        )

        second = ResumeProject.objects.create(
            resume=self.resume,
            project_title="Second Project",
            description="Second"
        )

        projects = list(self.resume.projects.all())

        self.assertEqual(projects[0], first)
        self.assertEqual(projects[1], second)

    def test_project_deletion(self):
        project = ResumeProject.objects.create(
            resume=self.resume,
            project_title="Delete Project",
            description="Testing deletion"
        )

        project.delete()

        self.assertEqual(self.resume.projects.count(), 0)


class EmailOTPModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="otpuser@gmail.com",
            email="otpuser@gmail.com",
            password="Test@12345"
        )

    def test_otp_creation(self):
        otp = EmailOTP.objects.create(
            user=self.user,
            email="otpuser@gmail.com",
            otp="123456"
        )

        self.assertEqual(otp.otp, "123456")
        self.assertEqual(otp.user, self.user)

    def test_multiple_otps_for_user(self):
        EmailOTP.objects.create(
            user=self.user,
            email="otpuser@gmail.com",
            otp="111111"
        )

        EmailOTP.objects.create(
            user=self.user,
            email="otpuser@gmail.com",
            otp="222222"
        )

        self.assertEqual(
            EmailOTP.objects.filter(user=self.user).count(),
            2
        )

