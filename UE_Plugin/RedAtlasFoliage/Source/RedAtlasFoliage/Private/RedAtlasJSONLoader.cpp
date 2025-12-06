// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasJSONLoader.h"
#include "RedAtlasSpeciesMeshMap.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

FRedAtlasFoliageType FRedAtlasJSONSpecies::ToFoliageType(UStaticMesh* Mesh, float DensityMultiplier) const
{
	FRedAtlasFoliageType FoliageType;

	// Mesh
	FoliageType.Mesh = Mesh;

	// Density
	FoliageType.BaseDensity = BaseDensity;
	FoliageType.DensityStdDev = DensityStdDev;
	FoliageType.DensityMultiplier = DensityMultiplier;
	FoliageType.MinimumDistance = MinimumDistance;

	// Transform
	FoliageType.ScaleRange = FFloatInterval(ScaleMin, ScaleMax);
	FoliageType.RotationRange = FFloatInterval(RotationMin, RotationMax);
	FoliageType.bAlignToSurface = (SurfaceAlignment > 0.01f);
	FoliageType.SurfaceAlignmentStrength = SurfaceAlignment;
	FoliageType.PositionJitter = 10.0f; // Default

	// Rendering
	FoliageType.CullDistance = FMath::TruncToInt(CullDistance);
	FoliageType.bCastShadows = bCastShadows;
	FoliageType.bCastStaticShadows = bCastShadows;
	FoliageType.bAffectDistanceFieldLighting = true;

	// Collision
	FoliageType.CollisionPresetName = TEXT("NoCollision");
	FoliageType.bEnableCollision = false;

	return FoliageType;
}

bool URedAtlasJSONLoader::LoadSpeciesLibrary(const FString& FilePath, TArray<FRedAtlasJSONSpecies>& OutSpecies)
{
	OutSpecies.Empty();

	// Read file
	FString JSONString;
	if (!FFileHelper::LoadFileToString(JSONString, *FilePath))
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas JSON] Failed to read file: %s"), *FilePath);
		return false;
	}

	// Parse JSON
	TSharedPtr<FJsonObject> JsonRoot;
	TSharedRef<TJsonReader<>> JsonReader = TJsonReaderFactory<>::Create(JSONString);

	if (!FJsonSerializer::Deserialize(JsonReader, JsonRoot) || !JsonRoot.IsValid())
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas JSON] Failed to parse JSON: %s"), *FilePath);
		return false;
	}

	// Try to get species as array format (legacy)
	const TArray<TSharedPtr<FJsonValue>>* SpeciesArray;
	if (JsonRoot->TryGetArrayField(TEXT("species"), SpeciesArray))
	{
		// Array format: { "species": [ {...}, {...} ] }
		for (const TSharedPtr<FJsonValue>& SpeciesValue : *SpeciesArray)
		{
			const TSharedPtr<FJsonObject> SpeciesObj = SpeciesValue->AsObject();
			if (!SpeciesObj.IsValid())
			{
				continue;
			}

			FRedAtlasJSONSpecies Species;
			if (ParseSpeciesFromJSON(SpeciesObj, Species))
			{
				OutSpecies.Add(Species);
			}
		}
	}
	else
	{
		// Dictionary format: { "oak_tree": {...}, "pine_tree": {...} }
		for (const auto& Pair : JsonRoot->Values)
		{
			const FString& SpeciesName = Pair.Key;
			const TSharedPtr<FJsonValue>& SpeciesValue = Pair.Value;

			if (!SpeciesValue.IsValid() || SpeciesValue->Type != EJson::Object)
			{
				continue;
			}

			const TSharedPtr<FJsonObject> SpeciesObj = SpeciesValue->AsObject();
			if (!SpeciesObj.IsValid())
			{
				continue;
			}

			FRedAtlasJSONSpecies Species;
			if (ParseSpeciesFromJSON(SpeciesObj, Species))
			{
				OutSpecies.Add(Species);
			}
		}
	}

	UE_LOG(LogTemp, Log, TEXT("[Red Atlas JSON] Loaded %d species from %s"), OutSpecies.Num(), *FilePath);
	return true;
}

