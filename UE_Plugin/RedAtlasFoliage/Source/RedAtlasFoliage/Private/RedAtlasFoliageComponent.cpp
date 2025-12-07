// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasFoliageComponent.h"
#include "RedAtlasMaskProcessor.h"
#include "RedAtlasFoliageSpawner.h"
#include "RedAtlasJSONLoader.h"
#include "RedAtlasSpeciesMeshMap.h"
#include "RedAtlasManifestLoader.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Landscape.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"

URedAtlasFoliageComponent::URedAtlasFoliageComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	bAutoActivate = true;

	// Default values
	WorldOrigin = FVector::ZeroVector;
	WorldSize = FVector(10000.0f, 10000.0f, 0.0f);
	RandomSeed = 12345;
	GridCellSize = 100.0f;
	bAutoRegenerate = false;
	bPaintLandscapeOnRegenerate = true;
	MaxInstancesPerFrame = 0;
	bShowDebugVisualization = false;
	bShowDebugGrid = false;
	DebugVisualizationOpacity = 0.5f;
	bAutoDetectLandscapeBounds = true;
	bSubsystemsInitialized = false;
	LastRandomSeed = -1;

	// Streaming defaults
	bEnableStreaming = false;
	StreamingDistance = 5000.0f;
	UnloadDistance = 10000.0f;
	StreamingUpdateInterval = 0.5f;
	TimeSinceLastStreamingUpdate = 0.0f;
}

void URedAtlasFoliageComponent::OnComponentCreated()
{
	Super::OnComponentCreated();
	InitializeSubsystems();
}

void URedAtlasFoliageComponent::BeginPlay()
{
	Super::BeginPlay();
	InitializeSubsystems();

	// Auto-detect landscape bounds if enabled
	if (bAutoDetectLandscapeBounds && !TargetLandscape)
	{
		DetectLandscapeBounds();
	}

	// Generate foliage at runtime if not using streaming
	// Streaming mode will generate chunks on-demand via tick
	if (!bEnableStreaming)
	{
		RegenerateFoliage();
	}
}

void URedAtlasFoliageComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Super::EndPlay(EndPlayReason);

	// Only clear foliage when actually ending play, not when stopping PIE
	// EndPlayInEditor happens when stopping PIE - we want to keep foliage for editor workflow
	if (EndPlayReason != EEndPlayReason::EndPlayInEditor)
	{
		ClearFoliage();
	}
}

#if WITH_EDITOR
void URedAtlasFoliageComponent::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);

	if (!PropertyChangedEvent.Property)
	{
		return;
	}

	FName PropertyName = PropertyChangedEvent.Property->GetFName();

	// Auto-detect landscape bounds if target landscape changed
	if (PropertyName == GET_MEMBER_NAME_CHECKED(URedAtlasFoliageComponent, TargetLandscape))
	{
		if (bAutoDetectLandscapeBounds && TargetLandscape)
		{
			DetectLandscapeBounds();
		}
	}

	// Note: Auto-regenerate feature removed - use "Regenerate Foliage" button for full control
}
#endif

void URedAtlasFoliageComponent::InitializeSubsystems()
{
	if (bSubsystemsInitialized)
	{
		return;
	}

	// Create helper subsystems
	MaskProcessor = NewObject<URedAtlasMaskProcessor>(this, TEXT("MaskProcessor"));
	FoliageSpawner = NewObject<URedAtlasFoliageSpawner>(this, TEXT("FoliageSpawner"));

	bSubsystemsInitialized = true;
}

