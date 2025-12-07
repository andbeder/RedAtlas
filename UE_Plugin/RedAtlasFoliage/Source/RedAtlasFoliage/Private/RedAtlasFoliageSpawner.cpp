// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasFoliageSpawner.h"
#include "RedAtlasFoliageComponent.h"
#include "RedAtlasMaskLayer.h"
#include "RedAtlasMaskProcessor.h"
#include "RedAtlasFoliageType.h"
#include "RedAtlasSpatialGrid.h"
#include "RedAtlasSpeciesData.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Landscape.h"
#include "Engine/World.h"
#include "DrawDebugHelpers.h"

URedAtlasFoliageSpawner::URedAtlasFoliageSpawner()
{
}

void URedAtlasFoliageSpawner::GenerateFoliage(
	AActor* OwnerActor,
	URedAtlasFoliageComponent* Component,
	const TArray<URedAtlasMaskLayer*>& Layers,
	URedAtlasMaskProcessor* MaskProcessor,
	const FVector& WorldOrigin,
	const FVector& WorldSize,
	float GridCellSize,
	int32 Seed,
	int32 MaxInstancesPerFrame)
{
	if (!OwnerActor || !Component || !MaskProcessor)
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasFoliageSpawner: Invalid parameters"));
		return;
	}

	UWorld* World = OwnerActor->GetWorld();
	if (!World)
	{
		return;
	}

	// Calculate grid dimensions
	int32 CellsX = FMath::CeilToInt(WorldSize.X / GridCellSize);
	int32 CellsY = FMath::CeilToInt(WorldSize.Y / GridCellSize);

	UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageSpawner: Generating foliage for %dx%d grid (%d cells)"),
		CellsX, CellsY, CellsX * CellsY);
	UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageSpawner: WorldOrigin=%s, WorldSize=%s"),
		*WorldOrigin.ToString(), *WorldSize.ToString());

	int32 TotalInstancesSpawned = 0;
	int32 CellsProcessed = 0;

	// Process each grid cell
	for (int32 X = 0; X < CellsX; ++X)
	{
		for (int32 Y = 0; Y < CellsY; ++Y)
		{
			// Calculate cell center in world space
			FVector2D CellOrigin(
				WorldOrigin.X + (X * GridCellSize),
				WorldOrigin.Y + (Y * GridCellSize)
			);
			FVector2D CellCenter = CellOrigin + FVector2D(GridCellSize * 0.5f);

			// Generate cell-specific seed for deterministic generation
			int32 CellSeed = Seed + (X * CellsY + Y);

			// NEW APPROACH: Spawn foliage for ALL layers in this cell using weighted probability
			// Each instance will sample all layer masks and probabilistically choose which layer to spawn from
			SpawnFoliageForCellAllLayers(
				Component,
				Layers,
				MaskProcessor,
				CellCenter,
				GridCellSize,
				WorldOrigin,
				WorldSize,
				CellSeed,
				Component->TargetLandscape
			);

			CellsProcessed++;

			// TODO: Implement MaxInstancesPerFrame throttling for async generation
		}
	}

	// Build tree structures for all HISM components
	int32 FinalInstanceCount = Component->GetTotalInstanceCount();
	UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageSpawner: Generation complete. %d instances spawned across %d cells"),
		FinalInstanceCount, CellsProcessed);
}

