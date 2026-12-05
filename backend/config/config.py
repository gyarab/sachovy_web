"""Configurace dat z .env souboru"""

from dataclasses import dataclass
from environs import Env

@dataclass
class Postgres:
    user: str
    password: str
    db: str
    url: str

@dataclass
class Redis:
    host: str
    port: int
    db: int

@dataclass
class Mail:
    host: str
    port: int
    user: str
    password: str

@dataclass
class CORS:
    origins: list
    methods: list
    headers: list

@dataclass
class Admin:
    emails: list

@dataclass
class Config:
    postgres: Postgres
    redis: Redis
    mail: Mail
    CORS: CORS
    admins: Admin

def load_config(path: str | None = None):
    env = Env()
    env.read_env(path) # hleda .env v root souboru

    return Config(
        postgres=Postgres(
            user=env("POSTGRES_USER"),
            password=env("POSTGRES_PASSWORD"),
            db=env("POSTGRES_DB"),
            url=env("POSTGRES_URL"),
                          ),
        redis=Redis(host=env("REDIS_HOST"),
                    port=env.int("REDIS_PORT"),
                    db=env.int("REDIS_DB"),
                    ),
        mail=Mail(host=env("SMTP_HOST"),
                  port=env.int("SMTP_PORT"),
                  user=env("SMTP_USER"),
                  password=env("SMTP_PASSWORD"),
                  ),
        CORS=CORS(origins=env.list("ALLOW_ORIGINS"),
                   methods=env.list("ALLOW_METHODS"),
                   headers=env.list("ALLOW_HEADERS"),
                   ),
        admins=Admin(emails=env.list("ADMIN_EMAILS")),
    )

config = load_config() # instance configu, kterou pouzivame vsudy
