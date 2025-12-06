// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasSpeciesMeshMap.h"

URedAtlasSpeciesMeshMap::URedAtlasSpeciesMeshMap()
{
	// Default constructor
}

void URedAtlasSpeciesMeshMap::RebuildCache()
{
	SpeciesMeshCache.Empty();

	for (const FSpeciesMeshMapping& Mapping : MeshMappings)
	{
		if (!Mapping.SpeciesName.IsEmpty() && Mapping.Mesh)
		{
			SpeciesMeshCache.Add(Mapping.SpeciesName, Mapping.Mesh);
		}
		else if (!Mapping.SpeciesName.IsEmpty() && !Mapping.Mesh)
		{
			// Warn about species with no mesh assigned
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Mesh Map] Species '%s' has no mesh assigned in mesh map data asset"), *Mapping.SpeciesName);
		}
	}
}

UStaticMesh* URedAtlasSpeciesMeshMap::FindMeshForSpecies(const FString& SpeciesName) const
{
	// Rebuild cache if empty (lazy init)
	if (SpeciesMeshCache.Num() == 0 && MeshMappings.Num() > 0)
	{
		const_cast<URedAtlasSpeciesMeshMap*>(this)->RebuildCache();
	}

	if (const TObjectPtr<UStaticMesh>* Found = SpeciesMeshCache.Find(SpeciesName))
	{
		return *Found;
	}

	return nullptr;
}

bool URedAtlasSpeciesMeshMap::HasSpecies(const FString& SpeciesName) const
{
	return FindMeshForSpecies(SpeciesName) != nullptr;
}

TArray<FString> URedAtlasSpeciesMeshMap::GetAllSpeciesNames() const
{
	TArray<FString> Names;
	Names.Reserve(MeshMappings.Num());

	for (const FSpeciesMeshMapping& Mapping : MeshMappings)
	{
		if (!Mapping.SpeciesName.IsEmpty())
		{
			Names.Add(Mapping.SpeciesName);
		}
	}

	return Names;
}

#if WITH_EDITOR
void URedAtlasSpeciesMeshMap::ValidateMeshMap()
{
	TMap<FString, int32> NameCounts;
	TArray<FString> Issues;

	// Check for duplicates and invalid mappings
	for (int32 i = 0; i < MeshMappings.Num(); ++i)
	{
		const FSpeciesMeshMapping& Mapping = MeshMappings[i];

		if (Mapping.SpeciesName.IsEmpty())
		{
			Issues.Add(FString::Printf(TEXT("[%d] Species has empty name"), i));
		}

		if (!Mapping.Mesh)
		{
			Issues.Add(FString::Printf(TEXT("[%d] Species '%s' has no mesh assigned"), i, *Mapping.SpeciesName));
		}

		// Count duplicates
		int32& Count = NameCounts.FindOrAdd(Mapping.SpeciesName, 0);
		Count++;
	}

	// Report duplicates
	for (const auto& Pair : NameCounts)
	{
		if (Pair.Value > 1)
		{
			Issues.Add(FString::Printf(TEXT("Duplicate species name '%s' appears %d times"), *Pair.Key, Pair.Value));
		}
	}

	// Print results
	if (Issues.Num() == 0)
	{
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas Mesh Map] Validation passed! %d mappings, no issues."), MeshMappings.Num());
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Mesh Map] Validation found %d issues:"), Issues.Num());
		for (const FString& Issue : Issues)
		{
			UE_LOG(LogTemp, Warning, TEXT("  - %s"), *Issue);
		}
	}

	// Rebuild cache
	RebuildCache();
}

void URedAtlasSpeciesMeshMap::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);

	// Rebuild cache when mesh mappings change
	if (PropertyChangedEvent.GetPropertyName() == GET_MEMBER_NAME_CHECKED(URedAtlasSpeciesMeshMap, MeshMappings))
	{
		RebuildCache();
	}
}
#endif
