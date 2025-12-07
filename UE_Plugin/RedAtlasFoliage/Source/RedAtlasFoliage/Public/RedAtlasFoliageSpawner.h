// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "UObject/NoExportTypes.h"
#include "RedAtlasFoliageSpawner.generated.h"

class URedAtlasMaskLayer;
class URedAtlasMaskProcessor;
class URedAtlasFoliageComponent;
class UHierarchicalInstancedStaticMeshComponent;
class ALandscape;
struct FRedAtlasFoliageType;

/**
 * Helper class for spawning foliage instances using HISM components.
 * Handles grid-based generation, Poisson disk sampling, and instance placement.
 */
UCLASS()
class REDATLASFOLIAGE_API URedAtlasFoliageSpawner : public UObject
{
	GENERATED_BODY()

public:
	URedAtlasFoliageSpawner();

	// ========================================
	// Main Generation API
	// ========================================

	/**
	 * Generate all foliage for the landscape based on mask layers.
	 * @param OwnerActor - Actor that owns the HISM components
	 * @param Component - Red Atlas foliage component (for HISM management)
	 * @param Layers - Array of mask layers
	 * @param MaskProcessor - Helper for mask sampling
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @param GridCellSize - Size of grid cells for generation
	 * @param Seed - Random seed
	 * @param MaxInstancesPerFrame - Max instances per frame (0 = unlimited)
	 */
	void GenerateFoliage(
		AActor* OwnerActor,
		URedAtlasFoliageComponent* Component,
		const TArray<URedAtlasMaskLayer*>& Layers,
		URedAtlasMaskProcessor* MaskProcessor,
		const FVector& WorldOrigin,
		const FVector& WorldSize,
		float GridCellSize,
		int32 Seed,
		int32 MaxInstancesPerFrame);

	// ========================================
	// Spawning Helpers
	// ========================================

	/**
	 * Spawn foliage instances for a specific grid cell.
	 * @param Component - Foliage component
	 * @param WinningLayer - Layer that won at this cell
	 * @param CellCenter - Center of grid cell in world space
	 * @param CellSize - Size of grid cell
	 * @param MaskIntensity - Intensity of winning mask at cell center
	 * @param Seed - Random seed for this cell
	 * @param Landscape - Landscape to spawn on (for Z tracing)
	 */
	void SpawnFoliageForCell(
		URedAtlasFoliageComponent* Component,
		URedAtlasMaskLayer* WinningLayer,
		const FVector2D& CellCenter,
		float CellSize,
		float MaskIntensity,
		int32 Seed,
		ALandscape* Landscape);

	/**
	 * NEW: Spawn foliage for a cell using ALL layers with weighted probability selection.
	 * Samples all layer masks at each spawn position and uses their intensities as probabilities.
	 * Example: Tree mask=128, Flower mask=64 → 2:1 ratio → 66.7% tree, 33.3% flower.
	 * This creates natural blending between layers.
	 *
	 * @param Component - Foliage component
	 * @param Layers - All mask layers to consider
	 * @param MaskProcessor - Mask processor for sampling textures
	 * @param CellCenter - Center of grid cell in world space
	 * @param CellSize - Size of grid cell
	 * @param WorldOrigin - World origin for UV mapping
	 * @param WorldSize - World size for UV mapping
	 * @param Seed - Random seed for this cell
	 * @param Landscape - Landscape to spawn on (for Z tracing)
	 */
	void SpawnFoliageForCellAllLayers(
		URedAtlasFoliageComponent* Component,
		const TArray<URedAtlasMaskLayer*>& Layers,
		URedAtlasMaskProcessor* MaskProcessor,
		const FVector2D& CellCenter,
		float CellSize,
		const FVector& WorldOrigin,
		const FVector& WorldSize,
		int32 Seed,
		ALandscape* Landscape);

	/**
	 * Spawn foliage for a specific chunk (streaming version).
	 * @param Component - Foliage component
	 * @param Layers - Array of mask layers
	 * @param MaskProcessor - Helper for mask sampling
	 * @param ChunkIndex - Chunk grid index (X, Y)
	 * @param ChunkSize - Size of chunk in world units
	 * @param GridCellSize - Size of individual grid cells
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @param Seed - Random seed
	 * @param OutChunkInstanceData - Output: map of mesh -> instance indices spawned
	 * @return Number of instances spawned
	 */
	int32 GenerateFoliageForChunk(
		URedAtlasFoliageComponent* Component,
		const TArray<URedAtlasMaskLayer*>& Layers,
		URedAtlasMaskProcessor* MaskProcessor,
		const FIntPoint& ChunkIndex,
		float ChunkSize,
		float GridCellSize,
		const FVector& WorldOrigin,
		const FVector& WorldSize,
		int32 Seed,
		TMap<UStaticMesh*, TArray<int32>>& OutChunkInstanceData);

