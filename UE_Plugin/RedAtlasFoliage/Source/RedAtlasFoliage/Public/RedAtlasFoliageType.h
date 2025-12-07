// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "RedAtlasFoliageType.generated.h"

/**
 * Configuration for a single static mesh foliage type within a mask layer.
 * Defines mesh, density, scale, rotation, and rendering properties.
 */
USTRUCT(BlueprintType)
struct REDATLASFOLIAGE_API FRedAtlasFoliageType
{
	GENERATED_BODY()

	/** Static mesh to spawn as foliage */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage")
	TObjectPtr<UStaticMesh> Mesh;

	/** DEPRECATED: Use MinimumDistance to control density (closer spacing = higher density) */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use MinimumDistance to control density instead"))
	float BaseDensity_DEPRECATED = 1.0f;

	/** DEPRECATED: Use MinimumDistance to control density (closer spacing = higher density) */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use MinimumDistance to control density instead"))
	float DensityStdDev_DEPRECATED = 0.0f;

	/** DEPRECATED: Use MinimumDistance to control density (closer spacing = higher density) */
	UPROPERTY(meta = (DeprecatedProperty, DeprecationMessage = "Use MinimumDistance to control density instead"))
	float DensityMultiplier_DEPRECATED = 1.0f;

	/** Minimum distance between instances in cm (PRIMARY DENSITY CONTROL - smaller = denser, larger = sparser) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Density", meta = (ClampMin = "1.0", ClampMax = "5000.0", UIMin = "10.0", UIMax = "1000.0"))
	float MinimumDistance = 200.0f;

	/** Random scale variation (uniform scale) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Transform")
	FFloatInterval ScaleRange = FFloatInterval(0.8f, 1.2f);

	/** Random rotation variation in degrees (yaw only) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Transform")
	FFloatInterval RotationRange = FFloatInterval(0.0f, 360.0f);

	/** Whether to align mesh to landscape surface normal */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Transform")
	bool bAlignToSurface = true;

	/** How much to align to surface (0 = no alignment, 1 = full alignment) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Transform", meta = (ClampMin = "0.0", ClampMax = "1.0", EditCondition = "bAlignToSurface"))
	float SurfaceAlignmentStrength = 0.1f;

	/** Local offset from spawn point */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Transform")
	FVector PositionOffset = FVector::ZeroVector;

	/** Random position jitter within grid cell (XY plane) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Transform", meta = (ClampMin = "0.0", ClampMax = "100.0"))
	float PositionJitter = 10.0f;

	/** Distance at which instances are culled (0 = use default) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Rendering", meta = (ClampMin = "0", ClampMax = "100000"))
	int32 CullDistance = 10000;

	/** Whether instances cast shadows */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Rendering")
	bool bCastShadows = true;

	/** Whether to cast static shadows */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Rendering")
	bool bCastStaticShadows = true;

	/** Whether instances affect distance field lighting */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Rendering")
	bool bAffectDistanceFieldLighting = true;

	/** Override materials for this foliage type */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Rendering")
	TArray<TObjectPtr<UMaterialInterface>> OverrideMaterials;

	/** Collision preset for instances */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Collision")
	FName CollisionPresetName = TEXT("NoCollision");

	/** Whether to enable collision for instances */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Collision")
	bool bEnableCollision = false;

	FRedAtlasFoliageType()
	{
	}
};
