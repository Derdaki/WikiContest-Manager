import configparser
import os
import secrets
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
env = os.environ.get
DATA = Path(env("WCM_DATA", BASE_DIR / "local"))
DATA.mkdir(exist_ok=True)
PRODUCTION = (
    env("WCM_PRODUCTION") == "1"
    or bool(env("TOOL_NAME"))
    or BASE_DIR.as_posix().startswith("/data/project/")
)
DEBUG = False
SECRET_KEY = env("WCM_SECRET")
if not SECRET_KEY:
    if PRODUCTION:
        raise ImproperlyConfigured("WCM_SECRET is required")
    path = DATA / "secret"
    if not path.exists():
        with path.open("x") as f:
            f.write(secrets.token_urlsafe(64))
    SECRET_KEY = path.read_text()
HOST = env("WCM_HOST", "localhost")
ALLOWED_HOSTS = [HOST] if PRODUCTION else ["localhost", "127.0.0.1", "testserver"]
ROOT_URLCONF = "manager.urls"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "django.contrib.messages",
    "contests",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "contests.access.Guards",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "contests.i18n.context",
            ]
        },
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA / "contest.sqlite3",
        "OPTIONS": {"timeout": 30},
    }
}
if PRODUCTION:
    if not HOST.endswith(".toolforge.org"):
        raise ImproperlyConfigured("Set WCM_HOST")
    dbuser = env("TOOL_TOOLSDB_USER")
    dbpass = env("TOOL_TOOLSDB_PASSWORD")
    if not dbuser or not dbpass:
        credentials = configparser.ConfigParser(interpolation=None)
        credentials.read(Path.home() / "replica.my.cnf")
        if "client" not in credentials:
            raise ImproperlyConfigured("Missing ToolsDB credentials")
        dbuser = credentials["client"]["user"].strip("\"'")
        dbpass = credentials["client"]["password"].strip("\"'")
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.mysql",
        "HOST": env("WCM_DB_HOST", "tools.db.svc.wikimedia.cloud"),
        "USER": dbuser,
        "PASSWORD": dbpass,
        "NAME": dbuser + "__wikicontest",
        "OPTIONS": {"charset": "utf8mb4", "init_command": "SET sql_mode='STRICT_TRANS_TABLES'"},
    }
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
WHITENOISE_USE_FINDERS = not PRODUCTION
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = PRODUCTION
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_AGE = 28800
SECURE_REFERRER_POLICY = "same-origin"
DATA_UPLOAD_MAX_MEMORY_SIZE = 512000
DATA_UPLOAD_MAX_NUMBER_FIELDS = 2500
OAUTH_ID = env("WCM_OAUTH_ID", "")
OAUTH_SECRET = env("WCM_OAUTH_SECRET", "")
CALLBACK = (
    "https://" + HOST + "/oauth/callback/"
    if PRODUCTION
    else "http://localhost:8000/oauth/callback/"
)
LOGIN_URL = "/login/"
