from django.contrib.auth.models import User
from applications.models import Application
from jobs.models import Job

names = [
    "Ravi", "Priya", "Rahul", "Sneha", "Arjun",
    "Neha", "Kiran", "Divya", "Rohit", "Pooja",
    "Sai", "Meera", "Abhishek", "Kavya", "Manoj",
    "Harika", "Akash", "Anjali", "Varun", "Keerthi",
    "Sandeep", "Lakshmi", "Teja", "Swathi", "Goutham",
    "Shalini", "Yash", "Madhu", "Tarun", "Nandini",
    "Aditya", "Bhavana", "Chaitanya", "Monika", "Surya",
    "Lavanya", "Ajay", "Preethi", "Karthik", "Mounika",
    "Vamsi", "Sravya", "Pranav", "Deepika", "Nikhil",
    "Sonia", "Krishna", "Ritika", "Anil", "Bharath"
]

jobs = list(Job.objects.filter(title__icontains="Python"))

if not jobs:
    print("No Python jobs found.")
else:
    created_count = 0

    for i, name in enumerate(names):
        username = f"fakecandidate{i+1}"

        user, _ = User.objects.get_or_create(
            username=username,
            defaults={
                "first_name": name,
                "email": f"{username}@example.com"
            }
        )

        job = jobs[i % len(jobs)]

        if Application.objects.filter(user=user, job=job).exists():
            continue

        Application.objects.create(
            user=user,
            job=job,
            full_name=name,
            email=f"{username}@example.com",
            phone="9000000000",
            skills="Python, Django, HTML, CSS, JavaScript, SQL",
            cover_letter="Interested in Full Stack Python Developer job.",
            status="applied"
        )

        created_count += 1

    print("Successfully created:", created_count)
