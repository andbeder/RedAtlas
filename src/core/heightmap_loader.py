"""Heightmap loading and validation module."""

from pathlib import Path
from typing import Tuple, Optional
import numpy as np
from PIL import Image

from models.heightmap import Heightmap


class HeightmapLoadError(Exception):
    """Exception raised when heightmap loading fails."""

    pass


class HeightmapLoader:
    """Handles loading and validation of 16-bit grayscale heightmap PNGs."""

    @staticmethod
    def validate_png_format(file_path: Path) -> Tuple[bool, Optional[str]]:
        """Validate that a PNG file meets heightmap requirements.

        Args:
            file_path: Path to PNG file

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not file_path.exists():
            return False, f"File does not exist: {file_path}"

        if file_path.suffix.lower() not in [".png"]:
            return False, f"File must be PNG format, got: {file_path.suffix}"

        try:
            with Image.open(file_path) as img:
                # Check if image is grayscale
                if img.mode not in ["L", "I", "I;16"]:
                    return False, f"Image must be grayscale, got mode: {img.mode}"

                # Check resolution
                width, height = img.size
                if width < 1 or height < 1:
                    return False, f"Invalid resolution: {width}x{height}"

                if width > 8192 or height > 8192:
                    return (
                        False,
                        f"Resolution {width}x{height} exceeds maximum 8192x8192",
                    )

                return True, None

        except Exception as e:
            return False, f"Error reading PNG: {str(e)}"

    @staticmethod
    def load_heightmap(file_path: Path) -> Heightmap:
        """Load a 16-bit grayscale PNG as a heightmap.

        Args:
            file_path: Path to PNG file

        Returns:
            Heightmap instance

        Raises:
            HeightmapLoadError: If loading or validation fails
        """
        # Validate file
        is_valid, error_msg = HeightmapLoader.validate_png_format(file_path)
        if not is_valid:
            raise HeightmapLoadError(error_msg)

        try:
            # Load image
            with Image.open(file_path) as img:
                # Convert to numpy array
                # PIL loads 16-bit images as mode 'I' (32-bit int)
                img_array = np.array(img)

                # Get dimensions
                height, width = img_array.shape

                # Ensure we have uint16 data
                if img_array.dtype == np.uint8:
                    # 8-bit grayscale - convert to 16-bit by scaling
                    data = img_array.astype(np.uint16) * 257  # 0-255 -> 0-65535
                elif img_array.dtype == np.uint32 or img_array.dtype == np.int32:
                    # 32-bit from PIL - clip to 16-bit range
                    data = np.clip(img_array, 0, 65535).astype(np.uint16)
                elif img_array.dtype == np.uint16:
                    data = img_array
                else:
                    # Try to convert to uint16
                    data = img_array.astype(np.uint16)

                # Create heightmap
                heightmap = Heightmap(
                    file_path=file_path, data=data, width=width, height=height
                )

                return heightmap

        except Exception as e:
            raise HeightmapLoadError(f"Failed to load heightmap: {str(e)}")

    @staticmethod
    def get_heightmap_info(file_path: Path) -> dict:
        """Get information about a heightmap file without fully loading it.

        Args:
            file_path: Path to PNG file

        Returns:
            Dictionary with width, height, mode, bit_depth
        """
        try:
            with Image.open(file_path) as img:
                # Determine bit depth
                bit_depth = 8
                if img.mode in ["I", "I;16"]:
                    bit_depth = 16

                return {
                    "width": img.size[0],
                    "height": img.size[1],
                    "mode": img.mode,
                    "bit_depth": bit_depth,
                    "file_size_bytes": file_path.stat().st_size,
                }
        except Exception as e:
            raise HeightmapLoadError(f"Failed to read heightmap info: {str(e)}")

    @staticmethod
    def create_test_heightmap(
        width: int, height: int, pattern: str = "gradient"
    ) -> Heightmap:
        """Create a test heightmap for development and testing.

        Args:
            width: Width in pixels
            height: Height in pixels
            pattern: Pattern type ('gradient', 'checkerboard', 'noise', 'flat')

        Returns:
            Heightmap instance
        """
        if pattern == "gradient":
            # Horizontal gradient
            data = np.linspace(0, 65535, width, dtype=np.uint16)
            data = np.tile(data, (height, 1))

        elif pattern == "checkerboard":
            # Checkerboard pattern
            checker_size = max(width, height) // 16
            data = np.zeros((height, width), dtype=np.uint16)
            for i in range(0, height, checker_size):
                for j in range(0, width, checker_size):
                    if (i // checker_size + j // checker_size) % 2 == 0:
                        data[
                            i : i + checker_size, j : j + checker_size
                        ] = 65535

        elif pattern == "noise":
            # Random noise
            data = np.random.randint(0, 65536, (height, width), dtype=np.uint16)

        elif pattern == "flat":
            # Flat mid-gray
            data = np.full((height, width), 32768, dtype=np.uint16)

        else:
            raise ValueError(f"Unknown pattern: {pattern}")

        return Heightmap(
            file_path=Path(f"test_{pattern}_{width}x{height}.png"),
            data=data,
            width=width,
            height=height,
        )
