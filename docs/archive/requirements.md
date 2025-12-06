# Program Requirements Document
**Project Name:** Path-Based Procedural Foliage Mask Generator  
**Target Engine:** Unreal Editor 5.5  
**Author:** (you)  
**Date:** 2025-11-22  

## 1. Purpose / Problem Statement
Creating believable terrain decoration in Unreal (foliage, grass, flowers, dirt trails) is time‑consuming when done manually. The Unreal foliage brush produces high quality results but requires painstaking manual painting. This project builds an external application that takes a heightmap and user‑drawn path splines, then generates a set of image masks to drive procedural landscape materials and foliage distribution in Unreal based on distance‑from‑path rules.

## 2. Goals
1. Import a **16‑bit grayscale heightmap PNG** as the world base.
2. Allow users to draw/edit **path splines** over the terrain in a top‑down view.
3. Generate **distance‑based mask textures** that Unreal can use to:
   - Paint **dirt material** on the spline.
   - Spawn **flowers / small plants** near the spline.
   - Spawn **long grass** far from the spline.
4. Export masks in consistent formats, aligned to the original heightmap resolution and coordinate system.

## 3. Non‑Goals (Out of Scope for v1)
- Full terrain sculpting or erosion simulation.
- Biome‑level rules beyond the path‑distance system.
- Real‑time in‑engine spline editing (this is an external tool).
- Automatic pathfinding / road generation (user draws paths).
- Foliage placement inside this tool (only masks are generated).

## 4. Users / Personas
- **Solo UE developer / world builder:** wants quick, repeatable terrain dressing.
- **Technical artist:** wants controllable mask inputs for landscape materials.
- **Procedural environment designer:** iterates on trails/roads and foliage rules.

## 5. Key Concepts
- **Heightmap:** 16‑bit grayscale PNG defining landscape elevation.
- **Spline Path:** user‑drawn polyline or bezier spline in world space.
- **Distance Field:** per‑pixel distance to nearest spline segment.
- **Masks:** grayscale or multi‑channel images where pixel values represent suitability/weight for a terrain layer or foliage type.

## 6. Inputs
### 6.1 Heightmap
- Format: **PNG, 16‑bit grayscale**
- Resolution: arbitrary square/rectangular (e.g., 2048×2048, 4033×4033)
- Coordinate basis: image pixel space maps directly to UE landscape XY.

### 6.2 Path Splines
- Created in‑tool.
- Stored internally as a list of control points with spline interpolation.
- Import/export format (v1): JSON spline file (see §10).

### 6.3 Rule Parameters
User‑configurable scalar values controlling mask falloff, widths, etc. (see §7.5).

## 7. Functional Requirements
### 7.1 Project Setup
FR‑1: The tool shall allow the user to create a new project by importing a heightmap PNG.  
FR‑2: The tool shall display the heightmap in a top‑down 2D orthographic view.  
FR‑3: The tool shall store project settings (heightmap path, resolution, rules, splines).

### 7.2 Spline Authoring
FR‑4: The tool shall allow the user to draw one or more path splines on the map.  
FR‑5: The tool shall support spline editing: add/move/delete control points.  
FR‑6: The tool shall visualize splines clearly over the heightmap.  
FR‑7: The tool shall allow saving/loading spline layouts to/from JSON.

### 7.3 Distance Field Computation
FR‑8: The tool shall compute, for every pixel, the shortest distance to any spline.  
FR‑9: Distances shall be computed in **pixel units** with optional conversion to meters (based on UE landscape scale).

### 7.4 Mask Generation
FR‑10: The tool shall generate **at least three masks** aligned to heightmap resolution:

1. **Path/Dirt Mask**
   - Pixels on the spline are white (1.0).
   - Falloff to black outside a user‑defined width.
2. **Near‑Path Flowers/Small Plants Mask**
   - White in a “near band” around splines.
   - Smooth falloff at inner/outer edges.
3. **Far‑From‑Path Long Grass Mask**
   - Black near splines.
   - White beyond a user‑defined distance.
   - Optional smooth ramp.

FR‑11: Masks shall be generated using **distance‑based rules** defined in §7.5.  
FR‑12: Masks shall be previewable in‑tool individually and as a composite overlay.

### 7.5 Rule System (Distance Bands)
FR‑13: The tool shall expose the following parameters:

**Global**
- `PathWidthPx` (default 8 px)  
- `NearBandStartPx` (default = PathWidthPx)  
- `NearBandEndPx` (default 40 px)  
- `FarBandStartPx` (default 80 px)  
- `FalloffCurve` (Linear, Smoothstep, Gaussian)

**Per Mask**
- `Enabled` toggle
- `Invert` toggle
- `Strength` multiplier (0–1)

FR‑14: Band logic example:
- Dirt mask: distance ≤ `PathWidthPx` → 1.0 else falloff to 0.
- Flowers mask: `NearBandStartPx` ≤ distance ≤ `NearBandEndPx` → 1.0 with falloff edges.
- Grass mask: distance ≥ `FarBandStartPx` → 1.0 with ramp between `NearBandEndPx` and `FarBandStartPx`.

### 7.6 Export
FR‑15: The tool shall export masks to disk in a UE‑friendly format:
- Default format: **PNG, 8‑bit grayscale** (unless user selects 16‑bit)
- Naming convention:
  - `<ProjectName>_Mask_Path.png`
  - `<ProjectName>_Mask_Flowers.png`
  - `<ProjectName>_Mask_Grass.png`
