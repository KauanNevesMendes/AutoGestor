import os

from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured


def obter_fernet():
    chave = os.environ.get("FERNET_KEY", "")
    try:
        return Fernet(chave.encode())
    except (ValueError, TypeError):
        raise ImproperlyConfigured(
            "FERNET_KEY ausente ou inválida no arquivo .env. Gere uma chave válida com: "
            'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
        )


def criptografar(valor):
    """Criptografia reversível (Fernet/AES) do documento antes de gravar no banco."""
    return obter_fernet().encrypt(valor.encode("utf-8")).decode("utf-8")


def descriptografar(valor):
    return obter_fernet().decrypt(valor.encode("utf-8")).decode("utf-8")
