**Red Atlas – Procedural Foliage Mask Generator v2**
====================================================

### **Requirements Document**

**1\. Overview**
================

Red Atlas v2 expands the existing spline-based foliage mask generator into a full **biome-aware, environment-driven vegetation system**. The aim is to solve the homogeneity of foliage distribution by integrating height, hydrology, slope, macro-scale noise, and in-tool species assignment.

The system consists of:

*   A **Python-based authoring tool** (mask generation, rules, preview)
    
*   An **Unreal Engine 5 runtime module** (mask sampling, layer blending, foliage spawning)
    
*   A shared **foliage metadata manifest** connecting tool-defined species with UE mesh assets.
    

**2\. Goals**
=============

1.  Introduce environmental variation to prevent homogeneous biomes.
    
2.  Allow vegetation to change by **height, slope, water proximity**, and **macro noise**.
    
3.  Support **user-defined biome zones** with species-level control.
    
4.  Integrate **foliage species definitions inside the tool** (no hardcoded UE foliage types).
    
5.  Provide **rich, debuggable previews** for all influences.
    
6.  Extend UE runtime to consume expanded mask and species data.
    

**3\. Functional Requirements**
===============================

**3.1 Height-Based Influence**
------------------------------

### **Requirements**

*   Tool must derive a normalized heightmap from imported 16-bit PNG.
    
*   Each Mask Layer must support:
    
    *   **MinHeight** (world units)
        
    *   **MaxHeight**
        
    *   **Falloff Curve** (linear, smoothstep, exponential)
        
*   Combined mask intensity must factor height influence multiplicatively.
    
*   Preview mode: **"Height Influence Only"** to visualize height gating.
    

**3.2 Hydrology Influence**
---------------------------

### **Requirements**

*   App may import one or more hydrology masks:
    
    *   Water bodies
        
    *   Wetness / flow accumulation
        
*   For each layer:
    
    *   **Enable Hydrology Influence**
        
    *   **Distance-to-water profile** (min/max, falloff)
        
    *   **Wetness curve**
        
*   Mask generator must compute a **distance-to-water raster**.
    

**3.3 Slope-Based Influence**
-----------------------------

### **Requirements**

*   Tool computes a slope map from heightmap derivatives.
    
*   Per-layer constraints:
    
    *   **MinSlope**
        
    *   **MaxSlope**
        
    *   **Falloff curve**
        
*   Used to prevent trees on cliffs and encourage shrubs/grass on slopes.
    

**3.4 Macro-Scale Noise Mask**
------------------------------

### **Requirements**

*   Global Perlin/fBM noise system:
    
    *   Seed
        
    *   Frequency
        
    *   Octaves
        
    *   Gain / Contrast
        
*   Per-layer noise blending mode:
    
    *   **Multiply**, **Add**, **Subtract**, **Max**, **Min**
        
*   Preview mode: **“Noise Only”** and **“Combined Noise Influence”**.
    

**3.5 Biome Zones (Large-Scale Variation)**
-------------------------------------------

### **Requirements**

*   User can draw **Biome Zones** as polygons or splines.
    
*   Zones apply modifiers to affected areas:
    
    *   Density multipliers
        
    *   Enable/disable layers
        
    *   Override noise frequency
        
*   Exported as a biome mask to UE.
    

**3.6 Foliage Species Library**
-------------------------------

### **Requirements**

*   Tool includes a **Foliage Species Editor** where user can define species such as:
    
    *   Name
        
    *   MeshAssets (one or many UE asset paths)
        
    *   BaseDensity
        
    *   MinimumDistance
        
    *   ScaleRange
        
    *   RotationRange
        
    *   Randomization parameters
        
*   Species are stored in a JSON library file.
    

**3.7 Species-to-Layer Assignment**
-----------------------------------

### **Requirements**

*   Each Mask Layer contains a list of **species entries**:
    
    *   One or more species
        
    *   Per-species density multiplier
        
    *   Per-species noise modulation
        
    *   Optional slope/height/water overrides
        
*   GUI supports:
    
    *   Add species
        
    *   Remove species
        
    *   Reorder
        
    *   Duplicate species entries
        

**3.8 Composite Mask Generation**
---------------------------------

### **Requirements**

Mask generator must produce the following raster outputs:

1.  Heightmap (normalized)
    
2.  Slope map
    
3.  Hydrology distance/wetness maps
    
4.  Global noise mask
    
5.  Combined per-layer masks (float 0.0–1.0)
    
6.  Composite RGB mask (preview and optional export)
    

*   All masks must be exportable as 8-bit or 16-bit PNGs.
    

**3.9 Enhanced Spline Influence (Paths)**
-----------------------------------------

### **Requirements**

Existing path → near → far logic is extended to add:

*   **Species Bias Curve**Species can be favored or suppressed near paths.
    
*   **Spline-Based Exclusion Zones**Trees or large bushes can be disallowed within a radius.
    

Mask generator must derive a **distance field** per spline and use it to weight layers.

**4\. Unreal Engine Runtime Requirements**
==========================================

**4.1 Mask Processor Enhancements**
-----------------------------------

### **Requirements**

*   Add support for:
    
    *   Height influence
        
    *   Slope influence
        
    *   Hydrology influence
        
    *   Noise influence
        
    *   Biome zone modulation
        
*   Intensities combined before probability-based layer selection.
    

**4.2 Layer Selection Logic**
-----------------------------

Current UE layer selection is intensity-weighted random selection. Extend this to support:

*   Deterministic seeded random per grid cell
    
*   Override priority based on biome zone rules
    
*   Optional deterministic “strongest layer wins” mode
    

**4.3 Foliage Spawner**
-----------------------

### **Requirements**

Support expanded metadata:

*   Per-species density multipliers
    
*   MinimumDistance (Poisson sampling)
    
*   Random scale/rotation per species
    
*   Species-level collision, culling, shadow settings
    
*   Read species definitions from exported foliage\_manifest.json
    

UE Module must:

*   Map species names to UStaticMesh assets at load time
    
*   Spawn foliage with biome + environmental modifiers applied
    

**4.4 Runtime Biome Overrides (Optional)**
------------------------------------------

### **Requirements**

Gameplay systems may modify vegetation at runtime:

*   Remove or reduce species in a radius
    
*   Seasonal swaps (replace species sets)
    
*   Burn scars or snow coverage blending into masks
    

**5\. UI & Workflow Requirements**
==================================

**5.1 New Panels**
------------------

### **Height Panel**

*   Min/Max sliders
    
*   Falloff curve dropdown
    

### **Slope Panel**

*   Preview slope map
    
*   Min/Max slope sliders
    

### **Hydrology Panel**

*   Import hydrology mask(s)
    
*   Distance-based controls
    

### **Species Editor**

*   Asset list entry
    
*   Density controls
    
*   Parameter sliders
    

### **Biome Zones Panel**

*   Polygon drawing tools
    
*   Per-zone rule overrides
    

**5.2 Preview Modes**
---------------------

New preview modes available in the viewport:

*   Height Map
    
*   Slope Map
    
*   Water Distance Map
    
*   Noise Map
    
*   Combined Mask
    
*   Layer-by-layer influence view
    
*   Composite biome heatmap
    

**6\. Export Requirements**
===========================

**6.1 Export Bundle**
---------------------

When exporting, the tool must generate:

*   /masks/\*.png – All generated masks
    
*   /manifest/foliage\_manifest.json – Species + layer mapping
    
*   /manifest/biomes.json – Biome definitions
    
*   /manifest/rules.json – Range values, influence weights
    
*   /project\_snapshot.json – Full reproducible state file
    

**6.2 Unreal Import Behavior**
------------------------------

UE5 plugin should:

*   Automatically detect exports in a directory
    
*   Load species and map names → mesh assets
    
*   Create all Mask Layers in UE and assign textures
    
*   Apply density & rules to URedAtlasFoliageComponent
    

**7\. Performance & Stability Requirements**
============================================

**7.1 Caching**
---------------

*   Cache slope map, height map, water distance, and noise maps.
    
*   Cache mask blending results unless rules change.
    
*   Allow async processing for heavy raster steps.
    

**7.2 Streaming Improvements**
------------------------------

*   Prioritize biome boundaries in streaming logic.
    
*   Graceful fallback: lower density during heavy loads.
    

**8\. Debugging Tools**
=======================

**8.1 In-App Debugging**
------------------------

*   Visualize any influence map by toggling overlays.
    
*   Show per-layer intensity distribution histograms.
    

**8.2 UE Debugging**
--------------------

*   Draw grid cells with chosen layer color.
    
*   Debug text showing:
    
    *   Mask intensity
        
    *   Species density
        
    *   Height/Slope/Wetness values
        

**9\. Non-Functional Requirements**
===================================

*   **Performance:** Must generate a 4096×4096 mask in ≤ 2 seconds on modern hardware.
    
*   **Compatibility:** UE 5.5+, Python 3.11+, Qt6.
    
*   **Determinism:** Same seed + same masks must yield identical foliage layouts.
    
*   **Extensibility:** Species definitions must support adding new parameters later.
    
*   **Stability:** No crashes when incomplete masks or missing species definitions.
    

**10\. Future Extensions (Not Required v2)**
============================================

*   GPU-accelerated mask generation
    
*   Seasonal biome animation
    
*   Weather-driven dynamic foliage growth
    
*   Procedural trees (SpeedTree integration)