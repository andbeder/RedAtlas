// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "UObject/NoExportTypes.h"
#include "RedAtlasManifestLoader.generated.h"

class URedAtlasMaskLayer;
class URedAtlasFoliageComponent;
class URedAtlasSpeciesMeshMap;
struct FRedAtlasSpeciesAssignment;

/**
 * Structure representing a species assignment from the manifest JSON.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasManifestSpecies
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString Name;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	float DensityMultiplier = 1.0f;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	float Weight = 1.0f;
};

/**
 * Structure representing a sub-layer (channel) in the manifest JSON.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasManifestSubLayer
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString Name;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString Channel; // "R", "G", "B", or "None"

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	TArray<FRedAtlasManifestSpecies> Species;
};

/**
 * Structure representing a layer in the manifest JSON.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasManifestLayer
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString Name;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString MaskFile;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	TArray<FRedAtlasManifestSubLayer> SubLayers;
};

/**
 * Structure representing the entire foliage manifest JSON.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasFoliageManifest
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString Version;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	FString ProjectName;

	UPROPERTY(BlueprintReadWrite, Category = "Red Atlas")
	TArray<FRedAtlasManifestLayer> Layers;

	// Note: species_library embedded in manifest but not needed here
	// (we use SpeciesMeshMap + species_library.json separately)
};

/**
 * Utility class for loading Red Atlas foliage manifest JSON files.
 *
 * The manifest contains layer definitions with subchannel -> species mappings
 * exported from the Red Atlas Python application.
 */
UCLASS()
class REDATLASFOLIAGE_API URedAtlasManifestLoader : public UObject
{
	GENERATED_BODY()

public:

	/**
	 * Load a foliage manifest from a JSON file.
	 *
	 * @param FilePath Absolute path to the manifest JSON file
	 * @param OutManifest Parsed manifest structure
	 * @return True if successful, false otherwise
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	static bool LoadManifest(const FString& FilePath, FRedAtlasFoliageManifest& OutManifest);

	/**
	 * Auto-configure a RedAtlasFoliageComponent from a manifest file.
	 *
	 * This function:
	 * 1. Loads the manifest JSON
	 * 2. Clears existing mask layers on the component
	 * 3. Creates new mask layers based on manifest structure
	 * 4. Assigns species from manifest to each layer
	 * 5. Uses Component->LayerTextures map for texture assignments
	 *
	 * @param Component Component to configure (must have LayerTextures map populated)
	 * @param ManifestFilePath Path to manifest JSON file
	 * @param SpeciesMeshMap Species mesh mapping asset
	 * @param SpeciesLibraryPath Path to species_library.json (for JSON workflow)
	 * @return Number of layers successfully configured, or -1 on failure
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	static int32 ConfigureComponentFromManifest(
		URedAtlasFoliageComponent* Component,
		const FString& ManifestFilePath,
		URedAtlasSpeciesMeshMap* SpeciesMeshMap,
		const FString& SpeciesLibraryPath
	);

	/**
	 * Find a texture asset by name in the content browser.
	 *
	 * @param TextureName Name of the texture (e.g., "ProjectName_Mask_Trees_rgba")
	 * @param SearchPath Optional search path (e.g., "/Game/Textures/Masks")
	 * @return Texture asset if found, nullptr otherwise
	 */
	static UTexture2D* FindTextureByName(const FString& TextureName, const FString& SearchPath = TEXT(""));

private:

	/** Parse manifest JSON into structure */
	static bool ParseManifestJSON(const FString& JSONString, FRedAtlasFoliageManifest& OutManifest);

	/** Create a mask layer from manifest layer definition */
	static URedAtlasMaskLayer* CreateMaskLayerFromManifest(
		URedAtlasFoliageComponent* Component,
		const FRedAtlasManifestLayer& ManifestLayer,
		const FRedAtlasManifestSubLayer& SubLayer,
		int32 Priority,
		UTexture2D* MaskTexture
	);
};
