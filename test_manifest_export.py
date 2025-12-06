"""Test manifest export with intensity_layers."""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from core.export_manager import ExportManager
from models.project import Project
from core.project_serializer import ProjectSerializer

# Load project
project_path = Path('RedHero.json')
project = ProjectSerializer.load_project(project_path)

# Export manifest
manifest_path = Path('exports/RedHero_foliage_manifest.json')
manifest_path.parent.mkdir(parents=True, exist_ok=True)

ExportManager.export_foliage_manifest(project, manifest_path)
print(f"Manifest exported to: {manifest_path}")
