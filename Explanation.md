# Project Explanation & Interview Presentation Guide
> **Presenter:** Student / Candidate  
> **Audience:** Technical Interviewer / Senior Engineer  
> **Project:** Django Authentication & User Management System (Web UI & REST API)

---

## 🎤 1. Student Opening Pitch (Elevator Summary)

> *"Hello! Today I'd like to present the **Django Authentication & User Management System** that I built.*
>
> *This is a **production-ready, dual-interface authentication solution**. I designed it to serve two purposes simultaneously:*
> 1. *A **Server-Side Rendered (SSR) Web Application** built with Django templates, Crispy Forms, and Bootstrap 5 (featuring a dark glassmorphism theme).*
> 2. *A **Decoupled RESTful API** built with Django REST Framework (DRF) and JSON Web Tokens (JWT) for mobile apps or modern single-page applications (React, Vue, Next.js).*
>
> *It features a custom user model using UUIDs, email-based authentication, role-based access control (RBAC), bcrypt password hashing, tokenized email verification, secure password reset, an admin dashboard, and full interactive OpenAPI/Swagger documentation."*

---

## 🏗️ 2. High-Level Architecture

```
                                  ┌───────────────────────────┐
                                  │    Client Request Layer   │
                                  └─────────────┬─────────────┘
                                                │
                       ┌────────────────────────┴────────────────────────┐
                       ▼                                                 ▼
        ┌─────────────────────────────┐                   ┌─────────────────────────────┐
        │   Web Application (SSR)     │                   │     Decoupled REST API      │
        │   Path: /accounts/*         │                   │     Path: /api/v1/*         │
        ├─────────────────────────────┤                   ├─────────────────────────────┤
        │ • Django Views & Forms      │                   │ • DRF API Views             │
        │ • Session-Based Auth        │                   │ • JWT (SimpleJWT) Auth      │
        │ • HTML Templates & CSS      │                   │ • JSON Request/Response     │
        │ • Browser Cookies           │                   │ • Swagger / ReDoc Docs      │
        └──────────────┬──────────────┘                   └──────────────┬──────────────┘
                       │                                                 │
                       └────────────────────────┬────────────────────────┘
                                                │
                                                ▼
                                  ┌───────────────────────────┐
                                  │   Custom User Model DB    │
                                  │  (UUID, Roles, Profile)   │
                                  └───────────────────────────┘
```

---

## 🔑 3. Key Technical Components Explained Simply

