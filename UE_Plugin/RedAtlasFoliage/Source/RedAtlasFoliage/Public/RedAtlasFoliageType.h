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

	/** Base density in instances per 1 square meter (100cm x 100cm area) - mean of Gaussian distribution (e.g., 0.5 = 0.5 instances per m², 2.0 = 2 instances per m²) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Density", meta = (ClampMin = "0.0", ClampMax = "2.0", UIMin = "0.0", UIMax = "2.0"))
	float BaseDensity = 1.0f;

	/** Standard deviation for Gaussian density distribution (0 = no variation, higher = more variation) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Density", meta = (ClampMin = "0.0", ClampMax = "1.0", UIMin = "0.0", UIMax = "1.0"))
	float DensityStdDev = 0.0f;

	/** Multiplier applied to base density, modulated by mask intensity (0-1) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Density", meta = (ClampMin = "0.0", ClampMax = "2.0", UIMin = "0.0", UIMax = "2.0"))
	float DensityMultiplier = 1.0f;

	/** Minimum distance between instances in cm (0 = disabled, use Poisson sampling to prevent overlaps) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Density", meta = (ClampMin = "0.0", ClampMax = "2000.0", UIMin = "0.0", UIMax = "2000.0"))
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