void URedAtlasFoliageComponent::RegenerateFoliage()
{
	InitializeSubsystems();

	// Step 1: Clear existing foliage
	ClearFoliage();

	// Step 2: Load species library JSON (if using JSON workflow)
	TArray<FRedAtlasJSONSpecies> JSONSpecies;
	if (bAutoReloadJSONOnRegenerate && !SpeciesLibraryJSONPath.FilePath.IsEmpty())
	{
		if (URedAtlasJSONLoader::LoadSpeciesLibrary(SpeciesLibraryJSONPath.FilePath, JSONSpecies))
		{
			UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Loaded %d species from JSON: %s"),
				JSONSpecies.Num(), *SpeciesLibraryJSONPath.FilePath);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas] Failed to load species library JSON: %s"),
				*SpeciesLibraryJSONPath.FilePath);
		}
	}

	// Step 3: Resolve species assignments for each mask layer
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas] === Beginning Species Assignment Resolution ==="));
	UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Total MaskLayers: %d"), MaskLayers.Num());

	for (int32 LayerIdx = 0; LayerIdx < MaskLayers.Num(); ++LayerIdx)
	{
		URedAtlasMaskLayer* Layer = MaskLayers[LayerIdx];

		if (!Layer)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas] Layer %d is NULL, skipping"), LayerIdx);
			continue;
		}

		UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Processing Layer %d: '%s'"), LayerIdx, *Layer->LayerName);
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   - bEnabled: %s"), Layer->bEnabled ? TEXT("TRUE") : TEXT("FALSE"));
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   - MaskTexture: %s"), Layer->MaskTexture ? *Layer->MaskTexture->GetName() : TEXT("NULL"));
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   - SpeciesAssignments: %d"), Layer->SpeciesAssignments.Num());
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   - Existing FoliageTypes: %d"), Layer->FoliageTypes.Num());

		// If layer has species assignments (JSON workflow), resolve them to FoliageTypes
		if (Layer->SpeciesAssignments.Num() > 0 && JSONSpecies.Num() > 0 && SpeciesMeshMap)
		{
			UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   - Attempting to resolve species from JSON (JSONSpecies=%d, SpeciesMeshMap=%s)"),
				JSONSpecies.Num(), SpeciesMeshMap ? TEXT("Valid") : TEXT("NULL"));
			// Extract species names and density multipliers
			TArray<FString> SpeciesNames;
			TArray<float> DensityMultipliers;
			for (const FRedAtlasSpeciesAssignment& Assignment : Layer->SpeciesAssignments)
			{
				SpeciesNames.Add(Assignment.SpeciesName);
				DensityMultipliers.Add(1.0f); // DEPRECATED: DensityMultiplier removed, MinimumDistance now controls density
			}

			// Create foliage types from JSON + mesh map
			TArray<FRedAtlasFoliageType> ResolvedFoliageTypes;
			int32 ResolvedCount = URedAtlasJSONLoader::CreateFoliageTypesFromJSON(
				JSONSpecies,
				SpeciesMeshMap,
				SpeciesNames,
				DensityMultipliers,
				ResolvedFoliageTypes
			);

			if (ResolvedCount > 0)
			{
				// Replace layer's FoliageTypes with JSON-resolved types
				Layer->FoliageTypes = ResolvedFoliageTypes;
				UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Layer '%s': Resolved %d species from JSON"),
					*Layer->LayerName, ResolvedCount);

				// Log detailed parameters for each resolved species
				for (const FRedAtlasFoliageType& FoliageType : ResolvedFoliageTypes)
				{
					UE_LOG(LogTemp, Log, TEXT("  - Species: %s, MinDist=%.0fcm, Scale=[%.2f-%.2f], Rotation=[%.0f-%.0f]"),
						FoliageType.Mesh ? *FoliageType.Mesh->GetName() : TEXT("NULL"),
						FoliageType.MinimumDistance,
						FoliageType.ScaleRange.Min,
						FoliageType.ScaleRange.Max,
						FoliageType.RotationRange.Min,
						FoliageType.RotationRange.Max);
				}

				// Warn if some species failed to resolve
				if (ResolvedCount < SpeciesNames.Num())
				{
					UE_LOG(LogTemp, Warning, TEXT("[Red Atlas] Layer '%s': %d of %d species failed to resolve (missing mesh assignments?)"),
						*Layer->LayerName, SpeciesNames.Num() - ResolvedCount, SpeciesNames.Num());
				}
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[Red Atlas] Layer '%s': Failed to resolve ANY species (%d assignments) - check mesh map data asset!"),
					*Layer->LayerName, SpeciesNames.Num());
			}
		}
		// Otherwise, use existing FoliageTypes (legacy workflow or manual override)
	}

	// Step 4: Generate foliage
	GenerateFoliageInternal();

	// Update last seed
	LastRandomSeed = RandomSeed;
}

