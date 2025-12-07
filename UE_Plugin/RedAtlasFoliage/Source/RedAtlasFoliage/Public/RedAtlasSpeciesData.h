// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "RedAtlasFoliageType.h"
#include "RedAtlasSpeciesData.generated.h"

/**
 * Data asset representing a single foliage species with all spawning parameters.
 * Maps a Red Atlas species name to UE static mesh and foliage properties.
 *
 * This asset matches the FoliageSpecies data from Red Atlas Python app:
 * - Species name must match the 'name' field in species_library.json
 * - All UE-specific parameters can be configured here
 * - Shared across entire project via species library
 */
UCLASS(BlueprintType)
class REDATLASFOLIAGE_API URedAtlasSpeciesData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	URedAtlasSpeciesData();

	// ========================================
	// Species Identity
	// ========================================

	/** Red Atlas species name - MUST match name in Python species_library.json */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Identity")
	FString SpeciesName;

	/** Display name for editor UI */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Identity")
	FString DisplayName;

	/** Optional description */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Identity", meta = (MultiLine = true))
	FString Description;

	/** Optional category for organization (e.g., "Trees", "Grass", "Rocks") */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Species Identity")
	FString Category;

	// ========================================
	// Mesh Configuration
	// ========================================

	/** Static mesh to spawn (from Red Atlas mesh_assets) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mesh")
	TObjectPtr<UStaticMesh> Mesh;

	/** Optional LOD override meshes */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mesh")
	TArray<TObjectPtr<UStaticMesh>> LODMeshes;

	// ========================================
	// Density Configuration (from Red Atlas)
	// ========================================

	/** DEPRECATED: Use MinimumDistance to control density (closer spacing = higher density) */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use MinimumDistance to control density instead"))
	float BaseDensity_DEPRECATED = 0.5f;

	/** DEPRECATED: Use MinimumDistance to control density (closer spacing = higher density) */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use MinimumDistance to control density instead"))
	float DensityStdDev_DEPRECATED = 0.1f;

	/** Minimum distance between instances in cm (PRIMARY DENSITY CONTROL - smaller = denser, larger = sparser) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Density", meta = (ClampMin = "1.0", ClampMax = "5000.0", UIMin = "10.0", UIMax = "1000.0"))
	float MinimumDistance = 200.0f;

	// ========================================
	// Transform Configuration (from Red Atlas)
	// ========================================

	/** Random scale variation (matches Red Atlas scale_range) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transform")
	FFloatInterval ScaleRange = FFloatInterval(0.8f, 1.2f);

	/** Random rotation variation in degrees (matches Red Atlas rotation_range) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transform")
	FFloatInterval RotationRange = FFloatInterval(0.0f, 360.0f);

	/** Whether to align mesh to landscape surface normal (matches Red Atlas align_to_surface) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transform")
	bool bAlignToSurface = true;

	/** How much to align to surface (matches Red Atlas surface_alignment_strength) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transform", meta = (ClampMin = "0.0", ClampMax = "1.0", EditCondition = "bAlignToSurface"))
	float SurfaceAlignmentStrength = 0.1f;

	/** Local offset from spawn point (matches Red Atlas position_offset) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transform")
	FVector PositionOffset = FVector::ZeroVector;

	/** Random position jitter within grid cell (matches Red Atlas position_jitter) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Transform", meta = (ClampMin = "0.0", ClampMax = "100.0"))
	float PositionJitter = 10.0f;

	// ========================================
	// Rendering Configuration (from Red Atlas)
	// ========================================

	/** Distance at which instances are culled (matches Red Atlas cull_distance) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rendering", meta = (ClampMin = "0", ClampMax = "100000"))
	int32 CullDistance = 10000;

	/** Whether instances cast shadows (matches Red Atlas cast_shadows) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rendering")
	bool bCastShadows = true;

	/** Whether to cast static shadows (matches Red Atlas cast_static_shadows) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rendering")
	bool bCastStaticShadows = true;

	/** Whether instances affect distance field lighting (matches Red Atlas affect_distance_field) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rendering")
	bool bAffectDistanceFieldLighting = true;

	/** Override materials for this species (matches Red Atlas override_materials) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rendering")
	TArray<TObjectPtr<UMaterialInterface>> OverrideMaterials;

	// ========================================
	// Collision Configuration (from Red Atlas)
	// ========================================

	/** Collision preset for instances (matches Red Atlas collision_preset) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Collision")
	FName CollisionPresetName = TEXT("NoCollision");

	/** Whether to enable collision for instances (matches Red Atlas enable_collision) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Collision")
	bool bEnableCollision = false;

	// ========================================
	// Helper Methods
	// ========================================

	/** Convert this species data to FRedAtlasFoliageType for spawning */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	FRedAtlasFoliageType ToFoliageType() const;

	/** Check if mesh is valid */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	bool IsValid() const { return Mesh != nullptr && !SpeciesName.IsEmpty(); }

#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif

	// Primary Asset ID for asset management
	virtual FPrimaryAssetId GetPrimaryAssetId() const override
	{
		return FPrimaryAssetId(TEXT("RedAtlasSpecies"), GetFName());
	}
};
