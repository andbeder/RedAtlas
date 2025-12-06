// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasMaskLayer.h"

URedAtlasMaskLayer::URedAtlasMaskLayer()
{
	LayerName = TEXT("Untitled Layer");
	Priority = 0;
	bEnabled = true;
	IntensityThreshold = 0.0f;
	bPaintLandscapeMaterial = false;
	LandscapeLayerName = NAME_None;
	bBlendMaterial = true;
	BlendRadius = 5;
	DebugColor = FLinearColor::White;
	bShowDebugVisualization = false;
}
