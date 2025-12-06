// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasSpeciesData.h"

URedAtlasSpeciesData::URedAtlasSpeciesData()
{
	// Default constructor
}

FRedAtlasFoliageType URedAtlasSpeciesData::ToFoliageType() const
{
	FRedAtlasFoliageType FoliageType;

	// Mesh
	FoliageType.Mesh = Mesh;

	// Density
	FoliageType.BaseDensity = BaseDensity;
	FoliageType.DensityStdDev = DensityStdDev;
	FoliageType.DensityMultiplier = 1.0f; // Can be overridden per-assignment
	FoliageType.MinimumDistance = MinimumDistance;

	// Transform
	FoliageType.ScaleRange = ScaleRange;
	FoliageType.RotationRange = RotationRange;
	FoliageType.bAlignToSurface = bAlignToSurface;
	FoliageType.SurfaceAlignmentStrength = SurfaceAlignmentStrength;
	FoliageType.PositionOffset = PositionOffset;
	FoliageType.PositionJitter = PositionJitter;

	// Rendering
	FoliageType.CullDistance = CullDistance;
	FoliageType.bCastShadows = bCastShadows;
	FoliageType.bCastStaticShadows = bCastStaticShadows;
	FoliageType.bAffectDistanceFieldLighting = bAffectDistanceFieldLighting;
	FoliageType.OverrideMaterials = OverrideMaterials;

	// Collision
	FoliageType.CollisionPresetName = CollisionPresetName;
	FoliageType.bEnableCollision = bEnableCollision;

	return FoliageType;
}

#if WITH_EDITOR
void URedAtlasSpeciesData::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);

	// Auto-set DisplayName from SpeciesName if empty
	if (PropertyChangedEvent.GetPropertyName() == GET_MEMBER_NAME_CHECKED(URedAtlasSpeciesData, SpeciesName))
	{
		if (DisplayName.IsEmpty())
		{
			DisplayName = SpeciesName;
		}
	}

	// Warn if Mesh is cleared
	if (PropertyChangedEvent.GetPropertyName() == GET_MEMBER_NAME_CHECKED(URedAtlasSpeciesData, Mesh))
	{
		if (!Mesh)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Species] Species '%s' has no mesh assigned - foliage will not spawn!"),
				*SpeciesName);
		}
	}
}
#endif
