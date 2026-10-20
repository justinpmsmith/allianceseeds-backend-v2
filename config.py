from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "allianceSeeds"
    database_username: str = "allianceSeeds_admin"
    database_password: str = ""

    # Email
    email_host_server: str = "smtp.sportvest.co.za"
    email_host_port: int = 587
    email_host_user: str = ""
    email_host_password: str = ""
    # Comma-separated list of admin email recipients
    # e.g. ADMIN_EMAILS=info@domain.co.za,backup@domain.co.za,someone@gmail.com
    admin_emails: str = ""
    admin_cell: str = ""

    @property
    def admin_email_list(self) -> list[str]:
        """Returns admin_emails as a list, splitting on commas and stripping whitespace."""
        return [e.strip() for e in self.admin_emails.split(",") if e.strip()]

    # Keycloak / JWT
    # Note: the .env file uses 'keycloack' (typo from original project) — aliased here
    keycloak_issuer_uri: str = Field("", alias="keycloack_issuer_uri")
    keycloak_jwk_set_uri: str = Field("", alias="keycloack_jwk_set_uri")
    keycloak_secret: str = ""
    keycloak_resource_id: str = "allianceseeds"

    # Media / file storage
    media_root: str = "/media"                      # absolute path on disk where files are saved
    media_base_url: str = "http://localhost/media"  # base URL nginx serves media from

    # Server
    server_port: int = 9090

    @property
    def database_url(self) -> str:
        # Explicit psycopg2 driver: SQLAlchemy >= 2.1 defaults plain
        # postgresql:// URLs to psycopg3, but this project ships psycopg2.
        return (
            f"postgresql+psycopg2://{self.database_username}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}"
        )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        populate_by_name = True     # allow both the alias and the field name to work
        extra = "ignore"            # silently ignore any extra env vars not defined above


@lru_cache()
def get_settings() -> Settings:
    """
    Returns a cached instance of Settings.
    Use as a FastAPI dependency: settings: Settings = Depends(get_settings)
    """
    return Settings()