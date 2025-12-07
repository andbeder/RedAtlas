// Copyright Red Atlas. All Rights Reserved.
// NEW IMPLEMENTATION: Random Scatter Spawning Algorithm
// Replace the existing GenerateFoliage method in RedAtlasFoliageSpawner.cpp with this code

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

	// PHASE 4: Random Scatter Spawning System
	// Uses probabilistic mask sampling + minimum distance constraints instead of density parameters

	// Initialize spatial grid for fast O(1) min-distance checks
	FRedAtlasSpatialGrid SpatialGrid(
		FVector2D(WorldOrigin.X, WorldOrigin.Y),
		FVector2D(WorldSize.X, WorldSize.Y),
		GridCellSize
	);

	// Calculate grid dimensions
	int32 CellsX = FMath::CeilToInt(WorldSize.X / GridCellSize);
	int32 CellsY = FMath::CeilToInt(WorldSize.Y / GridCellSize);
	int32 TotalCells = CellsX * CellsY;

	// Get TestsPerCell from component (default 1000)
	int32 TestsPerCell = Component->TestsPerCell;

	UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Random Scatter Generation Started"));
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Grid: %dx%d cells (%d total)"), CellsX, CellsY, TotalCells);
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Tests per cell: %d"), TestsPerCell);
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Total tests: %d"), TotalCells * TestsPerCell);
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   WorldOrigin: %s, WorldSize: %s"),
		*WorldOrigin.ToString(), *WorldSize.ToString());

	int32 TotalInstancesSpawned = 0;
	int32 TotalTestsRun = 0;
	int32 CellsProcessed = 0;

	// Random stream for entire generation
	FRandomStream GlobalRandom = MakeRandomStream(Seed);

	// Iterate through grid cells (for spatial organization only)
	for (int32 Y = 0; Y < CellsY; ++Y)
	{
		for (int32 X = 0; X < CellsX; ++X)
		{
			// Calculate cell bounds in world space
			FVector2D CellMin(
				WorldOrigin.X + (X * GridCellSize),
				WorldOrigin.Y + (Y * GridCellSize)
			);
			FVector2D CellMax = CellMin + FVector2D(GridCellSize, GridCellSize);

			// Generate cell-specific random stream for deterministic results
			int32 CellSeed = Seed + (X * CellsY + Y);
			FRandomStream CellRandom = MakeRandomStream(CellSeed);

			// Random scatter: TestsPerCell random points within this cell
			for (int32 TestIdx = 0; TestIdx < TestsPerCell; ++TestIdx)
			{
				TotalTestsRun++;

				// 1. Generate random point within cell
				FVector2D RandomXY(
					CellRandom.FRandRange(CellMin.X, CellMax.X),
					CellRandom.FRandRange(CellMin.Y, CellMax.Y)
				);

				// 2. Trace to landscape to get spawn position
				FVector SpawnLocation;
				FHitResult HitResult;
				FVector TraceStart(RandomXY.X, RandomXY.Y, 10000.0f);
				bool bHitLandscape = TraceLandscape(World, TraceStart, HitResult);

				if (!bHitLandscape)
				{
					continue; // No landscape at this position
				}

				SpawnLocation = HitResult.Location;

				// 3. Sample all layer masks at this position
				TArray<URedAtlasMaskLayer*> ActiveLayers;
				TArray<float> LayerIntensities;
				float TotalLayerIntensity = 0.0f;

				for (URedAtlasMaskLayer* Layer : Layers)
				{
					if (!Layer || !Layer->bEnabled || !Layer->IsMaskTextureValid())
					{
						continue;
					}

					float Intensity = MaskProcessor->SampleMaskIntensity(
						Layer->MaskTexture,
						RandomXY,
						WorldOrigin,
						WorldSize,
						Layer->ChannelIndex
					);

					if (Intensity > Layer->IntensityThreshold)
					{
						ActiveLayers.Add(Layer);
						LayerIntensities.Add(Intensity);
						TotalLayerIntensity += Intensity;
					}
				}

				if (TotalLayerIntensity <= 0.0f)
				{
					continue; // No active layers at this position
				}

				// 4. Probabilistic layer selection (weighted random based on intensities)
				URedAtlasMaskLayer* WinningLayer = nullptr;
				float RandomLayerValue = CellRandom.FRand() * TotalLayerIntensity;
				float AccumulatedLayerIntensity = 0.0f;

				for (int32 i = 0; i < ActiveLayers.Num(); ++i)
				{
					AccumulatedLayerIntensity += LayerIntensities[i];
					if (RandomLayerValue <= AccumulatedLayerIntensity)
					{
						WinningLayer = ActiveLayers[i];
						break;
					}
				}

				if (!WinningLayer || WinningLayer->SpeciesAssignments.Num() == 0)
				{
					continue; // No species to spawn
				}

				// 5. Sample RGB subchannels for probabilistic species selection
				FLinearColor ChannelIntensities = MaskProcessor->SampleMaskRGBA(
					WinningLayer->MaskTexture,
					RandomXY,
					WorldOrigin,
					WorldSize
				);

				// 6. Probabilistic species selection from subchannels
				TArray<FRedAtlasSpeciesAssignment*> ActiveSpecies;
				TArray<float> SpeciesIntensities;
				float TotalSpeciesIntensity = 0.0f;

				for (FRedAtlasSpeciesAssignment& Assignment : WinningLayer->SpeciesAssignments)
				{
					// Get channel intensity for this species
					float ChannelValue = URedAtlasMaskProcessor::GetChannelValue(
						ChannelIntensities,
						Assignment.ChannelIndex
					);

					if (ChannelValue > 0.0f)
					{
						ActiveSpecies.Add(&Assignment);
						SpeciesIntensities.Add(ChannelValue);
						TotalSpeciesIntensity += ChannelValue;
					}
				}

				if (TotalSpeciesIntensity <= 0.0f)
				{
					continue; // No active species in subchannels
				}

				// Weighted random selection among species
				FRedAtlasSpeciesAssignment* WinningSpecies = nullptr;
				float RandomSpeciesValue = CellRandom.FRand() * TotalSpeciesIntensity;
				float AccumulatedSpeciesIntensity = 0.0f;

				for (int32 i = 0; i < ActiveSpecies.Num(); ++i)
				{
					AccumulatedSpeciesIntensity += SpeciesIntensities[i];
					if (RandomSpeciesValue <= AccumulatedSpeciesIntensity)
					{
						WinningSpecies = ActiveSpecies[i];
						break;
					}
				}

				if (!WinningSpecies || !WinningSpecies->SpeciesData)
				{
					continue; // Invalid species assignment
				}

				// 7. Min-distance check (only against same species)
				UStaticMesh* Mesh = WinningSpecies->SpeciesData->Mesh;
				if (!Mesh)
				{
					continue; // No mesh assigned
				}

				float MinDistance = WinningSpecies->SpeciesData->MinimumDistance;

				// Check if this position violates minimum distance to existing instances
				if (!SpatialGrid.CheckMinimumDistance(SpawnLocation, Mesh, MinDistance))
				{
					continue; // Too close to existing instance of same species
				}

				// 8. Spawn instance - Generate transform
				FTransform InstanceTransform = GenerateInstanceTransform(
					WinningSpecies->SpeciesData->ToFoliageType(),
					SpawnLocation,
					HitResult.Normal,
					CellRandom
				);

				// Get or create HISM component for this mesh
				UHierarchicalInstancedStaticMeshComponent* HISM = Component->GetOrCreateHISMComponent(
					Mesh,
					WinningSpecies->SpeciesData->ToFoliageType()
				);

				if (!HISM)
				{
					UE_LOG(LogTemp, Warning, TEXT("[Red Atlas] Failed to create HISM for mesh: %s"),
						*Mesh->GetName());
					continue;
				}

				// Add instance to HISM
				int32 InstanceIndex = HISM->AddInstance(InstanceTransform);

				// 9. Add to spatial grid for future min-distance checks
				SpatialGrid.AddInstance(SpawnLocation, Mesh, InstanceIndex);

				TotalInstancesSpawned++;
			}

			CellsProcessed++;

			// Progress logging every 10%
			if (CellsProcessed % FMath::Max(1, TotalCells / 10) == 0)
			{
				float Progress = (float)CellsProcessed / (float)TotalCells * 100.0f;
				UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Progress: %.1f%% (%d/%d cells, %d instances)"),
					Progress, CellsProcessed, TotalCells, TotalInstancesSpawned);
			}
		}
	}

	// Build tree structures for all HISM components (improves rendering performance)
	TArray<UActorComponent*> Components = OwnerActor->GetComponentsByClass(UHierarchicalInstancedStaticMeshComponent::StaticClass());
	for (UActorComponent* Comp : Components)
	{
		UHierarchicalInstancedStaticMeshComponent* HISM = Cast<UHierarchicalInstancedStaticMeshComponent>(Comp);
		if (HISM && HISM->GetInstanceCount() > 0)
		{
			HISM->BuildTreeIfOutdated(true, true);
		}
	}

	// Final statistics
	float TestSuccessRate = TotalTestsRun > 0 ? ((float)TotalInstancesSpawned / (float)TotalTestsRun * 100.0f) : 0.0f;
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Generation Complete"));
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Total instances: %d"), TotalInstancesSpawned);
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Total tests: %d"), TotalTestsRun);
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Success rate: %.2f%%"), TestSuccessRate);
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   Cells processed: %d"), CellsProcessed);
}
