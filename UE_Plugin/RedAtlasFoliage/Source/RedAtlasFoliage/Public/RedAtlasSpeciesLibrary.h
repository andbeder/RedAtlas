// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "RedAtlasSpeciesData.h"
#include "RedAtlasSpeciesLibrary.generated.h"

/**
 * Project-wide species library that maps Red Atlas species names to UE meshes and parameters.
 *
 * This asset serves as the central registry for all foliage species in your project.
 * Create one library asset and reference it from all RedAtlasFoliageComponents.
 *
 * Workflow:
 * 1. Create species data assets (one per species)
 * 2. Add them to this library
 * 3. Reference library in RedAtlasFoliageComponent
 * 4. Species names from Red Atlas JSON automatically resolve to UE meshes
 */
UCLASS(BlueprintType)
class REDATLASFOLIAGE_API URedAtlasSpeciesLibrary : public UDataAsset
{
	GENERATED_BODY()

public:
	URedAtlasSpeciesLibrary();

	// ========================================
	// Species Registry
	// ========================================

	/** Array of all species in this library */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Library")
	TArray<TObjectPtr<URedAtlasSpeciesData>> Species;

	// ========================================
	// Query Methods
	// ========================================

	/** Find species by name (matches Red Atlas species_name) */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	URedAtlasSpeciesData* FindSpeciesByName(const FString& SpeciesName) const;

	/** Get all species names in library */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	TArray<FString> GetAllSpeciesNames() const;

	/** Get species count */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	int32 GetSpeciesCount() const { return Species.Num(); }

	/** Get all species in a category */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	TArray<URedAtlasSpeciesData*> GetSpeciesByCategory(const FString& Category) const;

	/** Check if species exists */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	bool HasSpecies(const FString& SpeciesName) const;

	/** Get all unique categories */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	TArray<FString> GetAllCategories() const;

	// ========================================
	// Editor Helpers
	// ========================================

#if WITH_EDITOR
	/** Validate library (check for duplicates, invalid species, etc.) */
	UFUNCTION(CallInEditor, Category = "Red Atlas")
	void ValidateLibrary();

	/** Auto-populate from all species data assets in project */
	UFUNCTION(CallInEditor, Category = "Red Atlas")
	void AutoPopulateFromProject();

	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif

private:
	/** Cached species map for fast lookup (species_name -> species data) */
	UPROPERTY(Transient)
	TMap<FString, TObjectPtr<URedAtlasSpeciesData>> SpeciesMap;

	/** Rebuild species map */
	void RebuildSpeciesMap();
};