int32 URedAtlasFoliageSpawner::GenerateFoliageForChunk(
	URedAtlasFoliageComponent* Component,
	const TArray<URedAtlasMaskLayer*>& Layers,
	URedAtlasMaskProcessor* MaskProcessor,
	const FIntPoint& ChunkIndex,
	float ChunkSize,
	float GridCellSize,
	const FVector& WorldOrigin,
	const FVector& WorldSize,
	int32 Seed,
	TMap<UStaticMesh*, TArray<int32>>& OutChunkInstanceData)
{
	if (!Component || !MaskProcessor)
	{
		return 0;
	}

	OutChunkInstanceData.Empty();
	int32 TotalInstancesSpawned = 0;

	// Calculate chunk bounds
	FVector2D ChunkOrigin(
		WorldOrigin.X + (ChunkIndex.X * ChunkSize),
		WorldOrigin.Y + (ChunkIndex.Y * ChunkSize)
	);

	// Calculate number of cells in this chunk
	int32 CellsX = FMath::CeilToInt(ChunkSize / GridCellSize);
	int32 CellsY = FMath::CeilToInt(ChunkSize / GridCellSize);

	// Process each cell in the chunk
	for (int32 LocalX = 0; LocalX < CellsX; ++LocalX)
	{
		for (int32 LocalY = 0; LocalY < CellsY; ++LocalY)
		{
			// Calculate cell center in world space
			FVector2D CellCenter(
				ChunkOrigin.X + (LocalX + 0.5f) * GridCellSize,
				ChunkOrigin.Y + (LocalY + 0.5f) * GridCellSize
			);

			// Skip if outside world bounds
			if (CellCenter.X < WorldOrigin.X || CellCenter.X > WorldOrigin.X + WorldSize.X ||
				CellCenter.Y < WorldOrigin.Y || CellCenter.Y > WorldOrigin.Y + WorldSize.Y)
			{
				continue;
			}

			// Generate cell-specific seed
			int32 GlobalCellX = FMath::FloorToInt((CellCenter.X - WorldOrigin.X) / GridCellSize);
			int32 GlobalCellY = FMath::FloorToInt((CellCenter.Y - WorldOrigin.Y) / GridCellSize);
			int32 TotalCellsY = FMath::CeilToInt(WorldSize.Y / GridCellSize);
			int32 CellSeed = Seed + (GlobalCellX * TotalCellsY + GlobalCellY);
			FRandomStream RandomStream = MakeRandomStream(CellSeed);

			// Add random jitter to cell center for mask sampling to break up grid patterns
			float JitterRange = GridCellSize * 0.25f;
			FVector2D MaskSamplePos = CellCenter + FVector2D(
				RandomStream.FRandRange(-JitterRange, JitterRange),
				RandomStream.FRandRange(-JitterRange, JitterRange)
			);

			// Determine winning layer at jittered position
			float MaskIntensity = 0.0f;
			URedAtlasMaskLayer* WinningLayer = MaskProcessor->GetWinningLayerWithIntensity(
				Layers,
				MaskSamplePos,
				WorldOrigin,
				WorldSize,
				MaskIntensity
			);

			if (!WinningLayer)
			{
				continue; // No active layer at this cell
			}

			// Spawn foliage for this cell and track instance indices (CellSeed already generated above)
			int32 InstancesSpawned = SpawnFoliageForCellWithTracking(
				Component,
				WinningLayer,
				CellCenter,
				GridCellSize,
				MaskIntensity,
				CellSeed,
				Component->TargetLandscape,
				OutChunkInstanceData
			);

			TotalInstancesSpawned += InstancesSpawned;
		}
	}

	return TotalInstancesSpawned;
}

