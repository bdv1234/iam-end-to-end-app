"""
Application configuration — loads settings from .env file.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """
    Central configuration for the application using Pydantic.
    It automatically reads from the .env file and validates types.
    """

    # ----- Keycloak Base Settings -----
    keycloak_server_url: str
    keycloak_realm: str
    keycloak_client_id: str
    keycloak_client_secret: str

    # ----- Database -----
    database_url: str

    # ----- App -----
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env", 
        case_sensitive=False, 
        extra="ignore"  # Allow extra env vars in .env (like MySQL passwords for docker)
    )

    # ==========================================================
    # 🧠 Keycloak URL Generation
    #
    # Keycloak is an OpenID Connect (OIDC) provider.
    # OIDC defines standard URLs (endpoints) for authentication.
    # We construct them here based on the server url and realm.
    # ==========================================================

    @property
    def keycloak_openid_url(self) -> str:
        """Base URL for all OpenID Connect endpoints in our realm."""
        return (
            f"{self.keycloak_server_url}/realms/"
            f"{self.keycloak_realm}/protocol/openid-connect"
        )

    @property
    def keycloak_issuer(self) -> str:
        """
        The 'iss' (issuer) claim that Keycloak puts inside every JWT token.
        We check this during token verification to ensure the token
        was actually created by our specific Keycloak realm.
        """
        return f"{self.keycloak_server_url}/realms/{self.keycloak_realm}"

    @property
    def keycloak_token_url(self) -> str:
        """Endpoint to exchange a username/password (or refresh token) for an Access Token."""
        return f"{self.keycloak_openid_url}/token"

    @property
    def keycloak_jwks_url(self) -> str:
        """
        JSON Web Key Set (JWKS) endpoint.
        Returns the PUBLIC keys used to verify the signatures of JWT tokens.
        """
        return f"{self.keycloak_openid_url}/certs"

    @property
    def keycloak_logout_url(self) -> str:
        """Endpoint to end a user session and invalidate refresh tokens."""
        return f"{self.keycloak_openid_url}/logout"


@lru_cache()
def get_settings() -> Settings:
    """
    Returns a cached instance of the settings.
    lru_cache ensures we don't re-read the .env file from disk on every request.
    """
    return Settings()
