"""Project serialization and persistence."""

import json
from pathlib import Path
from typing import Optional
from datetime import datetime

from models import Project, Spline
from .heightmap_loader import HeightmapLoader, HeightmapLoadError


class ProjectSerializer:
    """Handles project serialization to/from JSON files."""

    @staticmethod
    def save_project(project: Project, file_path: Path) -> bool:
        """Save project to JSON file.

        Args:
            project: Project to save
            file_path: Path to save to

        Returns:
            True if successful

        Raises:
            IOError: If save fails
        """
        try:
            # Update project metadata
            project.file_path = file_path
            project.mark_modified()

            # Serialize to dictionary
            data = project.to_dict(include_heightmap_data=False)

            # Write to file
            with open(file_path, "w") as f:
                json.dump(data, f, indent=2)

            return True

        except Exception as e:
            raise IOError(f"Failed to save project: {str(e)}")

    @staticmethod
    def load_project(file_path: Path) -> Project:
        """Load project from JSON file.

        Args:
            file_path: Path to project file

        Returns:
            Loaded Project instance

        Raises:
            IOError: If load fails
            HeightmapLoadError: If heightmap loading fails
        """
        try:
            # Read JSON file
            with open(file_path, "r") as f:
                data = json.load(f)

            # Load heightmap if path is specified
            heightmap = None
            if "heightmap" in data and "file_path" in data["heightmap"]:
                heightmap_path = Path(data["heightmap"]["file_path"])

                # Try to load heightmap
                if heightmap_path.exists():
                    try:
                        heightmap = HeightmapLoader.load_heightmap(heightmap_path)
                    except HeightmapLoadError as e:
                        # Heightmap couldn't be loaded, but continue with project
                        print(f"Warning: Could not load heightmap: {e}")
                else:
                    print(f"Warning: Heightmap file not found: {heightmap_path}")

            # Deserialize project
            project = Project.from_dict(data, heightmap=heightmap)
            project.file_path = file_path

            return project

        except json.JSONDecodeError as e:
            raise IOError(f"Invalid project file format: {str(e)}")
        except Exception as e:
            raise IOError(f"Failed to load project: {str(e)}")

    @staticmethod
    def save_splines_json(splines: list, file_path: Path) -> bool:
        """Save splines to standalone JSON file.

        Args:
            splines: List of Spline objects
            file_path: Path to save to

        Returns:
            True if successful
        """
        try:
            data = {"splines": [s.to_dict() for s in splines]}

            with open(file_path, "w") as f:
                json.dump(data, f, indent=2)

            return True

        except Exception as e:
            raise IOError(f"Failed to save splines: {str(e)}")

    @staticmethod
    def load_splines_json(file_path: Path) -> list:
        """Load splines from standalone JSON file.

        Args:
            file_path: Path to splines JSON file

        Returns:
            List of Spline objects
        """
        try:
            with open(file_path, "r") as f:
                data = json.load(f)

            splines = [Spline.from_dict(s) for s in data.get("splines", [])]
            return splines

        except Exception as e:
            raise IOError(f"Failed to load splines: {str(e)}")

    @staticmethod
    def export_metadata(
        project: Project, export_dir: Path, mask_filenames: list
    ) -> Path:
        """Generate and save metadata JSON for exports.

        Args:
            project: Project being exported
            export_dir: Directory where exports are saved
            mask_filenames: List of exported mask filenames

        Returns:
            Path to saved metadata file
        """
        metadata = {
            "heightmap": project.heightmap.to_dict() if project.heightmap else None,
            "rules": project.rules.to_dict(),
            "exports": mask_filenames,
            "generated_at": datetime.now().isoformat(),
        }

        metadata_path = export_dir / f"{project.name}_Metadata.json"

        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)

        return metadata_path
