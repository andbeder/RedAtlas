// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasSpeciesLibrary.h"

#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#endif

URedAtlasSpeciesLibrary::URedAtlasSpeciesLibrary()
{
	// Default constructor
}

void URedAtlasSpeciesLibrary::RebuildSpeciesMap()
{
	SpeciesMap.Empty();

	for (URedAtlasSpeciesData* SpeciesData : Species)
	{
		if (SpeciesData && !SpeciesData->SpeciesName.IsEmpty())
		{
			SpeciesMap.Add(SpeciesData->SpeciesName, SpeciesData);
		}
	}
}

URedAtlasSpeciesData* URedAtlasSpeciesLibrary::FindSpeciesByName(const FString& SpeciesName) const
{
	// Rebuild map if empty (lazy init)
	if (SpeciesMap.Num() == 0 && Species.Num() > 0)
	{
		const_cast<URedAtlasSpeciesLibrary*>(this)->RebuildSpeciesMap();
	}

	if (const TObjectPtr<URedAtlasSpeciesData>* Found = SpeciesMap.Find(SpeciesName))
	{
		return *Found;
	}

	return nullptr;
}

TArray<FString> URedAtlasSpeciesLibrary::GetAllSpeciesNames() const
{
	TArray<FString> Names;
	Names.Reserve(Species.Num());

	for (const URedAtlasSpeciesData* SpeciesData : Species)
	{
		if (SpeciesData && !SpeciesData->SpeciesName.IsEmpty())
		{
			Names.Add(SpeciesData->SpeciesName);
		}
	}

	return Names;
}

TArray<URedAtlasSpeciesData*> URedAtlasSpeciesLibrary::GetSpeciesByCategory(const FString& Category) const
{
	TArray<URedAtlasSpeciesData*> Result;

	for (URedAtlasSpeciesData* SpeciesData : Species)
	{
		if (SpeciesData && SpeciesData->Category == Category)
		{
			Result.Add(SpeciesData);
		}
	}

	return Result;
}

bool URedAtlasSpeciesLibrary::HasSpecies(const FString& SpeciesName) const
{
	return FindSpeciesByName(SpeciesName) != nullptr;
}

TArray<FString> URedAtlasSpeciesLibrary::GetAllCategories() const
{
	TSet<FString> UniqueCategories;

	for (const URedAtlasSpeciesData* SpeciesData : Species)
	{
		if (SpeciesData && !SpeciesData->Category.IsEmpty())
		{
			UniqueCategories.Add(SpeciesData->Category);
		}
	}

	return UniqueCategories.Array();
}

#if WITH_EDITOR
void URedAtlasSpeciesLibrary::ValidateLibrary()
{
	TMap<FString, int32> NameCounts;
	TArray<FString> Issues;

	// Check for duplicates and invalid species
	for (int32 i = 0; i < Species.Num(); ++i)
	{
		URedAtlasSpeciesData* SpeciesData = Species[i];

		if (!SpeciesData)
		{
			Issues.Add(FString::Printf(TEXT("[%d] Null species data"), i));
			continue;
		}

		if (SpeciesData->SpeciesName.IsEmpty())
		{
			Issues.Add(FString::Printf(TEXT("[%d] Species has empty name"), i));
		}

		if (!SpeciesData->Mesh)
		{
			Issues.Add(FString::Printf(TEXT("[%d] Species '%s' has no mesh assigned"), i, *SpeciesData->SpeciesName));
		}

		// Count duplicates
		int32& Count = NameCounts.FindOrAdd(SpeciesData->SpeciesName, 0);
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
		UE_LOG(LogTemp, Log, TEXT("[Red Atlas Species Library] Validation passed! %d species, no issues."), Species.Num());
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Species Library] Validation found %d issues:"), Issues.Num());
		for (const FString& Issue : Issues)
		{
			UE_LOG(LogTemp, Warning, TEXT("  - %s"), *Issue);
		}
	}

	// Rebuild map
	RebuildSpeciesMap();
}

void URedAtlasSpeciesLibrary::AutoPopulateFromProject()
{
	FAssetRegistryModule& AssetRegistryModule = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry");
	IAssetRegistry& AssetRegistry = AssetRegistryModule.Get();

	// Find all RedAtlasSpeciesData assets
	TArray<FAssetData> AssetDataList;
	FARFilter Filter;
	Filter.ClassPaths.Add(URedAtlasSpeciesData::StaticClass()->GetClassPathName());
	Filter.bRecursiveClasses = true;

	AssetRegistry.GetAssets(Filter, AssetDataList);

	// Clear existing species
	Species.Empty();

	// Add found species
	for (const FAssetData& AssetData : AssetDataList)
	{
		if (URedAtlasSpeciesData* SpeciesData = Cast<URedAtlasSpeciesData>(AssetData.GetAsset()))
		{
			Species.Add(SpeciesData);
		}
	}

	UE_LOG(LogTemp, Log, TEXT("[Red Atlas Species Library] Auto-populated with %d species from project"), Species.Num());

	// Rebuild map
	RebuildSpeciesMap();

	// Mark dirty
	MarkPackageDirty();
}

void URedAtlasSpeciesLibrary::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);

	// Rebuild species map when species array changes
	if (PropertyChangedEvent.GetPropertyName() == GET_MEMBER_NAME_CHECKED(URedAtlasSpeciesLibrary, Species))
	{
		RebuildSpeciesMap();
	}
}
#endif
