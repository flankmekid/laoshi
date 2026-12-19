from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# api/app/config.py -> repo root
ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", ROOT / "api" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_jwt_audience: str = "authenticated"

    # The API talks to Postgres directly. Use the Supabase session pooler URI.
    database_url: str = ""

    # DeepSeek (OpenAI-compatible)
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    deepseek_vision_model: str = "deepseek-flash"

    # Qwen vision (OpenAI-compatible DashScope endpoint), used only for user PDFs.
    qwen_api_key: str = ""
    qwen_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_vision_model: str = "qwen-vl-max"

    # Embeddings for long-term memory. `local` = sentence-transformers model.
    embeddings_provider: str = "local"
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_dim: int = 384

    # Speech services (separate containers).
    stt_service_url: str = "http://stt:8001"
    tts_service_url: str = "http://tts:8002"
    voice_enabled: bool = True

    # Spending. Reservations use peak prices; see app/services/usage.py.
    daily_cap_usd: float = 0.15
    daily_target_usd: float = 0.05
    # Prices for models outside the verified table, as JSON. Unpriced models are refused.
    model_prices_json: str = ""
    stt_cloud_usd_per_minute: float | None = None

    # Web lookup through DeepSeek's search API. Off until the owner enables it.
    search_enabled: bool = False

    # Earned price of the Moonlight outfit, in coins.
    moonlight_price: int = 600
    # Lets a development build preview locked outfits without owning them.
    cosmetics_preview: bool = False

    # Startup
    auto_migrate: bool = True
    seed_on_start: bool = True

    # Timezone used for the study day and daily limits.
    laoshi_tz: str = Field(
        default="Europe/Bucharest",
        validation_alias=AliasChoices("LAOSHI_TZ", "TZ"),
    )

    data_dir: Path = ROOT / "data" / "hsk"
    migrations_dir: Path = ROOT / "supabase" / "migrations"
    var_dir: Path = ROOT / "api" / "var"

    @property
    def jwks_url(self) -> str:
        if not self.supabase_url:
            return ""
        return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"

    @property
    def jwt_issuer(self) -> str:
        if not self.supabase_url:
            return ""
        return f"{self.supabase_url.rstrip('/')}/auth/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
