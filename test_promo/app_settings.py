from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    secret_key: str = (
        "django-insecure-ndd9r)&38yisw!72_5)193*94=_u@ya2^b%evhpdfbvbgcp(py"
    )
    debug: bool = True
    allowed_hosts: str = "localhost,127.0.0.1,testserver"

    language_code: str = "en-us"
    time_zone: str = "UTC"
    use_i18n: bool = True
    use_tz: bool = True

    static_url: str = "static/"

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.allowed_hosts.split(",") if h.strip()]


settings = AppSettings()
