"""Configuração usada apenas para testes automatizados (SQLite em memória).

Gera chaves temporárias a cada execução: nenhum segredo real é necessário nem
armazenado neste arquivo. Uso:  python manage.py test --settings=config.test_settings
"""
import os

from cryptography.fernet import Fernet

os.environ.setdefault("SECRET_KEY", "chave-somente-para-testes")
os.environ.setdefault("FERNET_KEY", Fernet.generate_key().decode())
os.environ.setdefault("DB_NAME", "teste")
os.environ.setdefault("DB_USER", "teste")
os.environ.setdefault("DB_PASSWORD", "")

from .settings import *  # noqa: E402,F401,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # testes mais rápidos
