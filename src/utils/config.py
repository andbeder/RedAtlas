"""Application configuration management."""

import json
from pathlib import Path
from typing import Any, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class Config:
    """Application configuration settings.

    Attributes:
        default_export_dir: Default directory for mask exports
        recent_projects: List of recently opened project paths
        max_recent_projects: Maximum number of recent projects to track
        auto_save_enabled: Whether auto-save is enabled
        auto_save_interval_minutes: Auto-save interval in minutes
        preview_update_delay_ms: Delay before updating preview after parameter change
        max_heightmap_size: Maximum heightmap dimension (for validation)
    """

    default_export_dir: str = "./exports"
    recent_projects: list = field(default_factory=list)
    max_recent_projects: int = 10
    auto_save_enabled: bool = False
    auto_save_interval_minutes: int = 5
    preview_update_delay_ms: int = 300
    max_heightmap_size: int = 8192

    @classmethod
    def get_config_path(cls) -> Path:
        """Get path to configuration file.

        Returns:
            Path to config.json in user's home directory
        """
        config_dir = Path.home() / ".red-atlas"
        config_dir.mkdir(exist_ok=True)
        return config_dir / "config.json"

    def save(self):
        """Save configuration to disk."""
        config_path = self.get_config_path()
        data = {
            "default_export_dir": self.default_export_dir,
            "recent_projects": self.recent_projects,
            "max_recent_projects": self.max_recent_projects,
            "auto_save_enabled": self.auto_save_enabled,
            "auto_save_interval_minutes": self.auto_save_interval_minutes,
            "preview_update_delay_ms": self.preview_update_delay_ms,
            "max_heightmap_size": self.max_heightmap_size,
        }
        with open(config_path, "w") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls) -> "Config":
        """Load configuration from disk.

        Returns:
            Config instance with loaded settings or defaults if file doesn't exist
        """
        config_path = cls.get_config_path()
        if not config_path.exists():
            return cls()

        try:
            with open(config_path, "r") as f:
                data = json.load(f)
            return cls(
                default_export_dir=data.get("default_export_dir", "./exports"),
                recent_projects=data.get("recent_projects", []),
                max_recent_projects=data.get("max_recent_projects", 10),
                auto_save_enabled=data.get("auto_save_enabled", False),
                auto_save_interval_minutes=data.get("auto_save_interval_minutes", 5),
                preview_update_delay_ms=data.get("preview_update_delay_ms", 300),
                max_heightmap_size=data.get("max_heightmap_size", 8192),
            )
        except (json.JSONDecodeError, IOError):
            # If config file is corrupt, return defaults
            return cls()

    def add_recent_project(self, project_path: str):
        """Add a project to recent projects list.

        Args:
            project_path: Path to project file
        """
        # Remove if already in list
        if project_path in self.recent_projects:
            self.recent_projects.remove(project_path)

        # Add to front of list
        self.recent_projects.insert(0, project_path)

        # Trim to max size
        if len(self.recent_projects) > self.max_recent_projects:
            self.recent_projects = self.recent_projects[: self.max_recent_projects]

        self.save()

    def remove_recent_project(self, project_path: str):
        """Remove a project from recent projects list.

        Args:
            project_path: Path to project file
        """
        if project_path in self.recent_projects:
            self.recent_projects.remove(project_path)
            self.save()

    def get_recent_projects(self) -> list:
        """Get list of recent project paths.

        Returns:
            List of project paths (existing files only)
        """
        # Filter out non-existent files
        valid_projects = [p for p in self.recent_projects if Path(p).exists()]
        if len(valid_projects) != len(self.recent_projects):
            self.recent_projects = valid_projects
            self.save()
        return valid_projects
