import os


class Settings:
    app_name = os.getenv("APP_NAME", "Twiggy Genie API")
    frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")


settings = Settings()