void URedAtlasFoliageSpawner::SpawnFoliageForCellAllLayers(
	URedAtlasFoliageComponent* Component,
	const TArray<URedAtlasMaskLayer*>& Layers,
	URedAtlasMaskProcessor* MaskProcessor,
	const FVector2D& CellCenter,
	float CellSize,
	const FVector& WorldOrigin,
	const FVector& WorldSize,
	int32 Seed,
	ALandscape* Landscape)
{
	if (!Component || !MaskProcessor || Layers.Num() == 0)
	{
		return;
	}

	UWorld* World = Component->GetWorld();
	if (!World)
	{
		return;
	}

	// Calculate cell origin (bottom-left corner)
	FVector2D CellOrigin = CellCenter - FVector2D(CellSize * 0.5f);
	float CellArea = CellSize * CellSize;

	FRandomStream CellRandomStream = MakeRandomStream(Seed);

	// NEW APPROACH: Process each layer independently to respect individual MinimumDistance settings
	// This ensures each layer's spacing requirements are honored
	for (URedAtlasMaskLayer* Layer : Layers)
	{
		if (!Layer)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Foliage Spawner] Layer is NULL, skipping"));
			continue;
		}

		if (!Layer->bEnabled)
		{
			UE_LOG(LogTemp, Log, TEXT("[Foliage Spawner] Layer '%s' is disabled, skipping"), *Layer->LayerName);
			continue;
		}

		if (Layer->FoliageTypes.Num() == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Foliage Spawner] Layer '%s' has no FoliageTypes assigned, skipping"), *Layer->LayerName);
			continue;
		}

		if (!Layer->MaskTexture)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Foliage Spawner] Layer '%s' has NULL MaskTexture, skipping"), *Layer->LayerName);
			continue;
		}

		// Sample the layer's mask intensity at cell center
		float LayerIntensity = MaskProcessor->SampleMaskAtPosition(
			Layer,
			CellCenter,
			WorldOrigin,
			WorldSize
		);

		// Skip if layer is not active in this cell
		if (LayerIntensity <= 0.0f)
		{
			continue;
		}

		// Log first cell to verify layer is active
		static TSet<FString> LoggedLayers;
		if (!LoggedLayers.Contains(Layer->LayerName))
		{
			UE_LOG(LogTemp, Log, TEXT("[Foliage Spawner] Layer '%s' is ACTIVE - Intensity=%.3f, FoliageTypes=%d"),
				*Layer->LayerName, LayerIntensity, Layer->FoliageTypes.Num());
			LoggedLayers.Add(Layer->LayerName);
		}

		// Process each foliage type in this layer
		for (int32 FoliageTypeIdx = 0; FoliageTypeIdx < Layer->FoliageTypes.Num(); ++FoliageTypeIdx)
		{
			const FRedAtlasFoliageType& FoliageType = Layer->FoliageTypes[FoliageTypeIdx];

			if (!FoliageType.Mesh)
			{
				continue;
			}

			// Create unique seed for this layer + foliage type combination
			int32 FoliageTypeSeed = Seed + (Layer->GetUniqueID() * 10000) + (FoliageTypeIdx * 1000);
			FRandomStream TypeRandomStream = MakeRandomStream(FoliageTypeSeed);

			// Calculate instance count for this foliage type
			int32 InstanceCount = CalculateInstanceCount(FoliageType, LayerIntensity, CellArea, TypeRandomStream);

			if (InstanceCount <= 0)
			{
				continue;
			}

			// Generate spawn positions using THIS foliage type's MinimumDistance
			TArray<FVector2D> SpawnPositions;
			if (FoliageType.MinimumDistance > 0.0f)
			{
				// Poisson disk sampling with THIS type's minimum distance
				SpawnPositions = GeneratePoissonDiskSampling(
					CellOrigin,
					CellSize,
					FoliageType.MinimumDistance,
					FoliageTypeSeed,
					30 // Max attempts
				);
			}
			else
			{
				// Fallback to random placement
				SpawnPositions = GenerateJitteredGrid(
					CellOrigin,
					CellSize,
					InstanceCount,
					1.0f, // Full random
					FoliageTypeSeed
				);
			}

			// Get or create HISM component for this mesh
			UHierarchicalInstancedStaticMeshComponent* HISM = Component->GetOrCreateHISMComponent(FoliageType.Mesh, FoliageType);
			if (!HISM)
			{
				continue;
			}

			// Spawn instances at generated positions
			for (int32 i = 0; i < FMath::Min(InstanceCount, SpawnPositions.Num()); ++i)
			{
				FVector2D SpawnPos2D = SpawnPositions[i];

				// Create position-specific seed for transform randomization
				int32 PositionSeed = FoliageTypeSeed + (i * 100);
				FRandomStream PositionRandomStream = MakeRandomStream(PositionSeed);

				// Sample mask intensity at this specific position for probability culling
				float PositionIntensity = MaskProcessor->SampleMaskAtPosition(
					Layer,
					SpawnPos2D,
					WorldOrigin,
					WorldSize
				);

				// Probability culling based on mask intensity for smooth density transitions
				float SpawnProbability = PositionRandomStream.FRand();
				if (SpawnProbability > PositionIntensity)
				{
					continue; // Skip this instance based on local mask intensity
				}

				// Trace to landscape to get Z position and surface normal
				FVector SpawnPos(SpawnPos2D.X, SpawnPos2D.Y, 0.0f);
				FHitResult HitResult;
				if (TraceLandscape(World, SpawnPos, HitResult))
				{
					SpawnPos.Z = HitResult.Location.Z;
					FVector SurfaceNormal = HitResult.Normal;

					// Generate instance transform
					FTransform InstanceTransform = GenerateInstanceTransform(
						FoliageType,
						SpawnPos,
						SurfaceNormal,
						PositionRandomStream
					);

					// Add instance to HISM
					HISM->AddInstance(InstanceTransform);
				}
			}
		}
	}
}

