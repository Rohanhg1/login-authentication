# Django Authentication System

A **production-ready**, full-featured authentication system built with Django, Bootstrap 5, and bcrypt password hashing. Features a premium dark glassmorphism UI with role-based access control.

---

## Features

| Feature | Description |
|---|---|
| **Registration** | User signup with real-time form validation |
| **Login / Logout** | Email-based authentication with session management |
| **Forgot Password** | Token-based password reset via email |
| **Reset Password** | Secure password reset with expiring tokens |
| **Email Verification** | Token-based email verification with resend option |
| **Change Password** | In-app password change for authenticated users |
| **User Profile** | Detailed profile page with personal info |
| **Edit Profile** | Update profile with picture upload support |
| **Admin Panel** | Custom admin dashboard for user management |
| **Role-Based Auth** | Admin and User roles with access decorators |
| **Protected Pages** | Pages requiring email verification |
| **Session Auth** | Secure session-based authentication |
| **Password Hashing** | bcrypt (BCryptSHA256) as primary hasher |
| **Form Validation** | Server-side + real-time client-side validation |
| **Responsive UI** | Mobile-first Bootstrap 5 dark theme |
| **Error Handling** | Custom 403, 404, 500 error pages |

---

## Tech Stack

- **Backend:** Django 5.1, Python 3.10+
- **Frontend:** Bootstrap 5.3, HTML5, CSS3, JavaScript
- **Database:** SQLite (default) / PostgreSQL (configurable)
- **Password Hashing:** bcrypt via `BCryptSHA256PasswordHasher`
- **Forms:** django-crispy-forms + crispy-bootstrap5
- **Auth Backend:** Custom `EmailBackend` for email-based login

---

## Project Structure

```
django_auth_project/
├── manage.py
├── requirements.txt
├── .env / .env.example
├── README.md
├── authproject/              # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/                 # Auth app
│   ├── models.py             # Custom User model (UUID, roles, profile)
│   ├── views.py              # All auth views
│   ├── urls.py               # URL routing
│   ├── forms.py              # Registration, login, profile forms
│   ├── admin.py              # Django admin configuration
│   ├── backends.py           # Email authentication backend
│   ├── decorators.py         # Access control decorators
│   ├── tokens.py             # Email verification token generator
│   └── apps.py
├── templates/                # HTML templates
│   ├── base.html
│   ├── accounts/
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   ├── profile.html
│   │   ├── edit_profile.html
│   │   ├── change_password.html
│   │   ├── forgot_password.html
│   │   ├── reset_password.html
│   │   ├── email_verified.html
│   │   ├── protected.html
│   │   └── admin_panel.html
│   ├── emails/
│   │   ├── verification_email.html
│   │   └── password_reset_email.html
│   └── errors/
│       ├── 403.html
│       ├── 404.html
│       └── 500.html
└── static/
    ├── css/style.css
    └── js/main.js
```

---

## Installation & Setup

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)

### Step 1: Clone / Navigate to Project
```bash
cd django_auth_project
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment
```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your settings (SECRET_KEY, email config, etc.)
```

### Step 5: Run Migrations
```bash
python manage.py makemigrations accounts
python manage.py migrate
```

### Step 6: Create Superuser (Admin)
```bash
python manage.py createsuperuser
```
Follow the prompts to create an admin account.

### Step 7: Create Media Directory
```bash
mkdir media/profile_pics
```

### Step 8: Run Development Server
```bash
python manage.py runserver
```

Visit **http://127.0.0.1:8000** in your browser.

---

## Usage

### URLs

| URL | Description |
|---|---|
| `/` | Redirects to dashboard or login |
| `/accounts/register/` | User registration |
| `/accounts/login/` | User login |
| `/accounts/logout/` | User logout |
| `/accounts/dashboard/` | User dashboard |
| `/accounts/profile/` | View profile |
| `/accounts/profile/edit/` | Edit profile |
| `/accounts/change-password/` | Change password |
| `/accounts/forgot-password/` | Request password reset |
| `/accounts/protected/` | Protected page (verified email required) |
| `/accounts/admin-panel/` | Admin user management panel |
| `/admin/` | Django built-in admin |

### Email Configuration

By default, emails are printed to the console (`ConsoleEmailBackend`). For production SMTP:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### PostgreSQL Configuration

To use PostgreSQL instead of SQLite:

```env
DATABASE_ENGINE=django.db.backends.postgresql
DATABASE_NAME=django_auth_db
DATABASE_USER=your_user
DATABASE_PASSWORD=your_password
DATABASE_HOST=localhost
DATABASE_PORT=5432
```

---

## Role-Based Access

| Role | Access |
|---|---|
| **User** | Dashboard, Profile, Protected Page (if verified) |
| **Admin** | All User access + Admin Panel + User Management |

Custom decorators available:
- `@admin_required` — Restricts to admin users
- `@email_verified_required` — Requires verified email
- `@unauthenticated_required` — Guest-only pages (login, register)

---

## Security Features

- **bcrypt** password hashing (BCryptSHA256)
- CSRF protection on all forms
- Session-based authentication with secure cookies
- Token-based email verification and password reset
- XSS and clickjacking protection headers
- Input validation on both client and server side

---

## License

This project is open-source and available for educational and production use.