void URedAtlasFoliageComponent::GenerateFoliageInternal()
{
	if (!FoliageSpawner || !MaskProcessor)
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasFoliageComponent: Subsystems not initialized"));
		return;
	}

	AActor* Owner = GetOwner();
	if (!Owner)
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasFoliageComponent: No owner actor"));
		return;
	}

	// Delegate to foliage spawner
	FoliageSpawner->GenerateFoliage(
		Owner,
		this,
		MaskLayers,
		MaskProcessor,
		WorldOrigin,
		WorldSize,
		GridCellSize,
		RandomSeed,
		MaxInstancesPerFrame
	);
}

void URedAtlasFoliageComponent::ClearFoliage()
{
	ClearAllHISMComponents();
	HISMComponentCache.Empty();
	ChunkInstanceData.Empty();
	LoadedChunks.Empty();
}

void URedAtlasFoliageComponent::RepaintLandscape()
{
	// Landscape painting not implemented - use mask textures in landscape material instead
	UE_LOG(LogTemp, Warning, TEXT("RedAtlasFoliageComponent::RepaintLandscape() - Landscape painting not implemented"));
}

void URedAtlasFoliageComponent::ClearLandscapePaint()
{
	// Landscape painting not implemented - use mask textures in landscape material instead
	UE_LOG(LogTemp, Warning, TEXT("RedAtlasFoliageComponent::ClearLandscapePaint() - Landscape painting not implemented"));
}

URedAtlasMaskLayer* URedAtlasFoliageComponent::AddMaskLayer(const FString& Name, UTexture2D* Mask, int32 Priority)
{
	URedAtlasMaskLayer* NewLayer = NewObject<URedAtlasMaskLayer>(this);
	NewLayer->LayerName = Name;
	NewLayer->MaskTexture = Mask;

	// Note: Priority parameter ignored - array order determines priority
	// Add layer to end of array (highest priority position)
	MaskLayers.Add(NewLayer);

	return NewLayer;
}

void URedAtlasFoliageComponent::RemoveMaskLayer(URedAtlasMaskLayer* Layer)
{
	if (Layer)
	{
		MaskLayers.Remove(Layer);
	}
}

URedAtlasMaskLayer* URedAtlasFoliageComponent::GetLayerAtPosition(const FVector& WorldPosition) const
{
	if (!MaskProcessor)
	{
		return nullptr;
	}

	FVector2D WorldPos2D(WorldPosition.X, WorldPosition.Y);
	return MaskProcessor->GetWinningLayer(MaskLayers, WorldPos2D, WorldOrigin, WorldSize);
}

int32 URedAtlasFoliageComponent::GetTotalInstanceCount() const
{
	int32 TotalCount = 0;

	for (const auto& Pair : HISMComponentCache)
	{
		if (Pair.Value)
		{
			TotalCount += Pair.Value->GetInstanceCount();
		}
	}

	return TotalCount;
}

int32 URedAtlasFoliageComponent::GetInstanceCountForMesh(UStaticMesh* Mesh) const
{
	if (!Mesh)
	{
		return 0;
	}

	const TObjectPtr<UHierarchicalInstancedStaticMeshComponent>* FoundComponent = HISMComponentCache.Find(Mesh);
	if (FoundComponent && *FoundComponent)
	{
		return (*FoundComponent)->GetInstanceCount();
	}

	return 0;
}

void URedAtlasFoliageComponent::ConfigureFromManifest()
{
	if (FoliageManifestJSONPath.FilePath.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas] Foliage Manifest JSON Path is empty. Please set it in component properties."));
		return;
	}

	if (SpeciesLibraryJSONPath.FilePath.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas] Species Library JSON Path is empty. Please set it in component properties."));
		return;
	}

	if (!SpeciesMeshMap)
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas] Species Mesh Map is not assigned. Please assign it in component properties."));
		return;
	}

	UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Configuring component from manifest: %s"), *FoliageManifestJSONPath.FilePath);

	int32 LayersCreated = URedAtlasManifestLoader::ConfigureComponentFromManifest(
		this,
		FoliageManifestJSONPath.FilePath,
		SpeciesMeshMap,
		SpeciesLibraryJSONPath.FilePath
	);

	if (LayersCreated > 0)
	{
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Successfully configured %d mask layers from manifest"), LayersCreated);
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas] Next steps:"));
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   1. Verify mask textures are assigned (or assign manually if not found)"));
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   2. Click 'Detect Landscape Bounds' to set WorldOrigin/WorldSize"));
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas]   3. Click 'Regenerate Foliage' to spawn foliage"));
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas] Failed to configure from manifest. Check log for details."));
	}
}

