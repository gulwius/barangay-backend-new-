# Barangay Monitoring System — Backend

Django REST Framework backend for the Barangay Task Monitoring System. Handles task management, equipment borrowing, OCR-based submission validation, push notifications, and image storage via Cloudinary.

---

## Tech Stack

- **Django 6** + **Django REST Framework**
- **SimpleJWT** — token-based auth
- **django-q2** — background task scheduling (OCR processing)
- **EasyOCR** — receipt/document OCR
- **Cloudinary** — image storage
- **pywebpush + py-vapid** — Web Push notifications
- **SQLite** (development)

---

## Prerequisites

- Python 3.10+
- pip
- A [Cloudinary](https://cloudinary.com/) account (free tier works)
- The frontend repo running separately (React/Vite or similar)

---

## Setup

### 1. Clone the repo

```bash
git clone <your-backend-repo-url>
cd barangaymonitoring
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `torch` and `easyocr` are large packages (~1–2 GB). Installation may take a few minutes.

### 4. Set up environment variables

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

Open `.env` and fill in:

| Variable                | Description                                                                                                                                        |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `SECRET_KEY`            | Django secret key — generate one with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
| `CLOUDINARY_CLOUD_NAME` | From your Cloudinary dashboard                                                                                                                     |
| `CLOUDINARY_API_KEY`    | From your Cloudinary dashboard                                                                                                                     |
| `CLOUDINARY_API_SECRET` | From your Cloudinary dashboard                                                                                                                     |
| `VAPID_PRIVATE_KEY`     | VAPID private key for push notifications (see below)                                                                                               |
| `VAPID_PUBLIC_KEY`      | VAPID public key for push notifications                                                                                                            |
| `VAPID_EMAIL`           | Contact email embedded in push subscription                                                                                                        |

**Generating VAPID keys:**

```bash
python -c "
from py_vapid import Vapid
v = Vapid()
v.generate_keys()
print('VAPID_PRIVATE_KEY=', v.private_key)
print('VAPID_PUBLIC_KEY=', v.public_key)
"
```

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Create a superuser (admin account)

```bash
python manage.py createsuperuser
```

### 7. Set up the task scheduler

```bash
python manage.py setup_schedule
```

### 8. Run the development server

```bash
python manage.py runserver 0.0.0.0:8000
```

The API will be available at `http://localhost:8000`.

---

## Connecting to the Frontend

1. In `barangaymonitoring/settings.py`, `ALLOWED_HOSTS` includes `localhost` and `127.0.0.1` by default. Add your machine's local IP if connecting from a mobile device or a separate machine on the same network.

2. `CORS_ALLOW_ALL_ORIGINS = True` is set for development. The frontend just needs to point its API base URL to `http://localhost:8000` (or whatever host/port the backend is running on).

3. The **VAPID public key** must also be added to the frontend so it can subscribe to push notifications. Check the frontend repo's `.env.example` for the variable name it expects.

---

## Running the Background Worker (OCR / task scheduling)

Django-Q2 must be running alongside the dev server for background tasks (like OCR validation) to process:

```bash
# In a second terminal, with venv activated
python manage.py qcluster
```

---

## API Overview

| Prefix    | Description                                                     |
| --------- | --------------------------------------------------------------- |
| `/api/`   | Main REST API (tasks, users, submissions, equipment, borrowing) |
| `/admin/` | Django admin panel                                              |

---

## Project Structure

```
barangaymonitoring/   # Django project config (settings, urls)
taskmonitor/          # Main app
  models.py           # CustomUser, Task, TaskSubmission, BorrowingRecord, Equipment, etc.
  api_views.py        # DRF API views
  api_urls.py         # API URL routing
  views.py            # Template-based views (admin/web UI)
  serializers.py      # DRF serializers
  easyocr_processor.py# OCR logic
  push_utils.py       # Web push notification helpers
  task_sched.py       # Scheduled task definitions
  templates/          # HTML templates for web UI
```

---

## Common Issues

**`SECRET_KEY` is `None`** — Make sure `.env` exists and `python-dotenv` is installed. Run `pip install python-dotenv` if needed.

**EasyOCR downloads models on first run** — The first OCR request will download ~100–200 MB of model files into `.EasyOCR/`. This is normal.

**Push notifications not working** — Make sure both `VAPID_PRIVATE_KEY` and `VAPID_PUBLIC_KEY` are set in `.env`, and that the same public key is configured in the frontend.

**CORS errors from the frontend** — Ensure the backend server is reachable from the frontend's host. If running on different ports on localhost, CORS is already open (`CORS_ALLOW_ALL_ORIGINS = True`).
