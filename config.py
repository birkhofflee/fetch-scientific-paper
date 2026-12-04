"""
User configuration for Fetch Scientific Paper.
Handles institution-specific settings and runtime preferences.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

logger = logging.getLogger("fetch-scientific-paper")

# Default data directory
DEFAULT_DATA_DIR = Path.home() / ".fetch-scientific-paper"


class InstitutionConfig(BaseModel):
    """Configuration for the user's institution."""

    name: str = ""
    ezproxy_url: str = ""
    shibboleth_idp: str = ""
    wayf_institution_name: str = ""


class GatewayConfig(BaseModel):
    """Top-level configuration for the Research Gateway."""

    institution: InstitutionConfig = Field(default_factory=InstitutionConfig)
    access_mode: Literal["auto", "sso"] = "auto"

    @property
    def polimi_proxy(self) -> bool:
        return self.access_mode == "auto" and self.institution.name.strip().casefold() in (
            "polimi", "politecnico di milano",
        )
    data_dir: str = str(DEFAULT_DATA_DIR)
    rate_limit_seconds: float = 1.0
    max_content_length: int = 100_000  # ~100k chars for the client context
    headless_after_first_login: bool = True
    browser_timeout_seconds: int = 300  # 5 min for user to complete login
    default_portals: list[str] = Field(
        default_factory=lambda: ["acs", "elsevier", "springer", "wiley"]
    )

    @property
    def sessions_dir(self) -> Path:
        p = Path(self.data_dir) / "sessions"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cache_dir(self) -> Path:
        p = Path(self.data_dir) / "cache"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def config_file(self) -> Path:
        return Path(self.data_dir) / "config.json"


def load_config() -> GatewayConfig:
    """Load configuration from disk, or return defaults."""
    data_dir = get_data_dir()
    config_path = data_dir / "config.json"

    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "FETCH_SCIENTIFIC_PAPER_DATA_DIR" in os.environ:
                data["data_dir"] = str(data_dir)
            return GatewayConfig(**data)
        except Exception as e:
            logger.warning(f"Failed to load config from {config_path}: {e}")

    return GatewayConfig(data_dir=str(data_dir))


def save_config(config: GatewayConfig) -> None:
    """Save configuration to disk."""
    config_path = Path(config.data_dir) / "config.json"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config.model_dump(), f, indent=2)
    logger.info(f"Configuration saved to {config_path}")


def get_data_dir() -> Path:
    """Get the data directory, creating it if needed."""
    data_dir = Path(os.environ.get("FETCH_SCIENTIFIC_PAPER_DATA_DIR", str(DEFAULT_DATA_DIR)))
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir
