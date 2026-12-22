# Student Task and Progress Management System

A beginner-friendly **Django + MySQL** web application built with HTML, CSS, JavaScript, Bootstrap 5, Python, and Django MVT architecture.

## 1. Project Folder Structure

```text
Django project/
├── manage.py
├── requirements.txt
├── README.md
├── sql/
│   └── create_database.sql
├── student_task_system/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── tracker/
│   ├── migrations/
│   │   └── 0001_initial.py
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── decorators.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── templates/
│   ├── base.html
│   └── tracker/
│       ├── base_admin.html
│       ├── base_student.html
│       ├── home.html
│       ├── auth/
│       │   └── login.html
│       ├── admin/
│       │   ├── dashboard.html
│       │   ├── reports.html
│       │   ├── student_detail.html
│       │   ├── student_form.html
│       │   ├── student_list.html
│       │   ├── task_assign.html
│       │   ├── task_form.html
│       │   └── task_list.html
│       └── student/
│           ├── dashboard.html
│           ├── profile.html
│           ├── task_detail.html
│           └── tasks.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── script.js
```

## 2. Requirements & Setup

Installed packages (listed in `requirements.txt`):

```powershell
pip install -r requirements.txt
```

- **Django 6.0.2**
- **mysqlclient 2.2.8**
- **MySQL Server 8.0** (or MySQL Workbench 8.0)

## 3. MySQL Database Configuration

1. Make sure **MySQL Server 8.0** is running on your computer.
2. Create the database using MySQL Workbench or the MySQL command line by running [sql/create_database.sql](sql/create_database.sql):

   ```sql
   CREATE DATABASE IF NOT EXISTS student_task_db
       CHARACTER SET utf8mb4
       COLLATE utf8mb4_unicode_ci;
   ```

3. Set your MySQL credentials using environment variables (recommended) **or** edit `DATABASES` in `student_task_system/settings.py`:

   ```powershell
   $env:DB_NAME = "student_task_db"
   $env:DB_USER = "root"
   $env:DB_PASSWORD = "your_mysql_password"
   $env:DB_HOST = "127.0.0.1"
   $env:DB_PORT = "3306"
   ```

   Defaults in `student_task_system/settings.py` are:
   - `NAME`: `student_task_db`
   - `USER`: `root`
   - `PASSWORD`: `""` (empty string — update with your local MySQL root password)
   - `HOST`: `127.0.0.1`
   - `PORT`: `3306`

## 4. Database Migrations

Run these commands from inside `c:\Users\Admin\Desktop\Django project`:

```powershell
python manage.py makemigrations
python manage.py migrate
```

## 5. Create Admin Account

Create a Django superuser (used to sign in to the Admin Panel):

```powershell
python manage.py createsuperuser
```

Enter a username, email address, and password when prompted. Passwords are automatically hashed by Django — never stored in plain text.

## 6. Run the Development Server

```powershell
python manage.py runserver
```

Open your browser and visit:

- **Home / Portal Page**: `http://127.0.0.1:8000/`
- **Admin Login**: `http://127.0.0.1:8000/admin-login/`
- **Student Login**: `http://127.0.0.1:8000/student-login/`
- **Django Built-in Admin**: `http://127.0.0.1:8000/django-admin/`

## 7. Quick Feature Walkthrough

### Admin Panel
- Log in at `/admin-login/` with your superuser account.
- View dashboard metrics: Total Students, Total Tasks, Pending, In Progress, Completed, and overall completion percentage with a doughnut chart.
- Add students from **Add Student** (automatically creates a hashed Django `User` account + `StudentProfile`).
- Create and assign tasks from **Create Task**, or reuse an existing task from **Assign Existing Task**.
- View, search, filter, edit, or delete students and tasks (with confirmation modal).
- View **Progress Reports** with per-student completion bars, stacked bar chart, course/status filters, and print support.

### Student Portal
- Log in at `/student-login/` using the username and password created by the Admin.
- View personal dashboard cards (Total Assigned, Completed, In Progress, Pending) and progress chart.
- Filter tasks by status (`All`, `Pending`, `In Progress`, `Completed`) and update status inline or from the task detail page.
- View read-only personal profile details.

## 8. Security Highlights

- Separate **Admin** and **Student** login pages and role decorators (`@admin_required`, `@student_required`).
- Students are blocked from accessing any `/admin-panel/` URL.
- Students can only query and update their own `StudentProfile` and `TaskAssignment` records (`404` for other students' tasks).
- Inactive students cannot log in.
- CSRF tokens protect all POST forms, including Logout and Delete actions.
- All passwords are stored as cryptographic hashes via Django's authentication system.
- Client-side JavaScript validation + server-side Django Form validation.
