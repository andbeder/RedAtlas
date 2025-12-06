// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "RedAtlasSpeciesMeshMap.generated.h"

/**
 * Simple mapping of Red Atlas species names to Unreal Engine static meshes.
 *
 * This is the ONLY manual configuration needed in UE.
 * All spawning parameters (density, scale, rotation, etc.) are read from
 * Red Atlas species_library.json at runtime.
 *
 * Workflow:
 * 1. Create this asset once per project
 * 2. Map species names to UE static meshes
 * 3. Configure RedAtlasFoliageComponent to:
 *    - Reference this mesh map
 *    - Point to Red Atlas species_library.json file path
 * 4. Edit parameters in Red Atlas Python app
 * 5. Click Regenerate Foliage in UE → automatically reads latest JSON
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FSpeciesMeshMapping
{
	GENERATED_BODY()

	/** Red Atlas species name (must match 'name' field in species_library.json) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Mapping")
	FString SpeciesName;

	/** Static mesh to spawn for this species */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Mapping")
	TObjectPtr<UStaticMesh> Mesh;

	/** Optional: Override parameters from JSON (if not nullptr, uses these instead of JSON values) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Mapping|Advanced")
	bool bOverrideJSONParameters = false;

	/** Optional: Override materials */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Mapping|Advanced", meta = (EditCondition = "bOverrideJSONParameters"))
	TArray<TObjectPtr<UMaterialInterface>> OverrideMaterials;

	FSpeciesMeshMapping()
		: bOverrideJSONParameters(false)
	{}

	FSpeciesMeshMapping(const FString& InSpeciesName, UStaticMesh* InMesh)
		: SpeciesName(InSpeciesName)
		, Mesh(InMesh)
		, bOverrideJSONParameters(false)
	{}
};

/**
 * Project-wide species-to-mesh mapping data asset.
 *
 * Create one asset per project and configure all species→mesh mappings.
 * All other parameters (density, scale, rotation) come from Red Atlas JSON.
 */
UCLASS(BlueprintType)
class REDATLASFOLIAGE_API URedAtlasSpeciesMeshMap : public UDataAsset
{
	GENERATED_BODY()

public:
	URedAtlasSpeciesMeshMap();

	// ========================================
	// Mesh Mappings
	// ========================================

	/** Array of species name → mesh mappings */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Mapping", meta = (TitleProperty = "SpeciesName"))
	TArray<FSpeciesMeshMapping> MeshMappings;

	// ========================================
	// Query Methods
	// ========================================

	/** Find mesh for species name */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	UStaticMesh* FindMeshForSpecies(const FString& SpeciesName) const;

	/** Check if species has mesh mapping */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	bool HasSpecies(const FString& SpeciesName) const;

	/** Get all mapped species names */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	TArray<FString> GetAllSpeciesNames() const;

	/** Get mapping count */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	int32 GetMappingCount() const { return MeshMappings.Num(); }

	// ========================================
	// Editor Helpers
	// ========================================

#if WITH_EDITOR
	/** Validate mesh map (check for duplicates, missing meshes, etc.) */
	UFUNCTION(CallInEditor, Category = "Red Atlas")
	void ValidateMeshMap();

	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif

private:
	/** Cached species map for fast lookup (species_name → mesh) */
	UPROPERTY(Transient)
	TMap<FString, TObjectPtr<UStaticMesh>> SpeciesMeshCache;

	/** Rebuild species mesh cache */
	void RebuildCache();
};
