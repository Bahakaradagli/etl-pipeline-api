from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "ETL Pipeline API"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/etl_db"
    sync_database_url: str = "postgresql://postgres:postgres@localhost:5432/etl_db"
    max_file_size_mb: int = 50

    class Config:
        env_file = ".env"


settings = Settings()