void URedAtlasFoliageSpawner::SpawnFoliageForCell(
	URedAtlasFoliageComponent* Component,
	URedAtlasMaskLayer* WinningLayer,
	const FVector2D& CellCenter,
	float CellSize,
	float MaskIntensity,
	int32 Seed,
	ALandscape* Landscape)
{
	if (!Component || !WinningLayer)
	{
		return;
	}

	UWorld* World = Component->GetWorld();
	if (!World)
	{
		return;
	}

	// Calculate cell origin (bottom-left corner)
	FVector2D CellOrigin = CellCenter - FVector2D(CellSize * 0.5f);
	float CellArea = CellSize * CellSize;

	// Spawn foliage for each type in the winning layer
	for (int32 FoliageTypeIndex = 0; FoliageTypeIndex < WinningLayer->FoliageTypes.Num(); ++FoliageTypeIndex)
	{
		const FRedAtlasFoliageType& FoliageType = WinningLayer->FoliageTypes[FoliageTypeIndex];

		if (!FoliageType.Mesh)
		{
			continue;
		}

		// Create unique seed for this foliage type in this cell
		// This ensures deterministic behavior even if foliage types are added/removed
		int32 FoliageTypeSeed = Seed + (FoliageTypeIndex * 1000000);
		FRandomStream RandomStream = MakeRandomStream(FoliageTypeSeed);

		// Calculate instance count based on density and mask intensity
		int32 InstanceCount = CalculateInstanceCount(FoliageType, MaskIntensity, CellArea, RandomStream);

		if (InstanceCount <= 0)
		{
			continue;
		}

		// Use Poisson disk sampling if MinimumDistance is set, otherwise use random
		TArray<FVector2D> SpawnPositions;
		if (FoliageType.MinimumDistance > 0.0f)
		{
			// Poisson disk sampling ensures minimum distance between instances
			SpawnPositions = GeneratePoissonDiskSampling(
				CellOrigin,
				CellSize,
				FoliageType.MinimumDistance,
				RandomStream.GetCurrentSeed(),
				30 // Max attempts per point
			);
		}
		else
		{
			// Fallback to random placement (faster but can overlap)
			SpawnPositions = GenerateJitteredGrid(
				CellOrigin,
				CellSize,
				InstanceCount,
				1.0f, // Full random
				RandomStream.GetCurrentSeed()
			);
		}

		// Get or create HISM component for this mesh
		UHierarchicalInstancedStaticMeshComponent* HISM = Component->GetOrCreateHISMComponent(FoliageType.Mesh, FoliageType);
		if (!HISM)
		{
			continue;
		}

		// Spawn instances at each position with probability-based culling for smooth transitions
		for (int32 i = 0; i < FMath::Min(InstanceCount, SpawnPositions.Num()); ++i)
		{
			// Use probability culling based on cell mask intensity for smooth density transitions
			// If mask is 0.5, there's 50% chance to spawn = smooth gradient at mask edges
			float SpawnProbability = RandomStream.FRand();
			if (SpawnProbability > MaskIntensity)
			{
				continue; // Skip this instance based on mask intensity
			}

			FVector2D SpawnPos2D = SpawnPositions[i];
			FVector SpawnPos(SpawnPos2D.X, SpawnPos2D.Y, 0.0f);

			// Trace to landscape to get Z position and surface normal
			FHitResult HitResult;
			if (TraceLandscape(World, SpawnPos, HitResult))
			{
				SpawnPos.Z = HitResult.Location.Z;
				FVector SurfaceNormal = HitResult.Normal;

				// Generate instance transform
				FTransform InstanceTransform = GenerateInstanceTransform(
					FoliageType,
					SpawnPos,
					SurfaceNormal,
					RandomStream
				);

				// Add instance to HISM
				HISM->AddInstance(InstanceTransform);
			}
		}
	}
}