void URedAtlasFoliageComponent::DetectLandscapeBounds()
{
	if (!TargetLandscape)
	{
		// Try to find landscape in the world
		if (UWorld* World = GetWorld())
		{
			for (TActorIterator<ALandscape> It(World); It; ++It)
			{
				TargetLandscape = *It;
				break;
			}
		}
	}

	if (TargetLandscape)
	{
		FVector Origin, Extent;
		TargetLandscape->GetActorBounds(false, Origin, Extent);

		WorldOrigin = Origin - Extent;
		WorldSize = Extent * 2.0f;
		WorldSize.Z = 0.0f; // Don't care about Z for masks

		UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageComponent: Auto-detected landscape bounds: Origin=%s, Size=%s"),
			*WorldOrigin.ToString(), *WorldSize.ToString());
	}
}

UHierarchicalInstancedStaticMeshComponent* URedAtlasFoliageComponent::GetOrCreateHISMComponent(
	UStaticMesh* Mesh,
	const FRedAtlasFoliageType& FoliageType)
{
	if (!Mesh)
	{
		return nullptr;
	}

	// Check cache
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent>* FoundComponent = HISMComponentCache.Find(Mesh);
	if (FoundComponent && *FoundComponent)
	{
		return *FoundComponent;
	}

	// Create new HISM component
	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return nullptr;
	}

	UHierarchicalInstancedStaticMeshComponent* HISM = NewObject<UHierarchicalInstancedStaticMeshComponent>(
		Owner,
		UHierarchicalInstancedStaticMeshComponent::StaticClass(),
		*FString::Printf(TEXT("RedAtlasFoliage_%s"), *Mesh->GetName()),
		RF_Transient | RF_DuplicateTransient | RF_TextExportTransient
	);

	if (HISM)
	{
		// Mark component as editor-only and non-serializable
		HISM->SetFlags(RF_Transient);
		HISM->bIsEditorOnly = false;
		HISM->CreationMethod = EComponentCreationMethod::Instance;

		HISM->SetStaticMesh(Mesh);
		HISM->SetCullDistances(0, FoliageType.CullDistance);
		HISM->SetCastShadow(FoliageType.bCastShadows);
		HISM->bCastStaticShadow = FoliageType.bCastStaticShadows;
		HISM->bAffectDistanceFieldLighting = FoliageType.bAffectDistanceFieldLighting;
		HISM->SetCollisionProfileName(FoliageType.CollisionPresetName);
		HISM->SetCollisionEnabled(FoliageType.bEnableCollision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);

		// Apply override materials
		for (int32 i = 0; i < FoliageType.OverrideMaterials.Num(); ++i)
		{
			if (FoliageType.OverrideMaterials[i])
			{
				HISM->SetMaterial(i, FoliageType.OverrideMaterials[i]);
			}
		}

		HISM->SetupAttachment(this);
		HISM->RegisterComponent();

		// Cache it
		HISMComponentCache.Add(Mesh, HISM);
	}

	return HISM;
}

void URedAtlasFoliageComponent::ClearAllHISMComponents()
{
	for (auto& Pair : HISMComponentCache)
	{
		if (Pair.Value)
		{
			Pair.Value->ClearInstances();
			Pair.Value->DestroyComponent();
		}
	}
}

void URedAtlasFoliageComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Only tick if streaming is enabled
	if (!bEnableStreaming)
	{
		return;
	}

	TimeSinceLastStreamingUpdate += DeltaTime;

	// Check if it's time to update streaming
	if (TimeSinceLastStreamingUpdate >= StreamingUpdateInterval)
	{
		UpdateStreaming();
		TimeSinceLastStreamingUpdate = 0.0f;
	}
}

void URedAtlasFoliageComponent::UpdateStreaming()
{
	if (!FoliageSpawner || !MaskProcessor)
	{
		return;
	}

	FVector PlayerLocation = GetPlayerLocation();
	FVector2D PlayerLocation2D(PlayerLocation.X, PlayerLocation.Y);

	// Calculate chunk size (chunk = group of grid cells)
	float ChunkSize = GridCellSize * CellsPerChunk;
	int32 TotalChunksX = FMath::CeilToInt(WorldSize.X / ChunkSize);
	int32 TotalChunksY = FMath::CeilToInt(WorldSize.Y / ChunkSize);

	TSet<FIntPoint> ChunksToLoad;
	TSet<FIntPoint> ChunksToUnload;

	// Find chunks within streaming distance
	for (int32 ChunkX = 0; ChunkX < TotalChunksX; ++ChunkX)
	{
		for (int32 ChunkY = 0; ChunkY < TotalChunksY; ++ChunkY)
		{
			// Calculate chunk center
			FVector2D ChunkCenter(
				WorldOrigin.X + (ChunkX + 0.5f) * ChunkSize,
				WorldOrigin.Y + (ChunkY + 0.5f) * ChunkSize
			);

			float DistanceToPlayer = FVector2D::Distance(PlayerLocation2D, ChunkCenter);

			FIntPoint ChunkIndex(ChunkX, ChunkY);
			bool bIsLoaded = LoadedChunks.Contains(ChunkIndex);

			// Load chunk if within streaming distance and not already loaded
			if (DistanceToPlayer <= StreamingDistance && !bIsLoaded)
			{
				ChunksToLoad.Add(ChunkIndex);
			}
			// Unload chunk if beyond unload distance and currently loaded
			else if (DistanceToPlayer > UnloadDistance && bIsLoaded)
			{
				ChunksToUnload.Add(ChunkIndex);
			}
		}
	}

	// Unload chunks first to free memory
	for (const FIntPoint& ChunkIndex : ChunksToUnload)
	{
		UnloadChunk(ChunkIndex, ChunkSize);
		LoadedChunks.Remove(ChunkIndex);
	}

	// Load new chunks
	for (const FIntPoint& ChunkIndex : ChunksToLoad)
	{
		LoadChunk(ChunkIndex, ChunkSize);
		LoadedChunks.Add(ChunkIndex);
	}

	if (ChunksToLoad.Num() > 0 || ChunksToUnload.Num() > 0)
	{
		UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageComponent: Streaming update - Loaded: %d, Unloaded: %d, Total: %d"),
			ChunksToLoad.Num(), ChunksToUnload.Num(), LoadedChunks.Num());
	}
}

FVector URedAtlasFoliageComponent::GetPlayerLocation() const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return FVector::ZeroVector;
	}

	// Get first player controller
	APlayerController* PC = World->GetFirstPlayerController();
	if (PC && PC->GetPawn())
	{
		return PC->GetPawn()->GetActorLocation();
	}

	return FVector::ZeroVector;
}

void URedAtlasFoliageComponent::LoadChunk(const FIntPoint& ChunkIndex, float ChunkSize)
{
	if (!FoliageSpawner || !MaskProcessor)
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasFoliageComponent: Cannot load chunk - subsystems not initialized"));
		return;
	}

	// Spawn foliage for this chunk
	FChunkInstanceData ChunkData;
	int32 InstancesSpawned = FoliageSpawner->GenerateFoliageForChunk(
		this,
		MaskLayers,
		MaskProcessor,
		ChunkIndex,
		ChunkSize,
		GridCellSize,
		WorldOrigin,
		WorldSize,
		RandomSeed,
		ChunkData.InstanceIndices
	);

	// Store chunk data for later unloading
	if (InstancesSpawned > 0)
	{
		ChunkInstanceData.Add(ChunkIndex, ChunkData);
		UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageComponent: Loaded chunk (%d, %d) with %d instances"),
			ChunkIndex.X, ChunkIndex.Y, InstancesSpawned);
	}
}

