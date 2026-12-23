\# JobSkillPlatform



A Django-based Job Portal and Skill Management Platform designed to connect job seekers with recruiters and help candidates manage their career opportunities.



\## Project Overview



JobSkillPlatform provides a platform where candidates can create profiles, build resumes, explore job opportunities, apply for jobs, and track their applications. Recruiters can manage job applications and candidate selection activities.



\## Features



\### Candidate Module

\- User registration and login

\- Email OTP verification

\- Candidate profile management

\- Resume upload and resume builder

\- Resume quality analysis

\- Job search and filtering

\- Save jobs for later

\- Apply for jobs

\- Track application status



\### Recruiter Module

\- Recruiter dashboard

\- Candidate search

\- Application management

\- Shortlisting and rejection

\- Interview management

\- Excel and PDF reports



\## Technologies Used



\- Python

\- Django

\- HTML

\- CSS

\- Bootstrap

\- JavaScript

\- SQLite

\- Pillow

\- ReportLab

\- OpenPyXL



\## Project Structure



```text

JobSkillPlatform/

├── accounts/

├── applications/

├── config/

├── courses/

├── home/

├── jobs/

├── recommendations/

├── skills/

├── templates/

├── manage.py

├── requirements.txt

├── README.md

└── .gitignore

```



\## Installation and Setup



1\. Clone the repository:



```bash

git clone https://github.com/addulapuditriveni9121/JobSkillPlatform.git

```



2\. Navigate to the project directory:



```bash

cd JobSkillPlatform

```



3\. Create a virtual environment:



```bash

python -m venv venv

```



4\. Activate the virtual environment:



Windows:



```bash

venv\\Scripts\\activate

```



5\. Install dependencies:



```bash

pip install -r requirements.txt

```



6\. Apply database migrations:



```bash

python manage.py migrate

```



7\. Start the development server:



```bash

python manage.py runserver

```



8\. Open in your browser:



http://127.0.0.1:8000/



\## Developer



\*\*Triveni Addulapudi\*\*



GitHub: https://github.com/addulapuditriveni9121



\## Project Status



Developed as a Python and Django web application.