int32 URedAtlasFoliageSpawner::SpawnFoliageForCellWithTracking(
	URedAtlasFoliageComponent* Component,
	URedAtlasMaskLayer* WinningLayer,
	const FVector2D& CellCenter,
	float CellSize,
	float MaskIntensity,
	int32 Seed,
	ALandscape* Landscape,
	TMap<UStaticMesh*, TArray<int32>>& OutInstanceData)
{
	if (!Component || !WinningLayer)
	{
		return 0;
	}

	UWorld* World = Component->GetWorld();
	if (!World)
	{
		return 0;
	}

	// Calculate cell origin (bottom-left corner)
	FVector2D CellOrigin = CellCenter - FVector2D(CellSize * 0.5f);
	float CellArea = CellSize * CellSize;

	FRandomStream RandomStream = MakeRandomStream(Seed);

	int32 TotalInstancesSpawned = 0;

	// Spawn foliage for each type in the winning layer
	for (const FRedAtlasFoliageType& FoliageType : WinningLayer->FoliageTypes)
	{
		if (!FoliageType.Mesh)
		{
			continue;
		}

		// Calculate instance count based on density and mask intensity
		int32 InstanceCount = CalculateInstanceCount(FoliageType, MaskIntensity, CellArea, RandomStream);

		if (InstanceCount <= 0)
		{
			continue;
		}

		// Use Poisson disk sampling if MinimumDistance is set, otherwise use random
		TArray<FVector2D> SpawnPositions;
		if (FoliageType.MinimumDistance > 0.0f)
		{
			// Poisson disk sampling ensures minimum distance between instances
			SpawnPositions = GeneratePoissonDiskSampling(
				CellOrigin,
				CellSize,
				FoliageType.MinimumDistance,
				RandomStream.GetCurrentSeed(),
				30 // Max attempts per point
			);
		}
		else
		{
			// Fallback to random placement (faster but can overlap)
			SpawnPositions = GenerateJitteredGrid(
				CellOrigin,
				CellSize,
				InstanceCount,
				1.0f, // Full random
				RandomStream.GetCurrentSeed()
			);
		}

		// Get or create HISM component for this mesh
		UHierarchicalInstancedStaticMeshComponent* HISM = Component->GetOrCreateHISMComponent(FoliageType.Mesh, FoliageType);
		if (!HISM)
		{
			continue;
		}

		// Spawn instances at each position and track indices with probability-based culling
		for (int32 i = 0; i < FMath::Min(InstanceCount, SpawnPositions.Num()); ++i)
		{
			// Use probability culling based on cell mask intensity for smooth density transitions
			float SpawnProbability = RandomStream.FRand();
			if (SpawnProbability > MaskIntensity)
			{
				continue; // Skip this instance based on mask intensity
			}

			FVector SpawnPos(SpawnPositions[i].X, SpawnPositions[i].Y, 0.0f);

			// Trace to landscape to get Z position and surface normal
			FHitResult HitResult;
			if (TraceLandscape(World, SpawnPos, HitResult))
			{
				SpawnPos.Z = HitResult.Location.Z;
				FVector SurfaceNormal = HitResult.Normal;

				// Generate instance transform
				FTransform InstanceTransform = GenerateInstanceTransform(
					FoliageType,
					SpawnPos,
					SurfaceNormal,
					RandomStream
				);

				// Add instance to HISM and track the index
				int32 InstanceIndex = HISM->AddInstance(InstanceTransform);

				// Track this instance index for this mesh
				if (!OutInstanceData.Contains(FoliageType.Mesh))
				{
					OutInstanceData.Add(FoliageType.Mesh, TArray<int32>());
				}
				OutInstanceData[FoliageType.Mesh].Add(InstanceIndex);

				TotalInstancesSpawned++;
			}
		}
	}

	return TotalInstancesSpawned;
}

