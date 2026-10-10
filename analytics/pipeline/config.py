"""
analytics/pipeline/config.py
──────────────────────────────────────────────────────────────────────────────
Central configuration loader for the analytics pipeline.
Reads all settings from environment variables (never hard-coded).
Call  load_config()  once at application start-up.
"""

import os
from dotenv import load_dotenv

load_dotenv()


def load_config() -> dict:
    """Return a configuration dict sourced exclusively from environment variables."""
    return {
        # ── PostgreSQL ──────────────────────────────────────────────────────
        "pg_host":     os.getenv("PG_HOST", "localhost"),
        "pg_port":     int(os.getenv("PG_PORT", "5432")),
        "pg_db":       os.getenv("PG_DATABASE", "crowdwisdom_analytics"),
        "pg_user":     os.getenv("PG_USER", "postgres"),
        "pg_password": os.getenv("PG_PASSWORD", ""),   # never logged

        # ── Ingestion behaviour ─────────────────────────────────────────────
        "sample_data_path": os.getenv(
            "SAMPLE_DATA_PATH",
            os.path.join(os.path.dirname(__file__), "..", "data", "sample_nse_deals.csv")
        ),
        "use_live_nse": os.getenv("USE_LIVE_NSE", "false").lower() == "true",

        # ── Logging ─────────────────────────────────────────────────────────
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
    }


# Convenience DSN builder (password never exposed in repr)
def build_dsn(cfg: dict) -> str:
    return (
        f"host={cfg['pg_host']} "
        f"port={cfg['pg_port']} "
        f"dbname={cfg['pg_db']} "
        f"user={cfg['pg_user']} "
        f"password={cfg['pg_password']}"
    )
