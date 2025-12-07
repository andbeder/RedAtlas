// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"

/**
 * Spatial grid for fast O(1) minimum distance queries during foliage spawning.
 *
 * Divides world space into a grid of cells. Each cell tracks instances by mesh type,
 * allowing efficient neighbor queries for minimum distance enforcement.
 *
 * Usage:
 *   FRedAtlasSpatialGrid Grid(WorldOrigin, WorldSize, CellSize);
 *   Grid.AddInstance(Position, Mesh, InstanceIndex);
 *   bool bValid = Grid.CheckMinimumDistance(TestPoint, Mesh, MinDistance);
 */
class REDATLASFOLIAGE_API FRedAtlasSpatialGrid
{
public:
	/**
	 * Construct spatial grid.
	 *
	 * @param InWorldOrigin - World position of grid origin (bottom-left corner)
	 * @param InWorldSize - World size of grid (X and Y extent)
	 * @param InCellSize - Size of each grid cell in cm (larger = fewer cells, slower queries)
	 */
	FRedAtlasSpatialGrid(FVector2D InWorldOrigin, FVector2D InWorldSize, float InCellSize);

	/**
	 * Add instance to spatial grid for future distance queries.
	 *
	 * @param WorldPosition - World position of instance
	 * @param Mesh - Static mesh of instance (used for per-species distance checks)
	 * @param InstanceIndex - Index in HISM component (for debugging/tracking)
	 */
	void AddInstance(const FVector& WorldPosition, UStaticMesh* Mesh, int32 InstanceIndex);

	/**
	 * Check if a point violates minimum distance constraint.
	 *
	 * Returns true if point is VALID (no conflicts), false if too close to existing instance.
	 * Only checks instances of the same mesh type.
	 *
	 * @param TestPoint - World position to test
	 * @param Mesh - Static mesh to check against (only checks same mesh type)
	 * @param MinDistance - Minimum allowed distance in cm
	 * @return true if point passes min-distance check, false if too close
	 */
	bool CheckMinimumDistance(const FVector& TestPoint, UStaticMesh* Mesh, float MinDistance) const;

	/**
	 * Clear all instances from grid.
	 */
	void Clear();

	/**
	 * Get total number of instances in grid (all meshes).
	 */
	int32 GetTotalInstanceCount() const;

	/**
	 * Get number of instances for a specific mesh.
	 */
	int32 GetInstanceCount(UStaticMesh* Mesh) const;

private:
	/**
	 * Instance record stored in grid cell.
	 */
	struct FInstanceRecord
	{
		FVector Position;      // World position (XYZ)
		int32 InstanceIndex;   // Index in HISM component

		FInstanceRecord() : Position(FVector::ZeroVector), InstanceIndex(-1) {}
		FInstanceRecord(const FVector& InPos, int32 InIndex) : Position(InPos), InstanceIndex(InIndex) {}
	};

	/**
	 * Grid cell containing instances grouped by mesh type.
	 */
	struct FGridCell
	{
		// Map: Mesh → Array of instance records
		TMap<TObjectPtr<UStaticMesh>, TArray<FInstanceRecord>> InstancesByMesh;
	};

	// Grid data
	TMap<FIntPoint, FGridCell> Cells;
	FVector2D WorldOrigin;
	FVector2D WorldSize;
	float CellSize;

	/**
	 * Convert world position to grid cell coordinates.
	 * Returns cell indices (X, Y).
	 */
	FIntPoint WorldToCell(const FVector& WorldPos) const;

	/**
	 * Get all grid cells within search radius of center cell.
	 * Returns 9-cell neighborhood for typical queries (center + 8 neighbors).
	 *
	 * @param CenterCell - Center cell coordinates
	 * @param SearchRadius - Search radius in cm
	 * @return Array of cell coordinates to check
	 */
	TArray<FIntPoint> GetNeighborCells(FIntPoint CenterCell, float SearchRadius) const;

	/**
	 * Check if cell coordinates are within grid bounds.
	 */
	bool IsCellValid(FIntPoint Cell) const;
};
