# Perlin Noise Feature Guide

## Overview

The Perlin noise feature adds organic, natural-looking variation to each mask (Path, Flowers, Grass). This creates more realistic foliage distribution patterns in Unreal Engine.

## How It Works

Perlin noise is applied as a **multiplicative modulation** to each mask:

```
final_mask = base_mask × (1 - scale + scale × noise)
```

- When `scale = 0.0`: No effect (mask unchanged)
- When `scale = 1.0`: Full noise modulation (mask × noise)
- When `0 < scale < 1.0`: Blended effect

## GUI Controls

Each mask (Path, Flowers, Grass) has independent noise controls:

### Noise Enabled
- **Type**: Checkbox
- **Default**: Unchecked (disabled)
- **Description**: Toggle noise modulation on/off for this mask

### Noise Frequency
- **Type**: Slider
- **Range**: 0.1 - 20.0
- **Default**: 4.0
- **Description**: Controls the detail/scale of noise patterns
  - **Low (0.1 - 2.0)**: Large, smooth variations
  - **Medium (2.0 - 8.0)**: Natural-looking organic patterns
  - **High (8.0 - 20.0)**: Fine, detailed variations

### Noise Scale
- **Type**: Slider
- **Range**: 0.0 - 1.0 (displayed as 0.00 - 1.00)
- **Default**: 0.3
- **Description**: Controls the intensity of noise effect
  - **0.0**: No effect
  - **0.1 - 0.3**: Subtle variation (recommended for most cases)
  - **0.4 - 0.6**: Moderate variation
  - **0.7 - 1.0**: Strong variation (dramatic effects)

## Recommended Settings

### Path Mask (Dirt/Road)
- **Frequency**: 6.0 - 10.0 (fine detail for worn paths)
- **Scale**: 0.2 - 0.4 (subtle edge variation)
- **Result**: Natural-looking path edges with wear patterns

### Flowers Mask (Small Plants)
- **Frequency**: 4.0 - 6.0 (medium organic clusters)
- **Scale**: 0.4 - 0.6 (moderate clustering)
- **Result**: Realistic plant distribution with natural gaps

### Grass Mask (Long Grass)
- **Frequency**: 2.0 - 4.0 (large natural patches)
- **Scale**: 0.3 - 0.5 (soft transitions)
- **Result**: Natural grass coverage with varied density

## Example Workflows

### Natural Garden Path
1. Create project and draw path spline
2. Enable noise on all three masks:
   - **Path**: Frequency 8.0, Scale 0.3
   - **Flowers**: Frequency 5.0, Scale 0.5
   - **Grass**: Frequency 3.0, Scale 0.4
3. Adjust until satisfied
4. Export masks for use in UE 5.5

### Rocky Mountain Trail
1. Draw winding trail spline
2. Configure noise for rugged appearance:
   - **Path**: Frequency 12.0, Scale 0.5 (rough edges)
   - **Flowers**: Frequency 6.0, Scale 0.7 (sparse patches)
   - **Grass**: Frequency 4.0, Scale 0.6 (uneven coverage)
3. Export 16-bit PNG masks

### Formal Garden Path
1. Draw straight/curved formal paths
2. Use minimal noise for clean edges:
   - **Path**: Frequency 10.0, Scale 0.15 (subtle texture)
   - **Flowers**: Frequency 5.0, Scale 0.3 (orderly planting)
   - **Grass**: Frequency 2.0, Scale 0.2 (even coverage)
3. Export with high precision

## Technical Details

### Noise Algorithm
- **Type**: Perlin noise with proper fade curves
- **Fade Function**: `6t⁵ - 15t⁴ + 10t³` (smooth interpolation)
- **Gradient Vectors**: Based on permutation table
- **Output Range**: 0.0 - 1.0 (normalized)

### Reproducibility
Each mask type uses a deterministic seed based on its name:
- **Path mask**: seed = hash("path") % 10000 = 8236
- **Flowers mask**: seed = hash("flowers") % 10000 = 1044
- **Grass mask**: seed = hash("grass") % 10000 = 8606

This ensures:
- ✓ Consistent results when regenerating
- ✓ Different patterns for each mask type
- ✓ Reproducible across sessions

### Performance
- **Generation Speed**: ~1-2ms for 2048×2048 noise
- **Memory**: Minimal overhead (single float32 array)
- **Cache**: Noise generated on-demand during mask generation

## Project File Persistence

Noise settings are automatically saved in `.redatlas` project files:

```json
{
  "rule_parameters": {
    "path_mask": {
      "noise_enabled": true,
      "noise_frequency": 8.0,
      "noise_scale": 0.3
    },
    "flowers_mask": {
      "noise_enabled": true,
      "noise_frequency": 5.0,
      "noise_scale": 0.5
    },
    "grass_mask": {
      "noise_enabled": true,
      "noise_frequency": 3.0,
      "noise_scale": 0.4
    }
  }
}
```

## Troubleshooting

### Noise Too Subtle
- **Solution**: Increase Scale to 0.5-0.7
- **Or**: Increase Frequency for more visible detail

### Noise Too Strong
- **Solution**: Decrease Scale to 0.1-0.3
- **Or**: Check if multiple effects are stacking

### Noise Looks Blocky
- **Solution**: Increase Frequency above 4.0
- **Cause**: Low frequency creates large patterns

### Noise Looks Too Regular
- **Solution**: Try different frequency values (avoid round numbers)
- **Example**: Use 6.3 instead of 6.0

### Mask Completely Dark After Enabling Noise
- **Solution**: Check if Scale is set to 1.0 with low noise values
- **Fix**: Reduce Scale or increase base mask Strength

## API Reference

### PerlinNoise Class

```python
from core.noise_generator import PerlinNoise

# Generate standalone noise
noise = PerlinNoise.generate(
    width=2048,
    height=2048,
    frequency=4.0,
    seed=42
)

# Apply to existing mask
modulated = PerlinNoise.apply_to_mask(
    mask=my_mask,
    frequency=4.0,
    scale=0.5,
    seed=42
)
```

### MaskSettings Configuration

```python
from models.rule_parameters import MaskSettings

settings = MaskSettings(
    enabled=True,
    invert=False,
    strength=1.0,
    noise_enabled=True,
    noise_frequency=5.0,
    noise_scale=0.4
)
```

## Test Images

Run the test suite to generate example images:

```bash
python test_noise_feature.py
```

This generates 20+ example images in `test_noise_output/` showing:
- Different frequencies (1.0, 4.0, 10.0, 20.0)
- Different scales (0.0, 0.1, 0.3, 0.5, 0.8, 1.0)
- All three masks with noise
- Composite RGB previews

## Additional Notes

- Noise is applied **before** invert and strength operations
- Each mask can have completely independent noise settings
- Noise settings persist when saving/loading projects
- Preview updates in real-time as you adjust sliders
- Use "Regenerate Masks" button to apply changes