bool URedAtlasJSONLoader::ParseSpeciesFromJSON(const TSharedPtr<FJsonObject>& JsonObject, FRedAtlasJSONSpecies& OutSpecies)
{
	// Required fields
	if (!JsonObject->TryGetStringField(TEXT("name"), OutSpecies.Name) || OutSpecies.Name.IsEmpty())
	{
		UE_LOG(LogTemp, Warning, TEXT("[Red Atlas JSON] Species has no name, skipping"));
		return false;
	}

	// Optional identification fields
	JsonObject->TryGetStringField(TEXT("display_name"), OutSpecies.DisplayName);
	JsonObject->TryGetStringField(TEXT("description"), OutSpecies.Description);

	// Mesh assets (not used in UE, but parse for completeness)
	const TArray<TSharedPtr<FJsonValue>>* MeshAssetsArray;
	if (JsonObject->TryGetArrayField(TEXT("mesh_assets"), MeshAssetsArray))
	{
		for (const TSharedPtr<FJsonValue>& Value : *MeshAssetsArray)
		{
			OutSpecies.MeshAssets.Add(Value->AsString());
		}
	}

	// Spawning parameters
	OutSpecies.BaseDensity = JsonObject->GetNumberField(TEXT("base_density"));
	OutSpecies.DensityStdDev = JsonObject->GetNumberField(TEXT("density_std_dev"));

	// Spatial distribution
	OutSpecies.MinimumDistance = JsonObject->GetNumberField(TEXT("minimum_distance"));

	// Transform randomization
	OutSpecies.ScaleMin = JsonObject->GetNumberField(TEXT("scale_min"));
	OutSpecies.ScaleMax = JsonObject->GetNumberField(TEXT("scale_max"));
	OutSpecies.RotationMin = JsonObject->GetNumberField(TEXT("rotation_min"));
	OutSpecies.RotationMax = JsonObject->GetNumberField(TEXT("rotation_max"));
	OutSpecies.SurfaceAlignment = JsonObject->GetNumberField(TEXT("surface_alignment"));

	// Rendering
	OutSpecies.bCastShadows = JsonObject->GetBoolField(TEXT("cast_shadows"));
	OutSpecies.CullDistance = JsonObject->GetNumberField(TEXT("cull_distance"));

	return true;
}

bool URedAtlasJSONLoader::FindSpeciesByName(const TArray<FRedAtlasJSONSpecies>& Species, const FString& SpeciesName, FRedAtlasJSONSpecies& OutSpeciesData)
{
	for (const FRedAtlasJSONSpecies& SpeciesData : Species)
	{
		if (SpeciesData.Name == SpeciesName)
		{
			OutSpeciesData = SpeciesData;
			return true;
		}
	}
	return false;
}

int32 URedAtlasJSONLoader::CreateFoliageTypesFromJSON(
	const TArray<FRedAtlasJSONSpecies>& JSONSpecies,
	URedAtlasSpeciesMeshMap* MeshMap,
	const TArray<FString>& SpeciesNames,
	const TArray<float>& DensityMultipliers,
	TArray<FRedAtlasFoliageType>& OutFoliageTypes)
{
	OutFoliageTypes.Empty();

	if (!MeshMap)
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas JSON] Mesh map is null"));
		return 0;
	}

	int32 SuccessCount = 0;

	for (int32 i = 0; i < SpeciesNames.Num(); ++i)
	{
		const FString& SpeciesName = SpeciesNames[i];
		float DensityMult = (i < DensityMultipliers.Num()) ? DensityMultipliers[i] : 1.0f;

		// Find species in JSON data
		FRedAtlasJSONSpecies SpeciesData;
		if (!FindSpeciesByName(JSONSpecies, SpeciesName, SpeciesData))
		{
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas JSON] Species '%s' not found in JSON"), *SpeciesName);
			continue;
		}

		// Find mesh in mesh map
		UStaticMesh* Mesh = MeshMap->FindMeshForSpecies(SpeciesName);
		if (!Mesh)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas JSON] Species '%s' has no mesh in mesh map"), *SpeciesName);
			continue;
		}

		// Create foliage type
		FRedAtlasFoliageType FoliageType = SpeciesData.ToFoliageType(Mesh, DensityMult);
		OutFoliageTypes.Add(FoliageType);
		SuccessCount++;

		UE_LOG(LogTemp, Verbose, TEXT("[Red Atlas JSON] Created foliage type for '%s' (density=%.2f, min_dist=%.0f)"),
			*SpeciesName, FoliageType.BaseDensity * FoliageType.DensityMultiplier, FoliageType.MinimumDistance);
	}

	return SuccessCount;
}
