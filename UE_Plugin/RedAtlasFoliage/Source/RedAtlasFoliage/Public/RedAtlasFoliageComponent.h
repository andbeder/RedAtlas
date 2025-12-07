// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RedAtlasMaskLayer.h"
#include "RedAtlasFoliageComponent.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class ALandscape;
class URedAtlasMaskProcessor;
class URedAtlasFoliageSpawner;
class URedAtlasLandscapePainter;
class URedAtlasSpeciesMeshMap;

/**
 * Main component that manages Red Atlas automated foliage system.
 * Handles mask layers, foliage spawning, and landscape material painting.
 */
UCLASS(ClassGroup=(RedAtlas), meta=(BlueprintSpawnableComponent), HideCategories=(Activation, Collision, Cooking, LOD, Physics, Rendering, Replication, Tags))
class REDATLASFOLIAGE_API URedAtlasFoliageComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	URedAtlasFoliageComponent();

	// ========================================
	// Mask Layer Configuration
	// ========================================

	/** Array of mask layers in priority order (higher index = higher priority) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Instanced, Category = "Red Atlas|Layers", meta = (TitleProperty = "LayerName"))
	TArray<TObjectPtr<URedAtlasMaskLayer>> MaskLayers;

	// ========================================
	// World Mapping Configuration
	// ========================================

	/** World-space origin of the mask texture area (usually landscape minimum corner) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|World Mapping")
	FVector WorldOrigin = FVector::ZeroVector;

	/** World-space size of the mask texture area */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|World Mapping")
	FVector WorldSize = FVector(10000.0f, 10000.0f, 0.0f);

	/** Reference to the landscape actor to paint and spawn on */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|World Mapping")
	TObjectPtr<ALandscape> TargetLandscape;

	/** Whether to auto-detect landscape bounds and set WorldOrigin/WorldSize */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|World Mapping")
	bool bAutoDetectLandscapeBounds = true;

	// ========================================
	// Species Configuration (JSON Workflow)
	// ========================================

	/** Species mesh mapping asset (species_name → static_mesh) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Species")
	TObjectPtr<URedAtlasSpeciesMeshMap> SpeciesMeshMap;

	/** Path to Red Atlas species_library.json file (absolute path) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Species", meta = (FilePathFilter = "json"))
	FFilePath SpeciesLibraryJSONPath;

	/** Whether to automatically reload JSON on regenerate (recommended: true) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Species")
	bool bAutoReloadJSONOnRegenerate = true;

	/** Path to Red Atlas foliage_manifest.json file (for auto-configuration) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Species", meta = (FilePathFilter = "json"))
	FFilePath FoliageManifestJSONPath;

	/** Manual texture assignments: Map layer names to mask textures (e.g., "Trees" → Trees_rgba.png) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Species", meta = (TitleProperty = "LayerName"))
	TMap<FString, TObjectPtr<UTexture2D>> LayerTextures;

	/** Auto-configure mask layers from foliage manifest JSON */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas|Species")
	void ConfigureFromManifest();

	// ========================================
	// Generation Settings
	// ========================================

	/** Random seed for procedural generation (matches Red Atlas project seed) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation")
	int32 RandomSeed = 12345;

	/** Number of random spawn attempts per grid cell (higher = denser, slower. Tune based on MinimumDistance) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation", meta = (ClampMin = "10", ClampMax = "10000", UIMin = "100", UIMax = "5000"))
	int32 TestsPerCell = 1000;

	/** Size of grid cells for spatial partitioning (cm). Smaller = better min-distance checks, more cells to iterate */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation", meta = (ClampMin = "100.0", ClampMax = "10000.0"))
	float GridCellSize = 1000.0f;

	/** Whether to automatically regenerate when parameters change in editor */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation")
	bool bAutoRegenerate = false;

	/** Whether to paint landscape materials when regenerating foliage */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation")
	bool bPaintLandscapeOnRegenerate = true;

	/** Maximum number of instances to spawn per frame (0 = unlimited, for async generation) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Generation", meta = (ClampMin = "0", ClampMax = "100000"))
	int32 MaxInstancesPerFrame = 0;

	// ========================================
	// Streaming Settings
	// ========================================

	/** Enable streaming foliage spawning (only spawn near player) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Streaming")
	bool bEnableStreaming = false;

	/** Distance from player to spawn foliage chunks (in cm) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Streaming", meta = (ClampMin = "1000.0", ClampMax = "100000.0", EditCondition = "bEnableStreaming"))
	float StreamingDistance = 5000.0f;

	/** Distance from player to unload foliage chunks (should be > StreamingDistance) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Streaming", meta = (ClampMin = "1000.0", ClampMax = "100000.0", EditCondition = "bEnableStreaming"))
	float UnloadDistance = 10000.0f;

	/** How often to check for streaming updates (in seconds) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Streaming", meta = (ClampMin = "0.1", ClampMax = "5.0", EditCondition = "bEnableStreaming"))
	float StreamingUpdateInterval = 0.5f;

	// ========================================
	// Debug Visualization
	// ========================================

	/** Whether to show debug visualization of mask layers */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Debug")
	bool bShowDebugVisualization = false;

	/** Whether to show grid cells in debug mode */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Debug")
	bool bShowDebugGrid = false;

	/** Debug visualization opacity */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Red Atlas|Debug", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float DebugVisualizationOpacity = 0.5f;

	// ========================================
	// Public API
	// ========================================

	/** Regenerate all foliage and landscape materials from masks */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas")
	void RegenerateFoliage();

	/** Clear all foliage instances without regenerating */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas")
	void ClearFoliage();

	/** Clear and repaint landscape materials */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas")
	void RepaintLandscape();

	/** Clear landscape painting for all Red Atlas layers */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas")
	void ClearLandscapePaint();

	/** Add a new mask layer at runtime */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	URedAtlasMaskLayer* AddMaskLayer(const FString& Name, UTexture2D* Mask, int32 Priority);

	/** Remove a mask layer */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	void RemoveMaskLayer(URedAtlasMaskLayer* Layer);

	/** Get the winning layer at a world position (for debugging) */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	URedAtlasMaskLayer* GetLayerAtPosition(const FVector& WorldPosition) const;

	/** Get total instance count across all HISM components */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	int32 GetTotalInstanceCount() const;

	/** Get instance count for a specific mesh */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	int32 GetInstanceCountForMesh(UStaticMesh* Mesh) const;

	/** Auto-detect landscape bounds and update WorldOrigin/WorldSize */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas")
	void DetectLandscapeBounds();

	/** Export current foliage parameters to JSON format (for copying back to species_library.json) */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas|Export")
	void ExportParametersToLog();

	/** Export current foliage parameters to JSON file */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Red Atlas|Export")
	void ExportParametersToFile(const FString& FilePath);

	/** Find or create HISM component for a static mesh (public for spawner access) */
	UHierarchicalInstancedStaticMeshComponent* GetOrCreateHISMComponent(UStaticMesh* Mesh, const FRedAtlasFoliageType& FoliageType);

	// ========================================
	// Streaming API (internal use)
	// ========================================

	/** Update streaming state (called by tick) */
	void UpdateStreaming();

	/** Get player location for streaming calculations */
	FVector GetPlayerLocation() const;

	// ========================================
	// Component Overrides
	// ========================================

	virtual void OnComponentCreated() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif

protected:

	/** Internal generation implementation */
	void GenerateFoliageInternal();

	/** Clear all HISM components */
	void ClearAllHISMComponents();

	/** Initialize helper subsystems */
	void InitializeSubsystems();

	/** Load foliage for a specific chunk */
	void LoadChunk(const FIntPoint& ChunkIndex, float ChunkSize);

	/** Unload foliage for a specific chunk */
	void UnloadChunk(const FIntPoint& ChunkIndex, float ChunkSize);

private:

	/** Structure to track instance indices for a chunk */
	struct FChunkInstanceData
	{
		/** Map of Mesh -> Array of instance indices in that mesh's HISM */
		TMap<UStaticMesh*, TArray<int32>> InstanceIndices;
	};

	/** Cache of HISM components, keyed by static mesh */
	UPROPERTY(Transient)
	TMap<TObjectPtr<UStaticMesh>, TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> HISMComponentCache;

	/** Map of chunk index -> instance data for that chunk */
	TMap<FIntPoint, FChunkInstanceData> ChunkInstanceData;

	/** Helper for mask processing */
	UPROPERTY(Transient)
	TObjectPtr<URedAtlasMaskProcessor> MaskProcessor;

	/** Helper for foliage spawning */
	UPROPERTY(Transient)
	TObjectPtr<URedAtlasFoliageSpawner> FoliageSpawner;

	/** Whether subsystems have been initialized */
	bool bSubsystemsInitialized = false;

	/** Last known random seed (to detect changes) */
	int32 LastRandomSeed = -1;

	/** Set of loaded chunk indices (for streaming) */
	TSet<FIntPoint> LoadedChunks;

	/** Time since last streaming update */
	float TimeSinceLastStreamingUpdate = 0.0f;

	/** Grid cells per chunk (for streaming) - chunks are larger than grid cells */
	static constexpr int32 CellsPerChunk = 10;
};
