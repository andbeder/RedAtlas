"""Simplex noise generator for mask modulation."""

import numpy as np
from opensimplex import OpenSimplex


class SimplexNoise:
    """OpenSimplex noise generator for organic-looking noise patterns.

    Simplex noise is superior to Perlin noise:
    - No directional artifacts
    - Computationally faster
    - Better visual quality with less grid-like patterns
    """

    @staticmethod
    def generate(width: int, height: int, frequency: float = 4.0, seed: int = 0) -> np.ndarray:
        """Generate Simplex noise.

        Args:
            width: Width of output array
            height: Height of output array
            frequency: Noise frequency as pixel wavelength (number of pixels per noise cycle)
                      Higher values = larger features, lower values = more detail
            seed: Random seed for reproducibility

        Returns:
            2D array of noise values in range [0, 1]
        """
        # Create OpenSimplex generator with seed
        gen = OpenSimplex(seed=seed)

        # Create coordinate grids
        # Convert pixel wavelength to number of cycles
        # frequency is in pixels, so scale factor = 1 / frequency
        scale = 1.0 / max(frequency, 1.0)

        # Pre-allocate output array
        noise = np.zeros((height, width), dtype=np.float32)

        # Generate noise for each pixel
        # OpenSimplex.noise2 returns values in range [-1, 1]
        for y in range(height):
            for x in range(width):
                noise[y, x] = gen.noise2(x * scale, y * scale)

        # Normalize to [0, 1]
        noise = (noise + 1.0) / 2.0
        return noise

    @staticmethod
    def generate_octaves(
        width: int,
        height: int,
        octaves: int = 4,
        base_frequency: float = 2.0,
        persistence: float = 0.5,
        seed: int = 0,
    ) -> np.ndarray:
        """Generate multi-octave Simplex noise (fractal Brownian motion).

        Args:
            width: Width of output array
            height: Height of output array
            octaves: Number of octaves to combine
            base_frequency: Base frequency (doubled each octave)
            persistence: Amplitude multiplier per octave (0-1)
            seed: Random seed

        Returns:
            2D array of noise values in range [0, 1]
        """
        noise = np.zeros((height, width), dtype=np.float32)
        amplitude = 1.0
        max_value = 0.0

        for i in range(octaves):
            frequency = base_frequency * (2 ** i)
            octave_noise = SimplexNoise.generate(
                width, height, frequency, seed + i
            )
            noise += octave_noise * amplitude
            max_value += amplitude
            amplitude *= persistence

        # Normalize to [0, 1]
        noise /= max_value
        return noise

    @staticmethod
    def apply_to_mask(
        mask: np.ndarray,
        frequency: float = 4.0,
        scale: float = 0.5,
        seed: int = 0,
    ) -> np.ndarray:
        """Apply Simplex noise modulation to a mask.

        Noise is normalized around 0, so with strength=1.0, noise ranges from -1 to +1.
        This is overlaid on the mask BEFORE clipping, allowing supersaturated values
        to interact properly with noise.

        Args:
            mask: Input mask (can have values > 1.0 for supersaturation)
            frequency: Noise frequency in pixel wavelength
            scale: Noise strength (0 = no noise, 1 = full range from -1 to +1)
            seed: Random seed

        Returns:
            Modulated mask with noise applied (not clipped, can exceed [0, 1])
        """
        if scale <= 0.0:
            return mask

        height, width = mask.shape

        # Generate noise in [0, 1] range
        noise = SimplexNoise.generate(width, height, frequency, seed)

        # Normalize noise around 0: convert [0, 1] to [-1, +1]
        noise_centered = (noise - 0.5) * 2.0

        # Apply noise as an additive overlay with strength
        # scale=1.0 means noise ranges from -1 to +1
        modulated = mask + (noise_centered * scale)

        # DO NOT clip here - clipping happens at the final stage
        return modulated.astype(np.float32)

    @staticmethod
    def apply_to_mask_additive(
        mask: np.ndarray,
        frequency: float = 4.0,
        scale: float = 0.2,
        seed: int = 0,
    ) -> np.ndarray:
        """Apply Simplex noise additively to a mask.

        Args:
            mask: Input mask (0-1 values)
            frequency: Noise frequency
            scale: Noise intensity (0 = no noise, 1 = full addition)
            seed: Random seed

        Returns:
            Modulated mask with additive noise
        """
        if scale <= 0.0:
            return mask

        height, width = mask.shape

        # Generate noise centered at 0
        noise = SimplexNoise.generate(width, height, frequency, seed)
        noise = (noise - 0.5) * 2  # Convert to [-1, 1]

        # Add noise to mask
        modulated = mask + noise * scale

        # Clamp to [0, 1]
        return np.clip(modulated, 0.0, 1.0).astype(np.float32)


# Backward compatibility alias
PerlinNoise = SimplexNoise