int32 URedAtlasFoliageSpawner::CalculateInstanceCount(
	const FRedAtlasFoliageType& FoliageType,
	float MaskIntensity,
	float CellArea,
	FRandomStream& RandomStream)
{
	// Mask acts as probability gate - we generate max instances, then cull based on intensity
	// This creates smooth density transitions at mask edges
	if (MaskIntensity <= 0.0f)
	{
		return 0; // No foliage where mask is completely empty
	}

	// NEW DENSITY SYSTEM: MinimumDistance controls density (closer spacing = higher density)
	// Calculate maximum instances that can fit in cell area based on MinimumDistance

	if (FoliageType.MinimumDistance > 0.0f)
	{
		// Poisson disk sampling: Each instance needs ~(MinDist²) area
		// Theoretical max = CellArea / (MinDist²), but Poisson achieves ~0.65 of theoretical max
		float MinDistSquared = FoliageType.MinimumDistance * FoliageType.MinimumDistance;
		float TheoreticalMax = CellArea / MinDistSquared;
		float PoissonEfficiency = 0.65f; // Poisson disk sampling efficiency factor

		float ExactInstanceCount = TheoreticalMax * PoissonEfficiency;

		// Use probabilistic rounding for fractional instances
		int32 BaseCount = FMath::FloorToInt(ExactInstanceCount);
		float Fractional = ExactInstanceCount - BaseCount;

		int32 InstanceCount = BaseCount;
		if (Fractional > 0.0f && RandomStream.FRand() < Fractional)
		{
			InstanceCount++;
		}

		return FMath::Max(0, InstanceCount);
	}
	else
	{
		// Fallback: No minimum distance constraint, use default density
		// Default to ~1 instance per 10,000 cm² (1 m²) for reasonable coverage
		float DefaultDensity = 0.1f; // instances per m²
		float ExactInstanceCount = (DefaultDensity * CellArea) / 10000.0f;

		int32 BaseCount = FMath::FloorToInt(ExactInstanceCount);
		float Fractional = ExactInstanceCount - BaseCount;

		int32 InstanceCount = BaseCount;
		if (Fractional > 0.0f && RandomStream.FRand() < Fractional)
		{
			InstanceCount++;
		}

		return FMath::Max(0, InstanceCount);
	}
}