void URedAtlasFoliageComponent::UnloadChunk(const FIntPoint& ChunkIndex, float ChunkSize)
{
	// Find chunk data
	FChunkInstanceData* ChunkData = ChunkInstanceData.Find(ChunkIndex);
	if (!ChunkData)
	{
		return; // Chunk not loaded or has no data
	}

	int32 TotalInstancesRemoved = 0;

	// Remove instances for each mesh in this chunk
	for (auto& Pair : ChunkData->InstanceIndices)
	{
		UStaticMesh* Mesh = Pair.Key;
		TArray<int32>& InstanceIndices = Pair.Value;

		// Find HISM component for this mesh
		TObjectPtr<UHierarchicalInstancedStaticMeshComponent>* HISMPtr = HISMComponentCache.Find(Mesh);
		if (!HISMPtr || !(*HISMPtr))
		{
			continue;
		}

		UHierarchicalInstancedStaticMeshComponent* HISM = *HISMPtr;

		// Sort indices in descending order to remove from back to front
		// This prevents index shifting issues
		InstanceIndices.Sort([](int32 A, int32 B) { return A > B; });

		// Remove each instance
		for (int32 InstanceIndex : InstanceIndices)
		{
			if (InstanceIndex >= 0 && InstanceIndex < HISM->GetInstanceCount())
			{
				HISM->RemoveInstance(InstanceIndex);
				TotalInstancesRemoved++;
			}
		}

		// Update indices in other chunks (instances after removed ones shift down)
		// This is complex - for now we'll just mark this as a limitation
		// TODO: Implement proper index tracking after removal
	}

	// Remove chunk data
	ChunkInstanceData.Remove(ChunkIndex);

	UE_LOG(LogTemp, Log, TEXT("RedAtlasFoliageComponent: Unloaded chunk (%d, %d), removed %d instances"),
		ChunkIndex.X, ChunkIndex.Y, TotalInstancesRemoved);
}

void URedAtlasFoliageComponent::ExportParametersToLog()
{
	UE_LOG(LogTemp, Log, TEXT("=== Red Atlas Foliage Parameters Export ==="));
	UE_LOG(LogTemp, Log, TEXT("Copy the JSON below to update your species_library.json"));
	UE_LOG(LogTemp, Log, TEXT(""));

	// Build JSON for all layers and species
	FString JSONOutput = TEXT("{\n");

	// Collect all unique species from all layers
	TMap<FString, FRedAtlasFoliageType> UniqueSpecies;

	for (const URedAtlasMaskLayer* Layer : MaskLayers)
	{
		if (!Layer)
		{
			continue;
		}

		for (const FRedAtlasFoliageType& FoliageType : Layer->FoliageTypes)
		{
			if (!FoliageType.Mesh)
			{
				continue;
			}

			FString SpeciesName = FoliageType.Mesh->GetName();
			UniqueSpecies.Add(SpeciesName, FoliageType);
		}
	}

	// Export each species
	int32 SpeciesIndex = 0;
	for (const auto& Pair : UniqueSpecies)
	{
		const FString& SpeciesName = Pair.Key;
		const FRedAtlasFoliageType& FoliageType = Pair.Value;

		if (SpeciesIndex > 0)
		{
			JSONOutput += TEXT(",\n");
		}

		JSONOutput += FString::Printf(TEXT("  \"%s\": {\n"), *SpeciesName);
		JSONOutput += FString::Printf(TEXT("    \"name\": \"%s\",\n"), *SpeciesName);
		JSONOutput += FString::Printf(TEXT("    \"display_name\": \"%s\",\n"), *SpeciesName.Replace(TEXT("_"), TEXT(" ")));
		JSONOutput += FString::Printf(TEXT("    \"minimum_distance\": %.1f,\n"), FoliageType.MinimumDistance);
		JSONOutput += FString::Printf(TEXT("    \"scale_min\": %.2f,\n"), FoliageType.ScaleRange.Min);
		JSONOutput += FString::Printf(TEXT("    \"scale_max\": %.2f,\n"), FoliageType.ScaleRange.Max);
		JSONOutput += FString::Printf(TEXT("    \"rotation_min\": %.1f,\n"), FoliageType.RotationRange.Min);
		JSONOutput += FString::Printf(TEXT("    \"rotation_max\": %.1f,\n"), FoliageType.RotationRange.Max);
		JSONOutput += FString::Printf(TEXT("    \"surface_alignment\": %.2f,\n"), FoliageType.SurfaceAlignmentStrength);
		JSONOutput += FString::Printf(TEXT("    \"cast_shadows\": %s,\n"), FoliageType.bCastShadows ? TEXT("true") : TEXT("false"));
		JSONOutput += FString::Printf(TEXT("    \"cull_distance\": %d,\n"), FoliageType.CullDistance);
		JSONOutput += FString::Printf(TEXT("    \"mesh_assets\": []\n"));
		JSONOutput += TEXT("  }");

		SpeciesIndex++;
	}

	JSONOutput += TEXT("\n}");

	// Log the JSON
	UE_LOG(LogTemp, Log, TEXT("%s"), *JSONOutput);
	UE_LOG(LogTemp, Log, TEXT(""));
	UE_LOG(LogTemp, Log, TEXT("=== End Export ==="));
	UE_LOG(LogTemp, Log, TEXT("Total species exported: %d"), UniqueSpecies.Num());
}

