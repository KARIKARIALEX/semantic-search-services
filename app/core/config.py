"""Application configuration."""

import os
from typing import List


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        # MongoDB (required)
        self.mongodb_url: str = os.getenv("MONGODB_URL")
        self.mongodb_database: str = os.getenv("MONGODB_DATABASE", "semantic_layer")

        # OpenAI (required key)
        self.openai_api_key: str = os.getenv("OPENAI_API_KEY")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4")
        self.openai_embedding_model: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-ada-002")

        # App
        self.app_name: str = os.getenv("APP_NAME", "Semantic Layer Services")
        self.app_version: str = os.getenv("APP_VERSION", "0.1.0")
        self.debug: bool = os.getenv("DEBUG", "true").lower() in ("1", "true", "yes", "on")
        self.host: str = os.getenv("HOST", "127.0.0.1")
        self.port: int = int(os.getenv("PORT", "8000"))

        # Files
        self.max_file_size: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))
        self.allowed_file_types: List[str] = [p for p in os.getenv("ALLOWED_FILE_TYPES", "pdf,docx,pptx,xlsx,xls,csv,txt,md,jpg,jpeg,png,gif,bmp,tiff,webp").split(",") if p]
        
        # Image processing
        self.max_image_size: int = int(os.getenv("MAX_IMAGE_SIZE", "20971520"))  # 20MB for images
        self.image_storage_path: str = os.getenv("IMAGE_STORAGE_PATH", "uploaded_images")
        self.enable_ocr: bool = os.getenv("ENABLE_OCR", "true").lower() in ("1", "true", "yes", "on")

        # Vectors
        self.vector_dimension: int = int(os.getenv("VECTOR_DIMENSION", "1536"))
        self.chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
        self.chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "200"))
        
        # Authentication
        self.backend_url: str = os.getenv("BACKEND_URL", "https://account-services-564559012396.europe-west1.run.app")
        
        # Webhook configuration
        self.base_url: str = os.getenv("BASE_URL", f"http://{self.host}:{self.port}")
        self.auto_webhook: bool = os.getenv("AUTO_WEBHOOK", "true").lower() in ("1", "true", "yes", "on")

        # WhatsApp / Meta configuration
        # Example:
        #   WHATSAPP_PHONE_NUMBER_ID=921932897667031
        #   WHATSAPP_ACCESS_TOKEN=... (never hard-code this)
        #   WHATSAPP_API_VERSION=v22.0
        self.whatsapp_phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        self.whatsapp_access_token: str = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
        self.whatsapp_api_version: str = os.getenv("WHATSAPP_API_VERSION", "v22.0")


# Global settings instance
settings = Settings()
