"""Application configuration."""


class Settings:
    app_name: str = "Job Search Automation API"
    app_version: str = "0.1.0"
    debug: bool = False
    max_upload_size_mb: int = 10


settings = Settings()
