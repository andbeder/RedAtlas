// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasSpatialGrid.h"
#include "Engine/StaticMesh.h"

FRedAtlasSpatialGrid::FRedAtlasSpatialGrid(FVector2D InWorldOrigin, FVector2D InWorldSize, float InCellSize)
	: WorldOrigin(InWorldOrigin)
	, WorldSize(InWorldSize)
	, CellSize(InCellSize)
{
	check(InCellSize > 0.0f);
}

void FRedAtlasSpatialGrid::AddInstance(const FVector& WorldPosition, UStaticMesh* Mesh, int32 InstanceIndex)
{
	if (!Mesh)
	{
		return;
	}

	// Convert world position to cell coordinates
	FIntPoint CellCoords = WorldToCell(WorldPosition);

	// Get or create cell
	FGridCell& Cell = Cells.FindOrAdd(CellCoords);

	// Add instance to mesh-specific array
	TArray<FInstanceRecord>& Instances = Cell.InstancesByMesh.FindOrAdd(Mesh);
	Instances.Add(FInstanceRecord(WorldPosition, InstanceIndex));
}

bool FRedAtlasSpatialGrid::CheckMinimumDistance(const FVector& TestPoint, UStaticMesh* Mesh, float MinDistance) const
{
	if (!Mesh || MinDistance <= 0.0f)
	{
		return true; // No constraint
	}

	// Convert test point to cell coordinates
	FIntPoint TestCell = WorldToCell(TestPoint);

	// Get all cells within search radius
	TArray<FIntPoint> NeighborCells = GetNeighborCells(TestCell, MinDistance);

	// Check instances in neighboring cells
	float MinDistanceSq = MinDistance * MinDistance;

	for (const FIntPoint& CellCoords : NeighborCells)
	{
		const FGridCell* Cell = Cells.Find(CellCoords);
		if (!Cell)
		{
			continue; // Empty cell
		}

		// Get instances of same mesh type
		const TArray<FInstanceRecord>* Instances = Cell->InstancesByMesh.Find(Mesh);
		if (!Instances)
		{
			continue; // No instances of this mesh in cell
		}

		// Check distance to each instance
		for (const FInstanceRecord& Instance : *Instances)
		{
			float DistanceSq = FVector::DistSquared(TestPoint, Instance.Position);
			if (DistanceSq < MinDistanceSq)
			{
				return false; // Too close to existing instance
			}
		}
	}

	return true; // No conflicts found
}

void FRedAtlasSpatialGrid::Clear()
{
	Cells.Empty();
}

int32 FRedAtlasSpatialGrid::GetTotalInstanceCount() const
{
	int32 TotalCount = 0;
	for (const auto& CellPair : Cells)
	{
		for (const auto& MeshPair : CellPair.Value.InstancesByMesh)
		{
			TotalCount += MeshPair.Value.Num();
		}
	}
	return TotalCount;
}

int32 FRedAtlasSpatialGrid::GetInstanceCount(UStaticMesh* Mesh) const
{
	if (!Mesh)
	{
		return 0;
	}

	int32 Count = 0;
	for (const auto& CellPair : Cells)
	{
		const TArray<FInstanceRecord>* Instances = CellPair.Value.InstancesByMesh.Find(Mesh);
		if (Instances)
		{
			Count += Instances->Num();
		}
	}
	return Count;
}

FIntPoint FRedAtlasSpatialGrid::WorldToCell(const FVector& WorldPos) const
{
	// Convert world XY to grid cell coordinates
	float RelativeX = WorldPos.X - WorldOrigin.X;
	float RelativeY = WorldPos.Y - WorldOrigin.Y;

	int32 CellX = FMath::FloorToInt(RelativeX / CellSize);
	int32 CellY = FMath::FloorToInt(RelativeY / CellSize);

	return FIntPoint(CellX, CellY);
}

TArray<FIntPoint> FRedAtlasSpatialGrid::GetNeighborCells(FIntPoint CenterCell, float SearchRadius) const
{
	TArray<FIntPoint> NeighborCells;

	// Calculate cell radius to check (how many cells away)
	int32 CellRadius = FMath::CeilToInt(SearchRadius / CellSize);

	// Iterate through cells in radius
	for (int32 DY = -CellRadius; DY <= CellRadius; ++DY)
	{
		for (int32 DX = -CellRadius; DX <= CellRadius; ++DX)
		{
			FIntPoint NeighborCell = CenterCell + FIntPoint(DX, DY);

			// Optional: Skip cells outside grid bounds (optimization)
			if (IsCellValid(NeighborCell))
			{
				NeighborCells.Add(NeighborCell);
			}
		}
	}

	return NeighborCells;
}

bool FRedAtlasSpatialGrid::IsCellValid(FIntPoint Cell) const
{
	// Calculate max cell coordinates based on world size
	int32 MaxCellX = FMath::CeilToInt(WorldSize.X / CellSize);
	int32 MaxCellY = FMath::CeilToInt(WorldSize.Y / CellSize);

	return Cell.X >= 0 && Cell.X < MaxCellX && Cell.Y >= 0 && Cell.Y < MaxCellY;
}
