"""WSGI config for MIZAN Fitness on a free PythonAnywhere account.

How to use it:
1. Clone the repo into your home folder: /home/USERNAME/Mizan
2. Web tab -> Add a new web app -> Manual configuration -> Python 3.x
3. In the Web tab, open the "WSGI configuration file" link, delete all the
   text, paste this whole file, then Save and Reload.
4. No edit is needed. The username is read from the file path
   (/var/www/USERNAME_pythonanywhere_com_wsgi.py).

Only edit the two lines marked EDIT if you put the code in another folder or
your site address is not USERNAME.pythonanywhere.com.
"""
import os
import re
import secrets
import sys
from pathlib import Path

# --- username and paths -----------------------------------------------------
match = re.match(r"^/var/www/(.+?)_pythonanywhere_com_wsgi\.py$", __file__)
USERNAME = match.group(1) if match else os.environ.get("PYTHONANYWHERE_USER", "")
SITE = f"{USERNAME}.pythonanywhere.com"  # EDIT if you use another address
PROJECT = Path(f"/home/{USERNAME}/Mizan")  # EDIT if you cloned elsewhere

BACKEND = PROJECT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# --- environment ------------------------------------------------------------
os.environ["DJANGO_SETTINGS_MODULE"] = "mizan.settings"
os.environ["DJANGO_DEBUG"] = "false"
os.environ["DJANGO_ALLOWED_HOSTS"] = SITE
os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = f"https://{SITE}"
os.environ["DJANGO_SECURE_COOKIES"] = "true"
os.environ["FRONTEND_URL"] = f"https://{SITE}"

# A random secret key, made once and kept in your home folder. Never commit it.
secret_file = Path.home() / ".mizan_secret_key"
if not secret_file.exists():
    secret_file.write_text(secrets.token_urlsafe(50), encoding="utf-8")
os.environ.setdefault("DJANGO_SECRET_KEY", secret_file.read_text(encoding="utf-8").strip())

# AI provider defaults. The key stays in your home folder, not in this file:
#   nano ~/.mizan_ai_key      (paste the key, save)
os.environ.setdefault("AI_BASE_URL", "https://api.groq.com/openai/v1")
os.environ.setdefault("AI_MODEL", "openai/gpt-oss-120b")
key_file = Path.home() / ".mizan_ai_key"
if key_file.exists():
    os.environ.setdefault("AI_API_KEY", key_file.read_text(encoding="utf-8").strip())

# --- application ------------------------------------------------------------
from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