FR‑16: The tool shall export a metadata JSON file describing:
- heightmap resolution
- rule parameters
- spline file used
- generation timestamp

## 8. User Experience / UI Requirements
UR‑1: The main view shall show heightmap + spline overlay.  
UR‑2: Left panel: spline tools (draw, edit, delete, select).  
UR‑3: Right panel: rule sliders + mask toggles + preview selection.  
UR‑4: Preview modes:
- Heightmap only
- Splines only
- Individual mask preview
- Composite color preview (optional false‑color)

UR‑5: Export button produces masks + metadata in a chosen folder.

## 9. System / Technical Requirements
TR‑1: Must handle heightmaps up to at least **8192×8192** without crashing.  
TR‑2: Distance field generation should complete within:
- ≤ 5 seconds for 2k maps
- ≤ 20 seconds for 8k maps (desktop GPU/CPU).  
TR‑3: Distance computation should be deterministic and repeatable.

## 10. Data Formats
### 10.1 Spline JSON
```json
{
  "splines": [
    {
      "id": "path_01",
      "closed": false,
      "points": [
        {"x": 120.5, "y": 430.2},
        {"x": 200.0, "y": 460.0},
        {"x": 310.8, "y": 515.4}
      ]
    }
  ]
}
```
- `x,y` are in pixel coordinates relative to heightmap (origin top‑left).

### 10.2 Metadata JSON
```json
{
  "heightmap": {
    "file": "MyMap.png",
    "width": 4033,
    "height": 4033
  },
  "rules": {
    "PathWidthPx": 8,
    "NearBandStartPx": 8,
    "NearBandEndPx": 40,
    "FarBandStartPx": 80,
    "FalloffCurve": "Smoothstep"
  },
  "exports": [
    "MyProject_Mask_Path.png",
    "MyProject_Mask_Flowers.png",
    "MyProject_Mask_Grass.png"
  ],
  "generated_at": "2025-11-22T09:00:00-05:00"
}
```

## 11. Unreal Engine Integration Notes
IN‑1: Masks are intended for:
- **Landscape material layer blending** (dirt/grass/etc).
- **Procedural foliage spawners** using landscape layer or runtime virtual texture sampling.

IN‑2: The exported masks must match UE landscape scale. If the landscape XY scale differs from heightmap pixels, the user must set a conversion ratio in the tool (future enhancement).

## 12. Validation & Acceptance Criteria
AC‑1: Importing a valid 16‑bit PNG displays correct resolution and image.  
AC‑2: User can draw at least one spline, save project, reload with splines intact.  
AC‑3: Generated path mask is centered on spline, with correct width.  
AC‑4: Flowers mask activates only within NearBand range.  
AC‑5: Grass mask activates only beyond FarBandStart.  
AC‑6: Exported PNG masks align perfectly with the original heightmap when imported into Unreal as landscape layers.  
AC‑7: Re‑generating masks with same inputs yields pixel‑identical outputs.

## 13. v1 Tech Stack (Python + C++ for UE)
### 13.1 Standalone Mask Editor App (Python)
**Language / Runtime**
- Python 3.11+

**GUI**
- PySide6 (Qt for Python), using QGraphicsView/QGraphicsScene for:
  - zoom/pan top‑down map view
  - spline drawing & control handles
  - mask preview overlays

**Image I/O + Numeric Core**
- Pillow: load/save 16‑bit grayscale PNGs and 8‑bit exports
- NumPy: array math for masks
- OpenCV (cv2): rasterization help, distance transform, blur/morphology
- SciPy (optional): extra falloff curve options

**Geometry / Splines**
- Sample user splines into dense polylines (Catmull‑Rom or Bezier)
- Shapely (optional) for robust distance/geometry operations

**Distance Field Approach**
- Rasterize spline(s) into a binary image
- Use `cv2.distanceTransform` to compute per‑pixel shortest distance
- Apply band rules to produce masks

**Packaging**
- PyInstaller to produce a Windows desktop executable (single‑file or portable folder)

### 13.2 Unreal Editor Plugin (C++)
**Plugin Type**
- UE 5.5 Editor‑only C++ plugin

**Responsibilities**
1. Import exported mask PNGs into Content Browser as `UTexture2D`
2. Apply correct texture settings for data masks:
   - sRGB OFF
   - Grayscale compression (TC_Grayscale or equivalent)
   - Optional no‑mipmaps for crisp mask boundaries
3. (Optional v1.5) Import spline JSON and spawn UE spline actors/components matching pixel coordinates

**Key UE APIs**
- AssetTools / UFactory for texture import
- Texture settings via UTexture2D and editor utilities
- Landscape layer info helpers if auto‑assigning layers

### 13.3 Tool Handshake
Disk‑based contract (simple and stable):
```
/MyProjectExport/
  MyProject_Mask_Path.png
  MyProject_Mask_Flowers.png
  MyProject_Mask_Grass.png
  MyProject_Splines.json
  MyProject_Metadata.json
```

## 14. Future Enhancements (v2+)
- Multi‑biome rules (distance‑from‑path + slope + height bands).
- Import UE spline data directly.
- Multi‑channel packed masks (RGB = dirt/flowers/grass).
- GPU‑accelerated distance fields.
- Noise modulation so bands look organic.
- Erosion aware paths (cut/fill).
