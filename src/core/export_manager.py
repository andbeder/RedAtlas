"""Export manager for saving masks as PNG files."""

from pathlib import Path
from typing import Dict, Tuple
import numpy as np
from PIL import Image
import json

from models import Project
from .mask_generator import MaskGenerator
from .project_serializer import ProjectSerializer


class ExportManager:
    """Manages export of masks and metadata."""

    @staticmethod
    def export_masks(
        project: Project,
        masks: Dict[str, np.ndarray],
        export_dir: Path,
        bit_depth: int = 8,
    ) -> Tuple[list, Path]:
        """Export all masks to PNG files.

        NEW (Phase 2.2): Also exports foliage_manifest.json with species assignments.
        NEW (December 2025): Applies alpha suppression - higher-priority layers suppress lower-priority layers.

        Args:
            project: Project being exported
            masks: Dictionary of mask name -> numpy array
            export_dir: Directory to export to
            bit_depth: Bit depth (8 or 16)

        Returns:
            Tuple of (list of exported filenames, metadata file path)

        Raises:
            IOError: If export fails
        """
        try:
            # Ensure export directory exists
            export_dir = Path(export_dir)
            export_dir.mkdir(parents=True, exist_ok=True)

            exported_files = []

            # Apply alpha suppression to masks based on layer priority
            suppressed_masks = ExportManager._apply_alpha_suppression(masks, project.rules)

            # Export each mask
            for mask_name, mask_data in suppressed_masks.items():
                if mask_data is None:
                    continue

                # Skip internal biome masks (exported separately)
                if mask_name.startswith("_biome"):
                    continue

                # Generate filename
                filename = f"{project.name}_Mask_{mask_name.capitalize()}.png"
                file_path = export_dir / filename

                # Save mask
                ExportManager.save_mask_png(mask_data, file_path, bit_depth)
                exported_files.append(filename)

            # Export biome zone visualization (NEW: Phase 2.3)
            if "_biome_zone_id" in masks and project.biome_zones:
                from .biome_mask_generator import BiomeMaskGenerator

                biome_filename = f"{project.name}_BiomeZones.png"
                biome_path = export_dir / biome_filename

                # Create zone lookup from biome zones
                zone_lookup = {}
                enabled_zones = project.biome_zones.list_enabled_zones()
                for i, zone in enumerate(enabled_zones):
                    zone_lookup[zone.id] = i + 1

                BiomeMaskGenerator.export_zone_mask_png(
                    masks["_biome_zone_id"],
                    biome_path,
                    project.biome_zones,
                    zone_lookup
                )
                exported_files.append(biome_filename)

            # Export splines JSON
            if project.splines:
                splines_filename = f"{project.name}_Splines.json"
                splines_path = export_dir / splines_filename
                ProjectSerializer.save_splines_json(project.splines, splines_path)
                exported_files.append(splines_filename)

            # Export foliage manifest (NEW: Phase 2.2)
            manifest_filename = f"{project.name}_foliage_manifest.json"
            manifest_path = export_dir / manifest_filename
            ExportManager.export_foliage_manifest(project, manifest_path)
            exported_files.append(manifest_filename)

            # Export metadata
            metadata_path = ProjectSerializer.export_metadata(
                project, export_dir, exported_files
            )

            return exported_files, metadata_path

        except Exception as e:
            raise IOError(f"Failed to export masks: {str(e)}")

    @staticmethod
    def _apply_alpha_suppression(masks: Dict[str, np.ndarray], rules) -> Dict[str, np.ndarray]:
        """Apply alpha suppression where higher-priority layers suppress lower-priority layers.

        For each layer, subtract the alpha values from all higher-priority (superior) layers.
        Example: If Trees has priority 2 and Flowers has priority 1, then:
            Flowers_alpha_suppressed = Flowers_alpha - Trees_alpha (clamped to 0-1)

        This ensures that where Trees has high alpha, Flowers will have low/zero alpha in export.

        Args:
            masks: Dictionary of mask name -> numpy array (grayscale or RGB)
            rules: RuleParameters with layer priorities

        Returns:
            Dictionary of masks with alpha suppression applied
        """
        from models.rule_parameters import RuleParameters

        suppressed_masks = {}

        # Build list of all layers with their priorities
        # Path mask has implicit priority of -1 (lowest)
        all_layers = []
        if "path" in masks:
            all_layers.append(("path", -1, rules.path_mask))

        for name, layer in rules.custom_masks.items():
            if name in masks:
                all_layers.append((name, layer.priority, layer.settings))

        # Sort by priority (lowest to highest)
        all_layers.sort(key=lambda x: x[1])

        # Process each layer
        for i, (name, priority, settings) in enumerate(all_layers):
            if name not in masks:
                continue

            mask = masks[name].copy()

            # For each higher-priority layer, subtract its alpha from current layer
            for j in range(i + 1, len(all_layers)):
                superior_name, _, superior_settings = all_layers[j]

                if superior_name not in masks or not superior_settings.enabled:
                    continue

                superior_mask = masks[superior_name]

                # Handle both grayscale (2D) and RGB/RGBA (3D) masks
                if mask.ndim == 2:
                    # Grayscale: direct subtraction
                    # Formula: current_alpha = current_alpha - superior_alpha
                    mask = mask - superior_mask
                elif mask.ndim == 3 and mask.shape[2] == 4:
                    # RGBA: suppress alpha channel only
                    if superior_mask.ndim == 2:
                        # Superior is grayscale, subtract from alpha channel
                        mask[:, :, 3] = mask[:, :, 3] - superior_mask
                    elif superior_mask.ndim == 3 and superior_mask.shape[2] == 4:
                        # Superior is RGBA, use its alpha channel
                        mask[:, :, 3] = mask[:, :, 3] - superior_mask[:, :, 3]
                    else:
                        # Superior is RGB, use max of RGB as alpha proxy
                        mask[:, :, 3] = mask[:, :, 3] - np.max(superior_mask, axis=2)
                elif mask.ndim == 3 and mask.shape[2] == 3:
                    # RGB: suppress all channels equally
                    if superior_mask.ndim == 2:
                        # Superior is grayscale
                        for c in range(3):
                            mask[:, :, c] = mask[:, :, c] - superior_mask
                    elif superior_mask.ndim == 3:
                        # Superior is RGB/RGBA
                        superior_intensity = np.max(superior_mask[:, :, :3], axis=2)
                        for c in range(3):
                            mask[:, :, c] = mask[:, :, c] - superior_intensity

            # Clamp to valid range [0, 1]
            suppressed_masks[name] = np.clip(mask, 0.0, 1.0).astype(np.float32)

        # Copy over any masks that weren't in the layer hierarchy (composites, biomes, etc.)
        for name, mask in masks.items():
            if name not in suppressed_masks:
                suppressed_masks[name] = mask

        return suppressed_masks

    @staticmethod
    def save_mask_png(mask: np.ndarray, file_path: Path, bit_depth: int = 8):
        """Save a mask to PNG file (grayscale, RGB, or RGBA).

        NEW: Phase 2.4 - Supports RGBA masks for packed sub-layer export.

        Args:
            mask: Mask data (float32, 0.0-1.0)
                  Can be 2D (grayscale), 3D with 3 channels (RGB: height, width, 3),
                  or 3D with 4 channels (RGBA: height, width, 4)
            file_path: Path to save to
            bit_depth: Bit depth (8 or 16)

        Raises:
            ValueError: If bit depth is invalid or mask shape invalid
            IOError: If save fails
        """
        # Determine format: grayscale, RGB, or RGBA
        is_rgb = (mask.ndim == 3 and mask.shape[2] == 3)
        is_rgba = (mask.ndim == 3 and mask.shape[2] == 4)

        if bit_depth == 8:
            # Convert to 8-bit
            data = MaskGenerator.masks_to_8bit(mask)
            if is_rgba:
                mode = "RGBA"
            elif is_rgb:
                mode = "RGB"
            else:
                mode = "L"
        elif bit_depth == 16:
            # Convert to 16-bit
            data = MaskGenerator.masks_to_16bit(mask)
            # Note: PIL doesn't support 16-bit RGB/RGBA, convert to 8-bit for multi-channel
            if is_rgba or is_rgb:
                print(f"Warning: 16-bit {'RGBA' if is_rgba else 'RGB'} not supported by PIL, converting {file_path.name} to 8-bit")
                data = MaskGenerator.masks_to_8bit(mask)
                mode = "RGBA" if is_rgba else "RGB"
            else:
                mode = "I;16"
        else:
            raise ValueError(f"Invalid bit depth: {bit_depth}. Must be 8 or 16.")

        try:
            # Create PIL Image
            img = Image.fromarray(data, mode=mode)

            # Save to file
            img.save(file_path)

        except Exception as e:
            raise IOError(f"Failed to save mask PNG: {str(e)}")

    @staticmethod
    def validate_export_resolution(
        masks: Dict[str, np.ndarray], expected_resolution: Tuple[int, int]
    ) -> bool:
        """Validate that all masks match expected resolution.

        Args:
            masks: Dictionary of mask name -> numpy array
            expected_resolution: (width, height) tuple

        Returns:
            True if all masks match resolution
        """
        expected_height, expected_width = expected_resolution

        for name, mask in masks.items():
            if mask is None:
                continue

            height, width = mask.shape
            if width != expected_width or height != expected_height:
                return False

        return True

    @staticmethod
    def get_export_info(masks: Dict[str, np.ndarray], bit_depth: int = 8) -> dict:
        """Get information about export size and details.

        Args:
            masks: Dictionary of mask name -> numpy array
            bit_depth: Bit depth for export

        Returns:
            Dictionary with export information
        """
        info = {
            "num_masks": len([m for m in masks.values() if m is not None]),
            "bit_depth": bit_depth,
            "masks": {},
        }

        for name, mask in masks.items():
            if mask is None:
                continue

            height, width = mask.shape
            bytes_per_pixel = 1 if bit_depth == 8 else 2
            estimated_size = width * height * bytes_per_pixel

            info["masks"][name] = {
                "resolution": f"{width}x{height}",
                "estimated_size_kb": estimated_size / 1024,
            }

        total_size = sum(m["estimated_size_kb"] for m in info["masks"].values())
        info["total_estimated_size_kb"] = total_size

        return info

    @staticmethod
    def export_foliage_manifest(project: Project, file_path: Path):
        """Export foliage manifest JSON for Unreal Engine import.

        NEW (Phase 2.4): Generates foliage_manifest.json containing:
        - Layer definitions (overall layers + sub-layers)
        - RGBA channel mappings (RGB for sub-layers, A for alpha mask)
        - Species assignments per sub-layer
        - Species definitions from global library

        Manifest structure:
        {
            "version": "2.3",
            "layers": [
                {
                    "name": "Flowers",
                    "mask_file": "ProjectName_Mask_Flowers_rgba.png",
                    "sub_layers": [
                        {
                            "name": "Lush Plants",
                            "channel": "R",
                            "species": [
                                {
                                    "name": "wildflower",
                                    "density_multiplier": 1.2,
                                    "weight": 1.0
                                }
                            ]
                        }
                    ]
                }
            ],
            "species_library": {
                "wildflower": { ... species definition ... }
            }
        }

        NOTE: RGBA packing - R/G/B contain up to 3 sub-channel masks,
        Alpha channel contains the alpha (intensity) mask for the layer.

        Args:
            project: Project being exported
            file_path: Path to save manifest JSON

        Raises:
            IOError: If export fails
        """
        try:
            from models.species import get_global_library

            manifest = {
                "version": "2.3",  # Updated for Phase 2.3
                "project_name": project.name,
                "layers": [],
                "species_library": {},
                "biome_zones": []  # NEW: Phase 2.3
            }

            # Get global species library
            species_lib = get_global_library()

            # Collect all species referenced in project
            referenced_species = set()

            # Build layer definitions from intensity_layers (NEW)
            if hasattr(project, 'intensity_layers') and project.intensity_layers:
                for intensity_layer in project.intensity_layers:
                    if not intensity_layer.enabled or len(intensity_layer.subchannels) == 0:
                        # Skip disabled layers or layers without subchannels
                        continue

                    layer_def = {
                        "name": intensity_layer.name,
                        "mask_file": f"{project.name}_Mask_{intensity_layer.name}_rgba.png",
                        "sub_layers": []
                    }

                    # Map subchannels to RGB channels
                    channel_names = ["R", "G", "B"]
                    for i, subchannel in enumerate(intensity_layer.subchannels):
                        channel = channel_names[i] if i < 3 else "None"

                        sub_layer_def = {
                            "name": subchannel.name,
                            "channel": channel,
                            "species": []
                        }

                        # Add species assignments
                        for assignment in subchannel.species_assignments:
                            species_name = assignment.species_name
                            referenced_species.add(species_name)

                            sub_layer_def["species"].append({
                                "name": species_name,
                                "density_multiplier": assignment.density_multiplier,
                                "weight": assignment.weight
                            })

                        layer_def["sub_layers"].append(sub_layer_def)

                    manifest["layers"].append(layer_def)
            # LEGACY: Fall back to custom_masks if intensity_layers not present
            elif hasattr(project.rules, 'custom_masks'):
                for layer_name, mask_layer in project.rules.custom_masks.items():
                    if len(mask_layer.sub_layers) == 0:
                        # No sub-layers, skip (no species assignments)
                        continue

                    layer_def = {
                        "name": layer_name,
                        "mask_file": f"{project.name}_Mask_{layer_name}_rgba.png",
                        "sub_layers": []
                    }

                    # Map sub-layers to RGB channels
                    channel_names = ["R", "G", "B"]
                    for i, sub_layer in enumerate(mask_layer.sub_layers):
                        channel = channel_names[i] if i < 3 else "None"

                        sub_layer_def = {
                            "name": sub_layer.name,
                            "channel": channel,
                            "species": []
                        }

                        # Add species assignments
                        for assignment in sub_layer.species_assignments:
                            species_name = assignment.species_name
                            referenced_species.add(species_name)

                            sub_layer_def["species"].append({
                                "name": species_name,
                                "density_multiplier": assignment.density_multiplier,
                                "weight": assignment.weight
                            })

                        layer_def["sub_layers"].append(sub_layer_def)

                    manifest["layers"].append(layer_def)

            # Add species definitions for all referenced species
            for species_name in referenced_species:
                species = species_lib.get_species(species_name)
                if species:
                    manifest["species_library"][species_name] = species.to_dict()
                else:
                    # Species referenced but not found in library
                    print(f"Warning: Species '{species_name}' referenced but not found in library")

            # Add biome zones (NEW: Phase 2.3)
            if project.biome_zones:
                enabled_zones = project.biome_zones.list_enabled_zones()
                for zone in enabled_zones:
                    zone_def = {
                        "id": zone.id,
                        "name": zone.name,
                        "priority": zone.priority,
                        "density_multiplier": zone.modifiers.density_multiplier,
                        "layer_overrides": zone.modifiers.layer_overrides.copy(),
                        "disabled_layers": zone.modifiers.disabled_layers.copy(),
                        # Note: vertices not exported (biome mask PNG contains rasterized zones)
                    }
                    manifest["biome_zones"].append(zone_def)

            # Write manifest JSON
            with open(file_path, 'w') as f:
                json.dump(manifest, f, indent=2)

            print(f"Exported foliage manifest: {file_path}")

        except Exception as e:
            raise IOError(f"Failed to export foliage manifest: {str(e)}")