### 3.1 Custom User Model (`CustomUser`)
* **File:** [`accounts/models.py`](file:///c:/Users/Rohan%20H%20G/Downloads/intern/django_auth_project/accounts/models.py)
* **Why not default Django User?** The default Django user uses integer IDs (`1`, `2`, `3`) and requires a `username`. In modern applications, users log in using **email**.
* **Key Improvements:**
  * **Email as Username (`USERNAME_FIELD = 'email'`):** Users log in using their email address.
  * **UUID Primary Keys (`id = models.UUIDField`):** Prevents URL enumeration attacks (e.g., guessing `/users/1`, `/users/2`).
  * **Role-Based Access Control (`role` field):** Has explicit `USER` and `ADMIN` roles.
  * **Profile Custom Fields:** Avatar image uploads (`profile_picture`), `bio`, `date_of_birth`, and `is_email_verified`.

### 3.2 Password Hashing (`bcrypt`)
* **File:** [`authproject/settings.py`](file:///c:/Users/Rohan%20H%20G/Downloads/intern/django_auth_project/authproject/settings.py)
* Configured `BCryptSHA256PasswordHasher` as the primary password hasher.
* **Why bcrypt?** bcrypt incorporates salt to protect against rainbow table attacks and has an adjustable work factor to resist brute-force cracking.

### 3.3 Email Authentication Backend (`EmailBackend`)
* **File:** [`accounts/backends.py`](file:///c:/Users/Rohan%20H%20G/Downloads/intern/django_auth_project/accounts/backends.py)
* Custom authentication backend that verifies user credentials using email (case-insensitive) and password.

---

## 🌐 4. Dual-Interface Deep Dive

### Interface 1: Web Application (Template-Based)
* **URL Prefix:** `/accounts/`
* **Authentication Method:** Django Session Engine & Cookies.
* **Views & Forms:** Built using Django Class-Based & Function-Based Views in [`accounts/views.py`](file:///c:/Users/Rohan%20H%20G/Downloads/intern/django_auth_project/accounts/views.py) and Forms in [`accounts/forms.py`](file:///c:/Users/Rohan%20H%20G/Downloads/intern/django_auth_project/accounts/forms.py).
* **Decorators:**
  * `@admin_required`: Restricts pages like `/accounts/admin-panel/` to admins only.
  * `@email_verified_required`: Restricts protected pages until the user verifies their email.
  * `@unauthenticated_required`: Prevents logged-in users from viewing login/register forms.

---

### Interface 2: Decoupled RESTful API
* **URL Prefix:** `/api/v1/`
* **Authentication Method:** **JWT (JSON Web Tokens)** via `djangorestframework-simplejwt`.
* **Sub-Package:** Cleanly isolated in [`accounts/api/`](file:///c:/Users/Rohan%20H%20G/Downloads/intern/django_auth_project/accounts/api/).

#### API Endpoints Table

| Category | Endpoint | HTTP Method | Auth Required | Description |
|---|---|---|---|---|
| **Auth** | `/api/v1/auth/register/` | `POST` | None | User signup & email trigger |
| **Auth** | `/api/v1/auth/login/` | `POST` | None | Authenticate & get Access/Refresh JWT |
| **Auth** | `/api/v1/auth/logout/` | `POST` | JWT Refresh Token | Blacklists refresh token |
| **Auth** | `/api/v1/auth/token/refresh/` | `POST` | JWT Refresh Token | Issue new access token |
| **Email** | `/api/v1/auth/verify-email/` | `POST` / `GET` | Token in URL/body | Activate user account |
| **Email** | `/api/v1/auth/resend-verification/` | `POST` | None | Resend activation link |
| **Password** | `/api/v1/auth/forgot-password/` | `POST` | None | Send password reset email |
| **Password** | `/api/v1/auth/reset-password/` | `POST` | None | Set new password with token |
| **Password** | `/api/v1/auth/change-password/` | `POST` | JWT Access Token | Change current password |
| **Profile** | `/api/v1/users/me/` | `GET` / `PUT` / `PATCH` / `DELETE` | JWT Access Token | View, edit, or delete profile |
| **Admin** | `/api/v1/admin/users/` | `GET` | Admin JWT | List & search users |
| **Admin** | `/api/v1/admin/users/<id>/` | `GET` / `PUT` / `PATCH` / `DELETE` | Admin JWT | Full user CRUD for admin |
| **Admin** | `/api/v1/admin/users/<id>/toggle-role/` | `POST` | Admin JWT | Switch role (user ↔ admin) |
| **Admin** | `/api/v1/admin/users/<id>/toggle-active/` | `POST` | Admin JWT | Enable/Disable user account |

#### Interactive API Docs
* **Swagger UI:** `http://127.0.0.1:8000/api/docs/`
* **ReDoc:** `http://127.0.0.1:8000/api/redoc/`
* **OpenAPI Schema:** `http://127.0.0.1:8000/api/schema/`

---

## 📁 5. Directory Structure Explained Simply

```
django_auth_project/
├── manage.py                   # Django CLI entrypoint
├── requirements.txt             # Project dependencies (Django, DRF, SimpleJWT, bcrypt)
├── README.md                    # Standard usage guide
├── Explanation.md               # Student interview presentation guide (This file)
├── authproject/                 # Core configuration
│   ├── settings.py              # Auth backends, installed apps, JWT settings
│   └── urls.py                  # Main routing (Web, API, and Swagger docs)
├── accounts/                    # Auth & User App
│   ├── models.py                # CustomUser model (UUID, roles)
│   ├── views.py                 # Django Web template views
│   ├── forms.py                 # Crispy web forms
│   ├── backends.py              # Email authentication backend
│   ├── decorators.py            # Route access control decorators
│   ├── tokens.py                # Verification token generation
│   └── api/                     # REST API module
│       ├── serializers.py       # JSON validation & serialization
│       ├── views.py             # DRF API endpoint views
│       ├── permissions.py       # IsAdminUser API permission class
│       └── urls.py              # API endpoint routes (/api/v1/)
├── templates/                   # HTML layout & pages (Login, Admin, Profile, Emails)
└── static/                      # CSS styling & JS scripts
```

---

## 💡 6. Common Interview Questions & Answers (Student Practice)

### Q1: Why did you choose JWT over Session authentication for the API?
> **Answer:** *"Session authentication relies on server-stored sessions and browser cookies, which is great for server-rendered web pages. However, APIs are often consumed by mobile apps or third-party web clients across different domains. JWT provides **stateless authentication**, meaning the server doesn't need to look up session stores on every request. The client sends the token in the `Authorization: Bearer <token>` header."*

### Q2: How do you handle JWT token revocation during Logout?
> **Answer:** *"By default, JWTs are stateless and cannot be invalidated until they expire. To handle secure logout, I integrated `rest_framework_simplejwt.token_blacklist`. When a user hits `/api/v1/auth/logout/`, their refresh token is stored in a database blacklist. Any future attempt to refresh an access token using that refresh token is rejected."*

### Q3: Why did you use UUIDs instead of default auto-incrementing integer IDs?
> **Answer:** *"Sequential IDs like `1, 2, 3` make systems vulnerable to ID enumeration. An attacker could scrape user profiles by incrementing numbers in the URL (`/api/v1/users/1/`). Using 128-bit UUIDs (e.g. `c30a...`) makes IDs cryptographically unpredictable, preventing this vulnerability."*

### Q4: How does Email Verification work under the hood?
> **Answer:** *"When a user registers, we generate a cryptographically signed token using Django's `PasswordResetTokenGenerator` combined with a URL-safe base64 encoding of their user ID (`uidb64`). The link sent to their email looks like `/api/v1/auth/verify-email/<uidb64>/<token>/`. When clicked, the server decodes the UID, verifies the token against the user's secret hash and timestamp, and marks `is_email_verified = True`."*

### Q5: How do you protect Admin endpoints from unauthorized users?
> **Answer:** *"For the Web UI, I wrote custom decorators like `@admin_required`. For the REST API, I implemented a custom DRF permission class called `IsAdminUser` in `accounts/api/permissions.py`. It verifies that `request.user.is_authenticated` is true and `request.user.role == 'admin'` before allowing the request to execute."*

---

## 🚀 7. Quickstart Guide (How to Run & Demonstrate)

1. **Activate Virtual Environment:**
   ```bash
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```
2. **Apply Database Migrations:**
   ```bash
   python manage.py migrate
   ```
3. **Start the Development Server:**
   ```bash
   python manage.py runserver
   ```
4. **Access Interfaces:**
   * Web App: `http://127.0.0.1:8000/`
   * API Documentation (Swagger): `http://127.0.0.1:8000/api/docs/`