TArray<FVector2D> URedAtlasFoliageSpawner::GeneratePoissonDiskSampling(
	const FVector2D& CellOrigin,
	float CellSize,
	float MinDistance,
	int32 Seed,
	int32 MaxAttempts)
{
	TArray<FVector2D> Points;

	if (MinDistance <= 0.0f || CellSize <= 0.0f)
	{
		return Points;
	}

	FRandomStream RandomStream = MakeRandomStream(Seed);

	// Grid for spatial lookup
	float CellSizeGrid = MinDistance / FMath::Sqrt(2.0f);
	int32 GridSize = FMath::CeilToInt(CellSize / CellSizeGrid);
	TArray<int32> Grid;
	Grid.SetNumZeroed(GridSize * GridSize);

	TArray<FVector2D> ActiveList;

	// Add first point
	FVector2D FirstPoint = CellOrigin + FVector2D(
		RandomStream.FRandRange(0.0f, CellSize),
		RandomStream.FRandRange(0.0f, CellSize)
	);
	Points.Add(FirstPoint);
	ActiveList.Add(FirstPoint);

	// Add to grid
	int32 GridX = FMath::FloorToInt((FirstPoint.X - CellOrigin.X) / CellSizeGrid);
	int32 GridY = FMath::FloorToInt((FirstPoint.Y - CellOrigin.Y) / CellSizeGrid);
	if (GridX >= 0 && GridX < GridSize && GridY >= 0 && GridY < GridSize)
	{
		Grid[GridY * GridSize + GridX] = Points.Num(); // Store 1-based index
	}

	// Process active list
	while (ActiveList.Num() > 0)
	{
		int32 Index = RandomStream.RandRange(0, ActiveList.Num() - 1);
		FVector2D Point = ActiveList[Index];
		bool FoundCandidate = false;

		for (int32 Attempt = 0; Attempt < MaxAttempts; ++Attempt)
		{
			// Generate random point around current point
			float Angle = RandomStream.FRandRange(0.0f, 2.0f * PI);
			float Radius = RandomStream.FRandRange(MinDistance, 2.0f * MinDistance);

			FVector2D Candidate = Point + FVector2D(
				FMath::Cos(Angle) * Radius,
				FMath::Sin(Angle) * Radius
			);

			// Check if candidate is in bounds
			if (Candidate.X < CellOrigin.X || Candidate.X >= CellOrigin.X + CellSize ||
				Candidate.Y < CellOrigin.Y || Candidate.Y >= CellOrigin.Y + CellSize)
			{
				continue;
			}

			// Check if candidate is far enough from existing points (using grid)
			int32 CandidateGridX = FMath::FloorToInt((Candidate.X - CellOrigin.X) / CellSizeGrid);
			int32 CandidateGridY = FMath::FloorToInt((Candidate.Y - CellOrigin.Y) / CellSizeGrid);

			bool TooClose = false;
			for (int32 DY = -2; DY <= 2; ++DY)
			{
				for (int32 DX = -2; DX <= 2; ++DX)
				{
					int32 CheckX = CandidateGridX + DX;
					int32 CheckY = CandidateGridY + DY;

					if (CheckX < 0 || CheckX >= GridSize || CheckY < 0 || CheckY >= GridSize)
					{
						continue;
					}

					int32 PointIndex = Grid[CheckY * GridSize + CheckX];
					if (PointIndex > 0) // Grid stores 1-based index
					{
						float Dist = FVector2D::Distance(Candidate, Points[PointIndex - 1]);
						if (Dist < MinDistance)
						{
							TooClose = true;
							break;
						}
					}
				}
				if (TooClose) break;
			}

			if (!TooClose)
			{
				// Valid candidate
				Points.Add(Candidate);
				ActiveList.Add(Candidate);
				Grid[CandidateGridY * GridSize + CandidateGridX] = Points.Num();
				FoundCandidate = true;
				break;
			}
		}

		if (!FoundCandidate)
		{
			// Remove from active list
			ActiveList.RemoveAtSwap(Index);
		}
	}

	return Points;
}

TArray<FVector2D> URedAtlasFoliageSpawner::GenerateJitteredGrid(
	const FVector2D& CellOrigin,
	float CellSize,
	int32 InstanceCount,
	float JitterAmount,
	int32 Seed)
{
	TArray<FVector2D> Points;

	if (InstanceCount <= 0 || CellSize <= 0.0f)
	{
		return Points;
	}

	FRandomStream RandomStream = MakeRandomStream(Seed);
	Points.Reserve(InstanceCount);

	// Use fully random placement instead of jittered grid for more natural distribution
	// This eliminates visible grid patterns at low densities
	for (int32 i = 0; i < InstanceCount; ++i)
	{
		FVector2D RandomPos = CellOrigin + FVector2D(
			RandomStream.FRandRange(0.0f, CellSize),
			RandomStream.FRandRange(0.0f, CellSize)
		);

		Points.Add(RandomPos);
	}

	return Points;
}

