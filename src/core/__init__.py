"""Core engine modules for mask generation."""

from .heightmap_loader import HeightmapLoader, HeightmapLoadError
from .spline_interpolator import SplineInterpolator
from .distance_field_generator import DistanceFieldGenerator
from .falloff_curves import FalloffCurves
from .mask_generator import MaskGenerator
from .project_serializer import ProjectSerializer
from .export_manager import ExportManager
from .noise_generator import SimplexNoise, PerlinNoise
from .altitude_field_generator import AltitudeFieldGenerator
from .slope_field_generator import SlopeFieldGenerator
from .water_distance_field_generator import WaterDistanceFieldGenerator
from .unified_intensity_field_generator import UnifiedIntensityFieldGenerator

__all__ = [
    "HeightmapLoader",
    "HeightmapLoadError",
    "SplineInterpolator",
    "DistanceFieldGenerator",
    "FalloffCurves",
    "MaskGenerator",
    "ProjectSerializer",
    "ExportManager",
    "SimplexNoise",
    "PerlinNoise",  # Backward compatibility alias for SimplexNoise
    "AltitudeFieldGenerator",
    "SlopeFieldGenerator",
    "WaterDistanceFieldGenerator",
    "UnifiedIntensityFieldGenerator",
]
