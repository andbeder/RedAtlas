// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "RedAtlasFoliageType.h"
#include "RedAtlasJSONLoader.generated.h"

class URedAtlasSpeciesMeshMap;

/**
 * Parsed species data from Red Atlas JSON.
 * Matches the FoliageSpecies structure from Python species.py.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasJSONSpecies
{
	GENERATED_BODY()

	// Identification
	FString Name;
	FString DisplayName;
	FString Description;

	// UE Asset References (not used in UE - mesh comes from mesh map)
	TArray<FString> MeshAssets;

	// Spawning Parameters
	float BaseDensity = 0.5f;
	float DensityStdDev = 0.1f;

	// Spatial Distribution
	float MinimumDistance = 200.0f;

	// Transform Randomization
	float ScaleMin = 0.8f;
	float ScaleMax = 1.2f;
	float RotationMin = 0.0f;
	float RotationMax = 360.0f;
	float SurfaceAlignment = 0.1f;

	// Rendering
	bool bCastShadows = true;
	float CullDistance = 10000.0f;

	/** Convert to FRedAtlasFoliageType with mesh from mesh map */
	FRedAtlasFoliageType ToFoliageType(UStaticMesh* Mesh, float DensityMultiplier = 1.0f) const;
};

/**
 * Utility class for loading Red Atlas species library JSON files.
 *
 * This class reads the species_library.json file created by the Python app
 * and parses species definitions into UE-compatible structures.
 */
UCLASS()
class REDATLASFOLIAGE_API URedAtlasJSONLoader : public UObject
{
	GENERATED_BODY()

public:

	/**
	 * Load species library from JSON file.
	 *
	 * @param FilePath Absolute path to species_library.json
	 * @param OutSpecies Array of parsed species data
	 * @return True if loaded successfully
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas|JSON")
	static bool LoadSpeciesLibrary(const FString& FilePath, TArray<FRedAtlasJSONSpecies>& OutSpecies);

	/**
	 * Find species by name in loaded species array.
	 *
	 * @param Species Array of species to search
	 * @param SpeciesName Name to find
	 * @param OutSpeciesData Found species data
	 * @return True if found
	 */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas|JSON")
	static bool FindSpeciesByName(const TArray<FRedAtlasJSONSpecies>& Species, const FString& SpeciesName, FRedAtlasJSONSpecies& OutSpeciesData);

	/**
	 * Create foliage types from JSON species + mesh map.
	 *
	 * @param JSONSpecies Array of parsed JSON species
	 * @param MeshMap Mesh mapping asset
	 * @param SpeciesNames Names of species to create foliage types for
	 * @param DensityMultipliers Optional density multipliers per species (matches SpeciesNames order)
	 * @param OutFoliageTypes Output array of foliage types ready for spawning
	 * @return Number of foliage types successfully created
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas|JSON")
	static int32 CreateFoliageTypesFromJSON(
		const TArray<FRedAtlasJSONSpecies>& JSONSpecies,
		URedAtlasSpeciesMeshMap* MeshMap,
		const TArray<FString>& SpeciesNames,
		const TArray<float>& DensityMultipliers,
		TArray<FRedAtlasFoliageType>& OutFoliageTypes
	);

private:

	/** Parse single species from JSON object */
	static bool ParseSpeciesFromJSON(const TSharedPtr<FJsonObject>& JsonObject, FRedAtlasJSONSpecies& OutSpecies);
};
