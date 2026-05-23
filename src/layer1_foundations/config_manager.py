import os
import yaml
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv

load_dotenv()


class ConfigManager:
    def __init__(self, config_path: str = "config.yaml"):
        self._path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            raise FileNotFoundError(f"Config not found: {self._path}")
        with open(self._path) as f:
            self._config = yaml.safe_load(f)
        self._inject_env_vars()

    def _inject_env_vars(self) -> None:
        self._config.setdefault("env", {})
        self._config["env"]["anthropic_api_key"] = os.getenv("ANTHROPIC_API_KEY", "")
        self._config["env"]["salesforce_client_id"] = os.getenv("SALESFORCE_CLIENT_ID", "")
        self._config["env"]["db_connection"] = os.getenv("DB_CONNECTION_STRING", "")

    def get(self, key_path: str, default: Any = None) -> Any:
        """Dot-notation accessor: get('model.propensity.n_estimators')"""
        keys = key_path.split(".")
        val = self._config
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
            else:
                return default
            if val is None:
                return default
        return val

    def get_section(self, section: str) -> Dict:
        return self._config.get(section, {})

    @property
    def raw(self) -> Dict:
        return self._config

    def validate(self) -> bool:
        required = ["project", "data", "model", "llm", "pilot", "paths"]
        missing = [k for k in required if k not in self._config]
        if missing:
            raise ValueError(f"Config missing required sections: {missing}")
        return True

    def __repr__(self) -> str:
        return f"ConfigManager(project={self.get('project.name')}, version={self.get('project.version')})"