bool URedAtlasFoliageSpawner::TraceLandscape(
	UWorld* World,
	const FVector& Position,
	FHitResult& OutHitResult)
{
	if (!World)
	{
		return false;
	}

	// Trace from high above to far below
	FVector Start = FVector(Position.X, Position.Y, 10000.0f);
	FVector End = FVector(Position.X, Position.Y, -10000.0f);

	FCollisionQueryParams Params;
	Params.bTraceComplex = false;
	Params.bReturnPhysicalMaterial = false;

	// Use multi-line trace to find the landscape (will pass through other actors)
	TArray<FHitResult> HitResults;
	bool bHit = World->LineTraceMultiByChannel(
		HitResults,
		Start,
		End,
		ECC_WorldStatic, // Use WorldStatic channel which landscapes typically use
		Params
	);

	if (bHit)
	{
		// Find the first landscape hit (ignore Player Start, props, etc.)
		for (const FHitResult& Hit : HitResults)
		{
			if (Hit.GetActor() && Hit.GetActor()->IsA(ALandscape::StaticClass()))
			{
				OutHitResult = Hit;
				return true;
			}
		}
	}

	return false;
}

FTransform URedAtlasFoliageSpawner::GenerateInstanceTransform(
	const FRedAtlasFoliageType& FoliageType,
	const FVector& SpawnPosition,
	const FVector& SurfaceNormal,
	FRandomStream& RandomStream)
{
	FTransform Transform;

	// Position (with offset)
	Transform.SetLocation(SpawnPosition + FoliageType.PositionOffset);

	// Random scale (uniform)
	float RandomScale = RandomStream.FRandRange(
		FoliageType.ScaleRange.Min,
		FoliageType.ScaleRange.Max
	);
	Transform.SetScale3D(FVector(RandomScale));

	// Rotation
	FQuat FinalRotation;

	// Random yaw rotation
	float RandomYaw = RandomStream.FRandRange(
		FoliageType.RotationRange.Min,
		FoliageType.RotationRange.Max
	);

	// Align to surface if enabled
	if (FoliageType.bAlignToSurface && FoliageType.SurfaceAlignmentStrength > 0.0f)
	{
		// Create rotation that aligns mesh up vector (Z) with surface normal
		FVector UpVector = FMath::Lerp(FVector::UpVector, SurfaceNormal, FoliageType.SurfaceAlignmentStrength).GetSafeNormal();

		// Build rotation from up vector
		FVector ForwardVector = FVector::ForwardVector;
		// Make sure forward is perpendicular to up
		ForwardVector = (ForwardVector - (ForwardVector | UpVector) * UpVector).GetSafeNormal();
		FVector RightVector = FVector::CrossProduct(UpVector, ForwardVector);

		FMatrix RotationMatrix(ForwardVector, RightVector, UpVector, FVector::ZeroVector);
		FinalRotation = RotationMatrix.ToQuat();

		// Apply random yaw around the up vector
		FQuat YawRotation = FQuat(UpVector, FMath::DegreesToRadians(RandomYaw));
		FinalRotation = YawRotation * FinalRotation;
	}
	else
	{
		// No surface alignment - just random yaw
		FinalRotation = FQuat(FVector::UpVector, FMath::DegreesToRadians(RandomYaw));
	}

	Transform.SetRotation(FinalRotation);

	return Transform;
}

FRandomStream URedAtlasFoliageSpawner::MakeRandomStream(int32 Seed)
{
	FRandomStream Stream;
	Stream.Initialize(Seed);
	return Stream;
}
