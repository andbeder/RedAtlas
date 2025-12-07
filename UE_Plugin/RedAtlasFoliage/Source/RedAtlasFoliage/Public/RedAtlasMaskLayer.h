// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "UObject/NoExportTypes.h"
#include "RedAtlasFoliageType.h"
#include "RedAtlasMaskLayer.generated.h"

class URedAtlasSpeciesData;
class URedAtlasSpeciesLibrary;

/**
 * Species assignment for a mask layer (matches Red Atlas subchannel species assignment).
 * References a species from the library with custom weight and density multipliers.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasSpeciesAssignment
{
	GENERATED_BODY()

	/** Species name (must match name in species library) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species")
	FString SpeciesName;

	/** Direct reference to species data (auto-resolved from library) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Species")
	TObjectPtr<URedAtlasSpeciesData> SpeciesData;

	/** RGBA channel index for probabilistic selection (0=R, 1=G, 2=B, 3=A) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species", meta = (ClampMin = "0", ClampMax = "3"))
	int32 ChannelIndex = 0;

	/** DEPRECATED: Weight replaced by channel intensity-based probabilistic selection */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use ChannelIndex - probability determined by channel intensity"))
	float Weight_DEPRECATED = 1.0f;

	/** DEPRECATED: Use MinimumDistance to control density (closer spacing = higher density) */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use MinimumDistance to control density instead"))
	float DensityMultiplier_DEPRECATED = 1.0f;

	FRedAtlasSpeciesAssignment()
		: ChannelIndex(0)
	{}

	FRedAtlasSpeciesAssignment(const FString& InSpeciesName, int32 InChannelIndex = 0)
		: SpeciesName(InSpeciesName)
		, ChannelIndex(InChannelIndex)
	{}
};

/**
 * Represents a single mask layer with texture, foliage assignments, and landscape material settings.
 * Priority is determined by array order: later layers in MaskLayers array override earlier layers.
 * Example: MaskLayers[0] = Flowers, MaskLayers[1] = Trees → Trees will suppress Flowers where both are active.
 */
UCLASS(BlueprintType, EditInlineNew)
class REDATLASFOLIAGE_API URedAtlasMaskLayer : public UObject
{
	GENERATED_BODY()

public:
	URedAtlasMaskLayer();

	// ========================================
	// Mask Configuration
	// ========================================

	/** Display name of this mask layer */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
	FString LayerName;

	/** Grayscale mask texture (0-1 intensity) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
	TObjectPtr<UTexture2D> MaskTexture;

	/** Whether this layer is enabled and should be processed */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask")
	bool bEnabled = true;

	/** Minimum intensity threshold for this layer to be active (default: 0.0, any value > 0) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float IntensityThreshold = 0.0f;

	/** Blend distance in world units - allows foliage to bleed into adjacent mask areas (0 = no blending) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask", meta = (ClampMin = "0.0", ClampMax = "1000.0"))
	float BlendDistance = 100.0f;

	/** RGBA channel index to read from (0=R, 1=G, 2=B, 3=A, -1=Auto-detect grayscale) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mask", meta = (ClampMin = "-1", ClampMax = "3"))
	int32 ChannelIndex = -1;

	// ========================================
	// Foliage Configuration
	// ========================================

	/** NEW: Species assignments (species_name + weight + density_multiplier) - JSON workflow */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Species Assignment", meta = (TitleProperty = "SpeciesName"))
	TArray<FRedAtlasSpeciesAssignment> SpeciesAssignments;

	/** Resolved foliage types (populated from JSON + mesh map, EDITABLE for iteration) - Edit values here, then export to JSON */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Parameters (Editable)", meta = (TitleProperty = "Mesh"))
	TArray<FRedAtlasFoliageType> FoliageTypes;

	// ========================================
	// Landscape Material Configuration
	// ========================================

	/** Whether to paint landscape material for this layer */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material")
	bool bPaintLandscapeMaterial = false;

	/** Name of landscape layer to paint (e.g., "Dirt", "Grass", "Leaves") */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material", meta = (EditCondition = "bPaintLandscapeMaterial"))
	FName LandscapeLayerName;

	/** Material to use for this landscape layer (optional, usually set in landscape material) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material", meta = (EditCondition = "bPaintLandscapeMaterial"))
	TObjectPtr<UMaterialInterface> LandscapeMaterial;

	/** Whether to blend landscape material with adjacent layers */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material", meta = (EditCondition = "bPaintLandscapeMaterial"))
	bool bBlendMaterial = true;

	/** Blend radius in pixels for smooth material transitions */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landscape Material", meta = (ClampMin = "0", ClampMax = "100", EditCondition = "bPaintLandscapeMaterial && bBlendMaterial"))
	int32 BlendRadius = 5;

	// ========================================
	// Debug Visualization
	// ========================================

	/** Color to use for debug visualization in viewport */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Debug")
	FLinearColor DebugColor = FLinearColor::White;

	/** Whether to show this layer in debug visualization */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Debug")
	bool bShowDebugVisualization = false;

	// ========================================
	// Helper Methods
	// ========================================

	/** Get the total number of foliage types in this layer */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	int32 GetFoliageTypeCount() const { return FoliageTypes.Num(); }

	/** Check if this layer has any foliage types assigned */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	bool HasFoliageTypes() const { return FoliageTypes.Num() > 0; }

	/** Check if mask texture is valid and loaded */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	bool IsMaskTextureValid() const { return MaskTexture != nullptr; }
};
