# CareerConnect AI

Campus placement portal with AI resume screening, job recommendation and candidate ranking.
Stack: Django, MySQL, Bootstrap 5, spaCy, pdfplumber, pandas, scikit-learn.

## 1. Installation (Windows PowerShell)

```powershell
git clone <your-repo-url> CareerConnect
cd CareerConnect
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
copy .env.example .env        # then edit .env
```

Create the database (MySQL):

```sql
CREATE DATABASE careerconnect_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Build the schema and seed data:

```powershell
python manage.py migrate
python manage.py seed_skills
python manage.py seed_demo_data      # optional sample users, jobs, applications
python manage.py createsuperuser     # or use admin@careerconnect.demo / Demo@12345 from the demo data
python manage.py runserver
```

Demo logins (password `Demo@12345`): `admin@careerconnect.demo`, `hr@technova.demo`, `aarav@student.demo`.

## 2. Testing

Automated tests (needs a MySQL user allowed to create `test_careerconnect_db`):

```powershell
python manage.py test
```

Manual checklist:
1. Register a student and a company; company cannot log in until the admin approves it.
2. Student: complete profile, upload a text-based PDF resume, check extracted skills.
3. Company: post a job (min CGPA, departments, skills); student below the CGPA sees "Not eligible".
4. Student applies; company ranks candidates, shortlists, schedules an interview.
5. Student sees status history, interview details and notifications; emails print in the console.
6. Admin: approve companies, view reports, export CSV, send an announcement, change settings.
7. Resize the browser to phone width (about 375 px) on every page: tables scroll, sidebar stacks, nothing overflows.
8. Open another role's URLs while logged in (for example a student opening /company/dashboard/): you are redirected.

## 3. Deployment guide (Linux server, Ubuntu)

1. Install: `sudo apt install python3-venv python3-dev default-libmysqlclient-dev build-essential pkg-config mysql-server nginx`.
2. Create the MySQL database and a dedicated user with privileges on it only.
3. Clone the project, create the venv, run `pip install -r requirements.txt` and `python -m spacy download en_core_web_sm`.
4. Create `.env` with `DEBUG=False`, a new long `SECRET_KEY`, your `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS=https://yourdomain.com`, production DB credentials and the SMTP email settings (`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`; for Gmail use an app password).
5. `python manage.py migrate`, `python manage.py seed_skills`, `python manage.py collectstatic --noinput`, `python manage.py createsuperuser`.
6. Run with gunicorn under systemd, for example `gunicorn careerconnect.wsgi:application --bind 127.0.0.1:8000 --workers 3`.
7. Put nginx in front as a reverse proxy to port 8000 (send `X-Forwarded-Proto`), and enable HTTPS with Let's Encrypt (`certbot --nginx`).
8. Keep `private_media/` (resumes) outside the web root, back it up with the database, and never serve it directly from nginx. Resumes are only served by the protected download view.
9. For several workers, configure a shared cache (Redis or database cache) so login throttling is shared.

## 4. Notes and limits

- Resume processing runs inside the upload request (fine for 1 to 10 page PDFs). Scanned image PDFs need OCR, which is not included, and are rejected with a clear message.
- Skills are detected only if they exist in the skill database (`seed_skills`, My Skills, or job postings add new ones).
- Match % = matched required skills / total required skills x 100. Eligibility is a separate mandatory filter. TF-IDF similarity is only a tie-breaker.
- AI ranking assists recruiters and never makes hiring decisions.