# Unreal Engine 5.5 Integration Plan
## Red Atlas Automated Foliage System

**Goal:** Create a C++ plugin for UE 5.5 that reads exported Red Atlas masks and automatically spawns foliage based on mask hierarchy, density, and static mesh assignments.

---

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Plugin Structure](#plugin-structure)
3. [Core Components](#core-components)
4. [Data Structures](#data-structures)
5. [Implementation Phases](#implementation-phases)
6. [API Design](#api-design)
7. [Integration Workflow](#integration-workflow)
8. [Performance Considerations](#performance-considerations)

---

## Architecture Overview

### High-Level Flow
```
Red Atlas Export → UE Import → Mask Processing → Foliage Spawning → Runtime Updates
```

### Key Principles
- **Inverted Hierarchy**: Higher priority masks (higher numbers) override lower priority masks
- **Threshold-Based**: Any mask value > 0 triggers foliage placement for that layer
- **Density-Driven**: Mask intensity (0-1) modulates foliage density per mesh
- **Non-Destructive**: Masks can be reimported and foliage regenerated

---

## Plugin Structure

```
RedAtlasFoliage/
├── Source/
│   ├── RedAtlasFoliage/
│   │   ├── Public/
│   │   │   ├── RedAtlasFoliageComponent.h         # Main actor component
│   │   │   ├── RedAtlasMaskLayer.h                # Mask layer configuration
│   │   │   ├── RedAtlasFoliageType.h              # Foliage mesh + density settings
│   │   │   ├── RedAtlasMaskProcessor.h            # Mask sampling and processing
│   │   │   ├── RedAtlasFoliageSpawner.h           # Instance spawning logic
│   │   │   ├── RedAtlasLandscapePainter.h         # Landscape material layer painting
│   │   │   └── RedAtlasEditorUtilities.h          # Editor-only helpers
│   │   ├── Private/
│   │   │   ├── RedAtlasFoliageComponent.cpp
│   │   │   ├── RedAtlasMaskLayer.cpp
│   │   │   ├── RedAtlasFoliageType.cpp
│   │   │   ├── RedAtlasMaskProcessor.cpp
│   │   │   ├── RedAtlasFoliageSpawner.cpp
│   │   │   ├── RedAtlasLandscapePainter.cpp
│   │   │   └── RedAtlasEditorUtilities.cpp
│   │   └── RedAtlasFoliage.Build.cs
│   └── RedAtlasFoliageEditor/                     # Editor-only module
│       ├── Public/
│       │   └── RedAtlasImporter.h                 # Import wizard
│       ├── Private/
│       │   └── RedAtlasImporter.cpp
│       └── RedAtlasFoliageEditor.Build.cs
├── Content/
│   └── EditorUtilities/
│       └── BP_RedAtlasPreview.uasset              # Preview blueprint
└── RedAtlasFoliage.uplugin
```

---

## Core Components

### 1. RedAtlasFoliageComponent
**Purpose:** Main actor component that manages the entire foliage system for a landscape.

**Responsibilities:**
- Store mask layer hierarchy
- Manage foliage type assignments
- Coordinate mask processing and spawning
- Handle editor regeneration
- Serialize configuration

**Key Properties:**
```cpp
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
TArray<URedAtlasMaskLayer*> MaskLayers;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
UTexture2D* Heightmap;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
FVector WorldOrigin;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
FVector WorldSize;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
int32 RandomSeed;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
bool bAutoRegenerate;
```

---

### 2. RedAtlasMaskLayer
**Purpose:** Represents a single mask layer with priority, texture, and foliage assignments.

**Key Properties:**
```cpp
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
FString LayerName;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
int32 Priority; // Higher = overrides lower

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
UTexture2D* MaskTexture; // Grayscale mask (0-1)

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
TArray<FRedAtlasFoliageType> FoliageTypes;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
bool bEnabled;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
float IntensityThreshold; // Default: 0.0 (any value > 0)

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material")
UMaterialInterface* LandscapeMaterial; // Material to paint on landscape (e.g., dirt, grass, leaves)

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material")
FName LandscapeLayerName; // Name of landscape layer to paint (e.g., "Dirt", "Grass")

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material")
bool bPaintLandscapeMaterial; // Enable/disable landscape material painting
```

---

### 3. RedAtlasFoliageType
**Purpose:** Configuration for a single static mesh foliage type within a mask layer.

**Key Properties:**
```cpp
USTRUCT(BlueprintType)
struct FRedAtlasFoliageType
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    UStaticMesh* Mesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    float BaseDensity; // Instances per square meter (e.g., 0.5 = 1 instance per 2m²)

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    float DensityMultiplier; // Modulated by mask intensity (0-1)

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    FFloatInterval ScaleRange; // Random scale variation (min, max)

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    FFloatInterval RotationRange; // Random rotation variation (min, max)

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    bool bAlignToSurface; // Align to landscape normal

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    float SurfaceAlignmentStrength; // 0-1, how much to align

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    FVector PositionOffset; // Local offset from spawn point

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    int32 CullDistance; // Distance at which instances are culled

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
    bool bCastShadows;
};
```

---

### 4. RedAtlasMaskProcessor
**Purpose:** Process mask textures, sample intensities, and determine winning layer per pixel.

**Key Methods:**
```cpp
// Sample mask intensity at world position
float SampleMaskIntensity(UTexture2D* Mask, const FVector2D& WorldPos);

// Determine which mask layer wins at a given position
URedAtlasMaskLayer* GetWinningLayer(const TArray<URedAtlasMaskLayer*>& Layers, const FVector2D& WorldPos);

// Build priority map for entire landscape (optimization)
TMap<FIntPoint, URedAtlasMaskLayer*> BuildLayerPriorityMap(const TArray<URedAtlasMaskLayer*>& Layers, FIntPoint Resolution);

// Convert world position to mask UV coordinates
FVector2D WorldToMaskUV(const FVector& WorldPos, const FVector& WorldOrigin, const FVector& WorldSize);

// Read pixel data from texture (handles 8-bit and 16-bit)
TArray<uint16> ReadMaskPixels(UTexture2D* Texture);
```

**Algorithm: GetWinningLayer**
```cpp
URedAtlasMaskLayer* GetWinningLayer(const TArray<URedAtlasMaskLayer*>& Layers, const FVector2D& WorldPos)
{
    URedAtlasMaskLayer* WinningLayer = nullptr;
    int32 HighestPriority = -1;

    // Iterate layers in priority order (highest first)
    for (URedAtlasMaskLayer* Layer : Layers)
    {
        if (!Layer->bEnabled) continue;

        float Intensity = SampleMaskIntensity(Layer->MaskTexture, WorldPos);

        // Check if mask is active at this position (threshold check)
        if (Intensity > Layer->IntensityThreshold)
        {
            // Higher priority wins
            if (Layer->Priority > HighestPriority)
            {
                WinningLayer = Layer;
                HighestPriority = Layer->Priority;
            }
        }
    }

    return WinningLayer;
}
```

---

### 5. RedAtlasFoliageSpawner
**Purpose:** Spawn foliage instances using Hierarchical Instanced Static Mesh (HISM) components.

**Key Methods:**
```cpp
// Generate all foliage for the landscape
void GenerateFoliage(AActor* OwnerActor, const TArray<URedAtlasMaskLayer*>& Layers, const FVector& WorldOrigin, const FVector& WorldSize, int32 Seed);

// Spawn foliage for a single layer at a specific position
void SpawnFoliageAtPosition(const FVector& WorldPos, URedAtlasMaskLayer* Layer, float MaskIntensity, int32 Seed);

// Calculate number of instances to spawn based on density and mask intensity
int32 CalculateInstanceCount(float BaseDensity, float MaskIntensity, float CellArea);

// Generate random positions within a grid cell using Poisson disk sampling
TArray<FVector> GeneratePoissonDiskSampling(const FVector2D& CellOrigin, float CellSize, float MinDistance, int32 Seed);

// Create or get HISM component for a static mesh
UHierarchicalInstancedStaticMeshComponent* GetOrCreateHISMComponent(AActor* OwnerActor, UStaticMesh* Mesh);

// Clear all existing foliage instances
void ClearAllFoliage(AActor* OwnerActor);
```

**Spawning Algorithm:**
```cpp
void GenerateFoliage(AActor* OwnerActor, ...)
{
    // 1. Clear existing foliage
    ClearAllFoliage(OwnerActor);

    // 2. Divide landscape into grid cells (e.g., 100x100 units)
    float CellSize = 100.0f; // Configurable
    int32 CellsX = FMath::CeilToInt(WorldSize.X / CellSize);
    int32 CellsY = FMath::CeilToInt(WorldSize.Y / CellSize);

    // 3. Process each cell
    for (int32 X = 0; X < CellsX; ++X)
    {
        for (int32 Y = 0; Y < CellsY; ++Y)
        {
            FVector2D CellOrigin = FVector2D(WorldOrigin) + FVector2D(X * CellSize, Y * CellSize);
            FVector2D CellCenter = CellOrigin + FVector2D(CellSize * 0.5f);

            // 4. Determine winning layer at cell center
            URedAtlasMaskLayer* WinningLayer = GetWinningLayer(Layers, CellCenter);

            if (!WinningLayer) continue;

            // 5. Sample mask intensity at cell center
            float MaskIntensity = SampleMaskIntensity(WinningLayer->MaskTexture, CellCenter);

            // 6. Spawn foliage for each type in winning layer
            for (const FRedAtlasFoliageType& FoliageType : WinningLayer->FoliageTypes)
            {
                // Calculate instance count based on density and mask intensity
                float EffectiveDensity = FoliageType.BaseDensity * FoliageType.DensityMultiplier * MaskIntensity;
                float CellArea = CellSize * CellSize;
                int32 InstanceCount = FMath::RoundToInt(EffectiveDensity * CellArea / 10000.0f); // Convert to m²

                // Generate random positions using Poisson disk sampling
                TArray<FVector> SpawnPositions = GeneratePoissonDiskSampling(CellOrigin, CellSize, FoliageType.MinDistance, Seed + X * CellsY + Y);

                // Spawn instances
                UHierarchicalInstancedStaticMeshComponent* HISM = GetOrCreateHISMComponent(OwnerActor, FoliageType.Mesh);

                for (int32 i = 0; i < FMath::Min(InstanceCount, SpawnPositions.Num()); ++i)
                {
                    FVector SpawnPos = SpawnPositions[i];

                    // Trace to landscape to get Z position and surface normal
                    FHitResult HitResult;
                    if (TraceLandscape(SpawnPos, HitResult))
                    {
                        SpawnPos.Z = HitResult.Location.Z;

                        // Build transform
                        FTransform InstanceTransform;
                        InstanceTransform.SetLocation(SpawnPos + FoliageType.PositionOffset);

                        // Random scale
                        float RandomScale = FMath::RandRange(FoliageType.ScaleRange.Min, FoliageType.ScaleRange.Max);
                        InstanceTransform.SetScale3D(FVector(RandomScale));

                        // Random rotation
                        FRotator RandomRotation;
                        RandomRotation.Yaw = FMath::RandRange(FoliageType.RotationRange.Min, FoliageType.RotationRange.Max);

                        // Align to surface if enabled
                        if (FoliageType.bAlignToSurface)
                        {
                            FRotator SurfaceRotation = HitResult.Normal.Rotation();
                            RandomRotation = FMath::Lerp(RandomRotation, SurfaceRotation, FoliageType.SurfaceAlignmentStrength);
                        }

                        InstanceTransform.SetRotation(RandomRotation.Quaternion());

                        // Add instance to HISM
                        HISM->AddInstance(InstanceTransform);
                    }
                }
            }
        }
    }

    // 7. Build spatial acceleration structures for all HISM components
    for (UHierarchicalInstancedStaticMeshComponent* HISM : HISMComponents)
    {
        HISM->BuildTreeIfOutdated(true, false);
    }
}
```

---

### 6. RedAtlasLandscapePainter
**Purpose:** Paint landscape material layers based on mask hierarchy to match foliage placement.

**Responsibilities:**
- Paint landscape layers using UE's Landscape Edit Layers API
- Apply materials (dirt, grass, leaves, etc.) based on winning mask
- Blend between adjacent layers for smooth transitions
- Respect mask intensity for material opacity

**Key Methods:**
```cpp
// Paint all landscape layers from masks
void PaintLandscapeLayers(ALandscape* Landscape, const TArray<URedAtlasMaskLayer*>& Layers, const FVector& WorldOrigin, const FVector& WorldSize);

// Paint a single landscape layer at a position
void PaintLayerAtPosition(ALandscape* Landscape, const FName& LayerName, const FVector2D& WorldPos, float Intensity);

// Get or create landscape layer info
ULandscapeLayerInfoObject* GetOrCreateLayerInfo(ALandscape* Landscape, const FName& LayerName);

// Sample winning layer and paint landscape
void ApplyMaskToLandscape(ALandscape* Landscape, URedAtlasMaskLayer* WinningLayer, const FVector2D& WorldPos, float MaskIntensity);

// Clear all landscape layer painting
void ClearLandscapeLayers(ALandscape* Landscape, const TArray<FName>& LayerNames);
```

**Painting Algorithm:**
```cpp
void PaintLandscapeLayers(ALandscape* Landscape, ...)
{
    // 1. Get landscape component resolution
    int32 ComponentSizeQuads = Landscape->ComponentSizeQuads;
    int32 SubsectionSizeQuads = Landscape->SubsectionSizeQuads;

    // 2. Iterate over landscape components
    for (ULandscapeComponent* Component : Landscape->LandscapeComponents)
    {
        // 3. Get paint layer for each mask layer
        for (URedAtlasMaskLayer* MaskLayer : Layers)
        {
            if (!MaskLayer->bPaintLandscapeMaterial) continue;

            ULandscapeLayerInfoObject* LayerInfo = GetOrCreateLayerInfo(Landscape, MaskLayer->LandscapeLayerName);
            if (!LayerInfo) continue;

            // 4. Get heightmap data for this component
            TArray<uint8> WeightData;
            WeightData.SetNumZeroed(FMath::Square(ComponentSizeQuads + 1));

            // 5. For each vertex in component, determine weight from mask
            for (int32 Y = 0; Y <= ComponentSizeQuads; ++Y)
            {
                for (int32 X = 0; X <= ComponentSizeQuads; ++X)
                {
                    // Convert component vertex to world position
                    FVector WorldPos = Component->GetComponentTransform().TransformPosition(
                        FVector(X * Landscape->GetActorScale().X, Y * Landscape->GetActorScale().Y, 0)
                    );

                    FVector2D WorldPos2D(WorldPos.X, WorldPos.Y);

                    // Determine winning layer at this position
                    URedAtlasMaskLayer* WinningLayer = GetWinningLayer(Layers, WorldPos2D);

                    // If this mask wins, paint at full intensity
                    uint8 Weight = 0;
                    if (WinningLayer == MaskLayer)
                    {
                        float MaskIntensity = SampleMaskIntensity(MaskLayer->MaskTexture, WorldPos2D);
                        Weight = FMath::Clamp(FMath::RoundToInt(MaskIntensity * 255.0f), 0, 255);
                    }

                    WeightData[Y * (ComponentSizeQuads + 1) + X] = Weight;
                }
            }

            // 6. Apply weight data to landscape layer
            Component->SetWeightmapLayerData(LayerInfo, WeightData);
        }
    }

    // 7. Rebuild landscape collision and rendering
    Landscape->RequestLayersContentUpdateForceAll();
}
```

**Integration with Foliage Generation:**
```cpp
// In RedAtlasFoliageComponent::RegenerateFoliage()
void URedAtlasFoliageComponent::RegenerateFoliage()
{
    // 1. Clear existing foliage
    ClearFoliage();

    // 2. Paint landscape layers (if enabled)
    if (ALandscape* Landscape = FindLandscapeActor())
    {
        RedAtlasLandscapePainter::PaintLandscapeLayers(Landscape, MaskLayers, WorldOrigin, WorldSize);
    }

    // 3. Generate foliage instances
    GenerateFoliageInternal();
}
```

**Landscape Layer Setup:**
- Each `RedAtlasMaskLayer` can specify a `LandscapeLayerName` (e.g., "Dirt", "Grass", "Leaves")
- The painter creates or finds the corresponding `ULandscapeLayerInfoObject`
- Weight painting is applied using UE's landscape editing API
- Materials can blend based on weight values (0-255)

---

### 7. RedAtlasImporter (Editor Only)
**Purpose:** Import wizard for bringing Red Atlas exports into UE.

**Features:**
- Browse for export folder
- Auto-detect mask textures and metadata
- Parse metadata JSON to extract layer names and priorities
- Create RedAtlasFoliageComponent with pre-configured layers
- Import heightmap and masks as Texture2D assets
- Set up proper texture import settings (no sRGB, no mipmaps, grayscale compression)

**Import Settings:**
```cpp
TextureSettings.CompressionSettings = TC_Grayscale; // or TC_Displacementmap for 16-bit
TextureSettings.SRGB = false;
TextureSettings.MipGenSettings = TMGS_NoMipmaps;
TextureSettings.LODGroup = TEXTUREGROUP_WorldNormalMap; // High quality
```

---

## Data Structures

### Mask Layer Hierarchy Example
```
Priority 3: Long Grass Layer
  - Mask: LongGrass_Mask.png
  - Foliage: [Grass_A (density=1.0), Grass_B (density=0.5)]

Priority 2: Flowers Layer
  - Mask: Flowers_Mask.png
  - Foliage: [Flower_A (density=0.3), Flower_B (density=0.2)]

Priority 1: Small Plants Layer
  - Mask: SmallPlants_Mask.png
  - Foliage: [Plant_A (density=0.5)]

Priority 0: Path Layer (LOWEST - implicit, appears where others are 0)
  - Mask: Path_Mask.png
  - Foliage: [Dirt_Decal (density=0.1), Rock_Small (density=0.05)]
```

### Winning Layer Resolution Example
```
At Position (100, 200):
  - Path mask intensity: 0.8
  - Small Plants mask intensity: 0.0
  - Flowers mask intensity: 0.4
  - Long Grass mask intensity: 0.0

Result: Flowers layer wins (priority 2, intensity > 0)
Spawn: Flower_A and Flower_B with density modulated by 0.4
```

---

## Implementation Phases

### Phase 1: Core Plugin Setup (Week 1)
**Tasks:**
- Create plugin structure and build files
- Implement RedAtlasMaskLayer and RedAtlasFoliageType data structures
- Implement RedAtlasFoliageComponent skeleton
- Set up editor module for custom UI

**Deliverables:**
- Compilable plugin with basic data structures
- Component visible in editor with properties panel

---

### Phase 2: Mask Processing (Week 1-2)
**Tasks:**
- Implement RedAtlasMaskProcessor
- Write mask sampling logic (world position → UV → pixel intensity)
- Implement GetWinningLayer algorithm with priority resolution
- Add support for 8-bit and 16-bit mask textures
- Write unit tests for mask sampling accuracy

**Deliverables:**
- Functional mask processing with hierarchy support
- Debug visualization showing winning layer per position

---

### Phase 3: Foliage Spawning (Week 2-3)
**Tasks:**
- Implement RedAtlasFoliageSpawner
- Write HISM component management (create, cache, clear)
- Implement Poisson disk sampling for natural distribution
- Add landscape tracing for Z position and normals
- Implement density calculation with mask intensity modulation
- Add transform randomization (scale, rotation, alignment)

**Deliverables:**
- Working foliage spawning with HISM components
- Configurable density and randomization parameters

---

### Phase 4: Editor Integration (Week 3-4)
**Tasks:**
- Implement RedAtlasImporter wizard
- Add "Import Red Atlas Export" menu item
- Parse metadata JSON from Red Atlas export
- Auto-configure mask layers with priorities
- Add "Regenerate Foliage" button to component
- Add layer preview visualization in viewport
- Implement live parameter updates (optional auto-regenerate)

**Deliverables:**
- One-click import workflow
- Interactive editor with regeneration support

---

### Phase 5: Optimization & Polish (Week 4-5)
**Tasks:**
- Implement chunked generation for large landscapes (async)
- Add spatial partitioning for faster layer lookups
- Implement culling distance per foliage type
- Add LOD support for HISM instances
- Profile and optimize mask sampling (cache reads)
- Add progress bar for generation
- Write comprehensive documentation

**Deliverables:**
- Production-ready performance
- User documentation and tutorials

---

### Phase 6: Advanced Features (Optional)
**Tasks:**
- Runtime foliage updates (edit masks, regenerate regions)
- Blend zones between layers (soft transitions)
- Exclusion volumes (prevent foliage in specific areas)
- Wind animation parameters per foliage type
- Integration with UE Foliage Painting tool
- Blueprint API for runtime manipulation

---

## API Design

### Blueprint-Accessible Methods

```cpp
// Regenerate all foliage from masks
UFUNCTION(BlueprintCallable, Category = "Red Atlas")
void RegenerateFoliage();

// Add a new mask layer at runtime
UFUNCTION(BlueprintCallable, Category = "Red Atlas")
URedAtlasMaskLayer* AddMaskLayer(const FString& Name, UTexture2D* Mask, int32 Priority);

// Remove a mask layer
UFUNCTION(BlueprintCallable, Category = "Red Atlas")
void RemoveMaskLayer(URedAtlasMaskLayer* Layer);

// Query winning layer at world position (debug)
UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
URedAtlasMaskLayer* GetLayerAtPosition(const FVector& WorldPosition);

// Clear all foliage instances
UFUNCTION(BlueprintCallable, Category = "Red Atlas")
void ClearFoliage();

// Get total instance count
UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
int32 GetTotalInstanceCount() const;
```

---

## Integration Workflow

### Step 1: Export from Red Atlas
1. Create masks in Red Atlas Python app
2. Export masks as 8-bit or 16-bit PNG
3. Export metadata JSON with layer names and priorities
4. Export splines JSON (optional, for reference)

**Expected Export Structure:**
```
Exports/
├── MyProject_Heightmap.png
├── MyProject_Mask_Path.png
├── MyProject_Mask_SmallPlants.png
├── MyProject_Mask_Flowers.png
├── MyProject_Mask_LongGrass.png
├── MyProject_Splines.json
└── MyProject_Metadata.json
```

**Metadata JSON Format:**
```json
{
  "project_name": "MyProject",
  "heightmap_resolution": [4096, 4096],
  "masks": [
    {
      "name": "Path",
      "filename": "MyProject_Mask_Path.png",
      "priority": 0,
      "band_start_px": 0,
      "band_end_px": 8
    },
    {
      "name": "SmallPlants",
      "filename": "MyProject_Mask_SmallPlants.png",
      "priority": 1,
      "band_start_px": 8,
      "band_end_px": 30
    },
    {
      "name": "Flowers",
      "filename": "MyProject_Mask_Flowers.png",
      "priority": 2,
      "band_start_px": 30,
      "band_end_px": 80
    },
    {
      "name": "LongGrass",
      "filename": "MyProject_Mask_LongGrass.png",
      "priority": 3,
      "band_start_px": 80,
      "band_end_px": 150
    }
  ],
  "random_seed": 12345,
  "generation_timestamp": "2025-11-26T18:00:00"
}
```

---

### Step 2: Import to Unreal Engine
1. Open UE project with RedAtlasFoliage plugin enabled
2. **Tools → Red Atlas → Import Export Folder**
3. Browse to export folder
4. Importer reads metadata and creates assets:
   - Imports heightmap as Texture2D
   - Imports each mask as Texture2D (proper settings)
   - Creates RedAtlasFoliageComponent actor
   - Auto-configures mask layers from metadata
5. Place RedAtlasFoliageComponent actor in level

---

### Step 3: Configure Foliage Assets
1. Select RedAtlasFoliageComponent in outliner
2. For each mask layer in Details panel:
   - Expand layer properties
   - Add foliage types to "Foliage Types" array
   - Assign static mesh for each type
   - Configure density (e.g., 0.5 = 1 instance per 2m²)
   - Set scale range (e.g., 0.8 - 1.2)
   - Set rotation range (e.g., 0 - 360 for random yaw)
   - Enable/disable surface alignment
   - Set culling distance
3. Configure world origin and size to match landscape bounds

---

### Step 4: Generate Foliage
1. Click **"Regenerate Foliage"** button in Details panel
2. Progress bar shows generation status
3. Foliage instances appear using HISM components
4. Adjust parameters and regenerate as needed

---

### Step 5: Iterate (Optional)
1. Edit masks in Red Atlas
2. Re-export to same folder (overwrites masks)
3. In UE, click "Reimport All Masks" button
4. Click "Regenerate Foliage"
5. Foliage updates to match new masks

---

## Performance Considerations

### Target Performance
- **Generation Time**: < 10 seconds for 4096×4096 landscape with 4 layers
- **Instance Count**: Support 1M+ instances using HISM
- **Memory**: < 500MB for mask textures and instance data
- **Runtime**: 60 FPS with proper culling and LODs

### Optimization Strategies

1. **Spatial Partitioning**
   - Divide landscape into chunks (e.g., 512×512 units)
   - Generate foliage per chunk in parallel
   - Use TArray<FAsyncTask> for multi-threading

2. **Mask Caching**
   - Read mask pixel data once and cache in TArray<uint16>
   - Use FColor/FLinearColor for fast lookups
   - Pre-compute winning layer map for entire landscape

3. **HISM Optimization**
   - Use one HISM component per unique static mesh
   - Enable clustering and culling
   - Set appropriate LOD distances
   - Use instanced rendering (automatic with HISM)

4. **Poisson Disk Sampling**
   - Use fast approximation (grid-based rejection)
   - Pre-generate samples for common cell sizes
   - Cache random number generator per cell

5. **Landscape Tracing**
   - Use landscape collision component (faster than full trace)
   - Batch traces using async queries
   - Cache Z heights for flat terrain regions

6. **Memory Management**
   - Stream mask textures on demand
   - Unload unused masks after generation
   - Use compressed texture formats (BC4 for grayscale)

---

## Testing Plan

### Unit Tests
- Mask sampling accuracy (known UV → expected intensity)
- Priority resolution (layer hierarchy correctness)
- Density calculation (instances per area)
- Poisson disk distribution (min distance validation)

### Integration Tests
- Full foliage generation pipeline
- Reimport workflow (mask updates)
- HISM component management (no leaks)
- Performance benchmarks (generation time, memory)

### Manual Tests
- Visual correctness (foliage appears where masks are active)
- Layer priority (higher layers override lower)
- Density modulation (mask intensity affects count)
- Edge cases (overlapping masks, zero-intensity regions)

---

## C++ Code Snippets

### RedAtlasFoliageComponent.h (Excerpt)
```cpp
#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RedAtlasFoliageComponent.generated.h"

class URedAtlasMaskLayer;
class UHierarchicalInstancedStaticMeshComponent;

UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class REDATLASFOLIAGE_API URedAtlasFoliageComponent : public USceneComponent
{
    GENERATED_BODY()

public:
    URedAtlasFoliageComponent();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
    TArray<URedAtlasMaskLayer*> MaskLayers;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
    UTexture2D* Heightmap;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
    FVector WorldOrigin;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
    FVector WorldSize;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas")
    int32 RandomSeed;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation")
    float GridCellSize; // Default: 100.0f

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation")
    bool bAutoRegenerate;

    UFUNCTION(BlueprintCallable, Category = "Red Atlas")
    void RegenerateFoliage();

    UFUNCTION(BlueprintCallable, Category = "Red Atlas")
    void ClearFoliage();

    UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
    int32 GetTotalInstanceCount() const;

protected:
    virtual void BeginPlay() override;

private:
    UPROPERTY()
    TArray<UHierarchicalInstancedStaticMeshComponent*> HISMComponents;

    void GenerateFoliageInternal();
    UHierarchicalInstancedStaticMeshComponent* GetOrCreateHISMComponent(UStaticMesh* Mesh);
};
```

---

## Next Steps

1. **Create Plugin Boilerplate**
   - Use UE Plugin Wizard to generate RedAtlasFoliage plugin
   - Set up build files with required modules (Landscape, Foliage, EditorScriptingUtilities)

2. **Implement Data Structures**
   - Create URedAtlasMaskLayer class
   - Create FRedAtlasFoliageType struct
   - Create URedAtlasFoliageComponent class

3. **Implement Core Logic**
   - Write mask sampling in RedAtlasMaskProcessor
   - Write foliage spawning in RedAtlasFoliageSpawner
   - Connect to component's RegenerateFoliage method

4. **Build Editor Tools**
   - Create import wizard UI
   - Add toolbar buttons and menu items
   - Implement metadata JSON parsing

5. **Test and Optimize**
   - Profile generation performance
   - Optimize mask sampling and HISM management
   - Write documentation

---

## Dependencies

### Required UE Modules
- `Core`
- `CoreUObject`
- `Engine`
- `Landscape`
- `Foliage`
- `RenderCore`
- `RHI`
- `UnrealEd` (editor only)
- `EditorScriptingUtilities` (editor only)
- `AssetTools` (editor only)

### External Libraries
- **JSON Parsing**: Use UE's `Json` and `JsonUtilities` modules for metadata parsing
- **Image Loading**: Use `IImageWrapper` for PNG import (if not using built-in importer)

---

## Conclusion

This implementation plan provides a complete roadmap for integrating Red Atlas mask exports into Unreal Engine 5.5 with automated foliage placement. The system respects mask hierarchy, uses density-based spawning, and provides a streamlined editor workflow.

**Key Benefits:**
- ✅ Artist-friendly: No manual foliage painting
- ✅ Performance: HISM components with culling and LODs
- ✅ Flexibility: Runtime reconfiguration and regeneration
- ✅ Iteration: Fast mask-to-foliage workflow
- ✅ Scalability: Supports large landscapes with millions of instances

**Estimated Development Time:** 4-5 weeks for full implementation and polish.