	/**
	 * Calculate number of instances to spawn based on density and mask intensity.
	 * @param FoliageType - Foliage type configuration
	 * @param MaskIntensity - Mask intensity (0-1)
	 * @param CellArea - Area of spawn cell in square units
	 * @param RandomStream - Random stream for Gaussian sampling
	 * @return Number of instances to spawn
	 */
	static int32 CalculateInstanceCount(
		const FRedAtlasFoliageType& FoliageType,
		float MaskIntensity,
		float CellArea,
		FRandomStream& RandomStream);

	// ========================================
	// Poisson Disk Sampling
	// ========================================

	/**
	 * Generate random positions using Poisson disk sampling for natural distribution.
	 * @param CellOrigin - Origin of cell (2D)
	 * @param CellSize - Size of cell
	 * @param MinDistance - Minimum distance between points
	 * @param Seed - Random seed
	 * @param MaxAttempts - Max attempts per point (default 30)
	 * @return Array of 2D positions
	 */
	static TArray<FVector2D> GeneratePoissonDiskSampling(
		const FVector2D& CellOrigin,
		float CellSize,
		float MinDistance,
		int32 Seed,
		int32 MaxAttempts = 30);

	/**
	 * Simple random jittered grid sampling (faster alternative to Poisson).
	 * @param CellOrigin - Origin of cell (2D)
	 * @param CellSize - Size of cell
	 * @param InstanceCount - Number of instances to generate
	 * @param JitterAmount - Amount of random jitter (0-1, relative to grid cell size)
	 * @param Seed - Random seed
	 * @return Array of 2D positions
	 */
	static TArray<FVector2D> GenerateJitteredGrid(
		const FVector2D& CellOrigin,
		float CellSize,
		int32 InstanceCount,
		float JitterAmount,
		int32 Seed);

	// ========================================
	// Landscape Tracing
	// ========================================

	/**
	 * Trace down to landscape surface to get Z height and surface normal.
	 * @param World - World context
	 * @param Position - World position (XY valid, Z can be anything)
	 * @param OutHitResult - Output hit result with location and normal
	 * @return True if hit landscape
	 */
	static bool TraceLandscape(
		UWorld* World,
		const FVector& Position,
		FHitResult& OutHitResult);

	// ========================================
	// Transform Generation
	// ========================================

	/**
	 * Generate instance transform from foliage type settings.
	 * @param FoliageType - Foliage type configuration
	 * @param SpawnPosition - World position to spawn at
	 * @param SurfaceNormal - Surface normal from landscape
	 * @param RandomStream - Random stream for consistent randomness
	 * @return Instance transform
	 */
	static FTransform GenerateInstanceTransform(
		const FRedAtlasFoliageType& FoliageType,
		const FVector& SpawnPosition,
		const FVector& SurfaceNormal,
		FRandomStream& RandomStream);

private:

	/** Helper to build FRandomStream with seed */
	static FRandomStream MakeRandomStream(int32 Seed);

	/**
	 * Spawn foliage for a cell and track instance indices (for streaming).
	 * @param Component - Foliage component
	 * @param WinningLayer - Layer that won at this cell
	 * @param CellCenter - Center of grid cell
	 * @param CellSize - Size of grid cell
	 * @param MaskIntensity - Mask intensity at cell
	 * @param Seed - Random seed
	 * @param Landscape - Landscape to spawn on
	 * @param OutInstanceData - Output: map of mesh -> instance indices added
	 * @return Number of instances spawned
	 */
	int32 SpawnFoliageForCellWithTracking(
		URedAtlasFoliageComponent* Component,
		URedAtlasMaskLayer* WinningLayer,
		const FVector2D& CellCenter,
		float CellSize,
		float MaskIntensity,
		int32 Seed,
		ALandscape* Landscape,
		TMap<UStaticMesh*, TArray<int32>>& OutInstanceData);
};