void URedAtlasFoliageComponent::ExportParametersToFile(const FString& FilePath)
{
	if (FilePath.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas Export] File path is empty"));
		return;
	}

	// Build JSON for all layers and species
	FString JSONOutput = TEXT("{\n");

	// Collect all unique species from all layers
	TMap<FString, FRedAtlasFoliageType> UniqueSpecies;

	for (const URedAtlasMaskLayer* Layer : MaskLayers)
	{
		if (!Layer)
		{
			continue;
		}

		for (const FRedAtlasFoliageType& FoliageType : Layer->FoliageTypes)
		{
			if (!FoliageType.Mesh)
			{
				continue;
			}

			FString SpeciesName = FoliageType.Mesh->GetName();
			UniqueSpecies.Add(SpeciesName, FoliageType);
		}
	}

	// Export each species
	int32 SpeciesIndex = 0;
	for (const auto& Pair : UniqueSpecies)
	{
		const FString& SpeciesName = Pair.Key;
		const FRedAtlasFoliageType& FoliageType = Pair.Value;

		if (SpeciesIndex > 0)
		{
			JSONOutput += TEXT(",\n");
		}

		JSONOutput += FString::Printf(TEXT("  \"%s\": {\n"), *SpeciesName);
		JSONOutput += FString::Printf(TEXT("    \"name\": \"%s\",\n"), *SpeciesName);
		JSONOutput += FString::Printf(TEXT("    \"display_name\": \"%s\",\n"), *SpeciesName.Replace(TEXT("_"), TEXT(" ")));
		JSONOutput += FString::Printf(TEXT("    \"minimum_distance\": %.1f,\n"), FoliageType.MinimumDistance);
		JSONOutput += FString::Printf(TEXT("    \"scale_min\": %.2f,\n"), FoliageType.ScaleRange.Min);
		JSONOutput += FString::Printf(TEXT("    \"scale_max\": %.2f,\n"), FoliageType.ScaleRange.Max);
		JSONOutput += FString::Printf(TEXT("    \"rotation_min\": %.1f,\n"), FoliageType.RotationRange.Min);
		JSONOutput += FString::Printf(TEXT("    \"rotation_max\": %.1f,\n"), FoliageType.RotationRange.Max);
		JSONOutput += FString::Printf(TEXT("    \"surface_alignment\": %.2f,\n"), FoliageType.SurfaceAlignmentStrength);
		JSONOutput += FString::Printf(TEXT("    \"cast_shadows\": %s,\n"), FoliageType.bCastShadows ? TEXT("true") : TEXT("false"));
		JSONOutput += FString::Printf(TEXT("    \"cull_distance\": %d,\n"), FoliageType.CullDistance);
		JSONOutput += FString::Printf(TEXT("    \"mesh_assets\": []\n"));
		JSONOutput += TEXT("  }");

		SpeciesIndex++;
	}

	JSONOutput += TEXT("\n}");

	// Write to file
	if (FFileHelper::SaveStringToFile(JSONOutput, *FilePath))
	{
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas Export] Successfully exported %d species to: %s"), UniqueSpecies.Num(), *FilePath);
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas Export] Failed to write file: %s"), *FilePath);
	}
}
