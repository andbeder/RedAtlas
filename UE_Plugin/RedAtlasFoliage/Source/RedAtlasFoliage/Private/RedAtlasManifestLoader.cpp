// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasManifestLoader.h"
#include "RedAtlasFoliageComponent.h"
#include "RedAtlasMaskLayer.h"
#include "RedAtlasSpeciesMeshMap.h"
#include "RedAtlasJSONLoader.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/Texture2D.h"

bool URedAtlasManifestLoader::LoadManifest(const FString& FilePath, FRedAtlasFoliageManifest& OutManifest)
{
	// Read file
	FString JSONString;
	if (!FFileHelper::LoadFileToString(JSONString, *FilePath))
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas Manifest] Failed to read file: %s"), *FilePath);
		return false;
	}

	// Parse JSON
	return ParseManifestJSON(JSONString, OutManifest);
}

bool URedAtlasManifestLoader::ParseManifestJSON(const FString& JSONString, FRedAtlasFoliageManifest& OutManifest)
{
	TSharedPtr<FJsonObject> JsonRoot;
	TSharedRef<TJsonReader<>> JsonReader = TJsonReaderFactory<>::Create(JSONString);

	if (!FJsonSerializer::Deserialize(JsonReader, JsonRoot) || !JsonRoot.IsValid())
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas Manifest] Failed to parse JSON"));
		return false;
	}

	// Parse version and project name
	JsonRoot->TryGetStringField(TEXT("version"), OutManifest.Version);
	JsonRoot->TryGetStringField(TEXT("project_name"), OutManifest.ProjectName);

	// Parse layers array
	const TArray<TSharedPtr<FJsonValue>>* LayersArray;
	if (!JsonRoot->TryGetArrayField(TEXT("layers"), LayersArray))
	{
		UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Manifest] No 'layers' array found"));
		return false;
	}

	OutManifest.Layers.Empty();
	for (const TSharedPtr<FJsonValue>& LayerValue : *LayersArray)
	{
		const TSharedPtr<FJsonObject> LayerObj = LayerValue->AsObject();
		if (!LayerObj.IsValid())
		{
			continue;
		}

		FRedAtlasManifestLayer ManifestLayer;
		LayerObj->TryGetStringField(TEXT("name"), ManifestLayer.Name);
		LayerObj->TryGetStringField(TEXT("mask_file"), ManifestLayer.MaskFile);

		// Parse sub_layers array
		const TArray<TSharedPtr<FJsonValue>>* SubLayersArray;
		if (LayerObj->TryGetArrayField(TEXT("sub_layers"), SubLayersArray))
		{
			for (const TSharedPtr<FJsonValue>& SubLayerValue : *SubLayersArray)
			{
				const TSharedPtr<FJsonObject> SubLayerObj = SubLayerValue->AsObject();
				if (!SubLayerObj.IsValid())
				{
					continue;
				}

				FRedAtlasManifestSubLayer SubLayer;
				SubLayerObj->TryGetStringField(TEXT("name"), SubLayer.Name);
				SubLayerObj->TryGetStringField(TEXT("channel"), SubLayer.Channel);

				// Parse species array
				const TArray<TSharedPtr<FJsonValue>>* SpeciesArray;
				if (SubLayerObj->TryGetArrayField(TEXT("species"), SpeciesArray))
				{
					for (const TSharedPtr<FJsonValue>& SpeciesValue : *SpeciesArray)
					{
						const TSharedPtr<FJsonObject> SpeciesObj = SpeciesValue->AsObject();
						if (!SpeciesObj.IsValid())
						{
							continue;
						}

						FRedAtlasManifestSpecies Species;
						SpeciesObj->TryGetStringField(TEXT("name"), Species.Name);
						Species.DensityMultiplier = SpeciesObj->GetNumberField(TEXT("density_multiplier"));
						Species.Weight = SpeciesObj->GetNumberField(TEXT("weight"));

						SubLayer.Species.Add(Species);
					}
				}

				ManifestLayer.SubLayers.Add(SubLayer);
			}
		}

		OutManifest.Layers.Add(ManifestLayer);
	}

	UE_LOG(LogTemp, Log, TEXT("[Red Atlas Manifest] Loaded manifest v%s: %d layers"),
		*OutManifest.Version, OutManifest.Layers.Num());

	return true;
}

int32 URedAtlasManifestLoader::ConfigureComponentFromManifest(
	URedAtlasFoliageComponent* Component,
	const FString& ManifestFilePath,
	URedAtlasSpeciesMeshMap* SpeciesMeshMap,
	const FString& SpeciesLibraryPath)
{
	if (!Component)
	{
		UE_LOG(LogTemp, Error, TEXT("[Red Atlas Manifest] Component is null"));
		return -1;
	}

	// Load manifest
	FRedAtlasFoliageManifest Manifest;
	if (!LoadManifest(ManifestFilePath, Manifest))
	{
		return -1;
	}

	// Clear existing mask layers
	Component->MaskLayers.Empty();

	// Configure component settings
	Component->SpeciesMeshMap = SpeciesMeshMap;
	Component->SpeciesLibraryJSONPath.FilePath = SpeciesLibraryPath;
	Component->bAutoReloadJSONOnRegenerate = true;

	int32 LayerCount = 0;

	// Create mask layers from manifest
	// Note: Array order determines priority (later layers override earlier layers)
	for (const FRedAtlasManifestLayer& ManifestLayer : Manifest.Layers)
	{
		// Look up texture from manual assignments map
		UTexture2D* MaskTexture = nullptr;
		if (TObjectPtr<UTexture2D>* FoundTexture = Component->LayerTextures.Find(ManifestLayer.Name))
		{
			MaskTexture = *FoundTexture;
			UE_LOG(LogTemp, Log, TEXT("[Red Atlas Manifest] Layer '%s' using manually assigned texture: %s"),
				*ManifestLayer.Name, MaskTexture ? *MaskTexture->GetName() : TEXT("null"));
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Manifest] No texture assigned for layer '%s'. Please assign in LayerTextures map."),
				*ManifestLayer.Name);
			// Continue anyway - user can assign texture manually after configuration
		}

		// Create one URedAtlasMaskLayer per sub-layer (each sub-layer reads a different channel)
		for (const FRedAtlasManifestSubLayer& SubLayer : ManifestLayer.SubLayers)
		{
			URedAtlasMaskLayer* NewLayer = CreateMaskLayerFromManifest(
				Component,
				ManifestLayer,
				SubLayer,
				MaskTexture
			);

			if (NewLayer)
			{
				Component->MaskLayers.Add(NewLayer);
				LayerCount++;

				UE_LOG(LogTemp, Log, TEXT("[Red Atlas Manifest] Created layer '%s' (array_index=%d, channel=%s, species=%d, texture=%s)"),
					*NewLayer->LayerName, LayerCount - 1, *SubLayer.Channel, NewLayer->SpeciesAssignments.Num(),
					MaskTexture ? TEXT("assigned") : TEXT("MISSING"));
			}
		}
	}

	UE_LOG(LogTemp, Log, TEXT("[Red Atlas Manifest] Configured component: %d layers created from manifest"), LayerCount);

	return LayerCount;
}

URedAtlasMaskLayer* URedAtlasManifestLoader::CreateMaskLayerFromManifest(
	URedAtlasFoliageComponent* Component,
	const FRedAtlasManifestLayer& ManifestLayer,
	const FRedAtlasManifestSubLayer& SubLayer,
	UTexture2D* MaskTexture)
{
	URedAtlasMaskLayer* NewLayer = NewObject<URedAtlasMaskLayer>(Component, URedAtlasMaskLayer::StaticClass(), NAME_None, RF_Transactional);
	if (!NewLayer)
	{
		return nullptr;
	}

	// Set layer name (Layer_SubLayer format)
	NewLayer->LayerName = FString::Printf(TEXT("%s_%s"), *ManifestLayer.Name, *SubLayer.Name);

	// Set mask texture
	NewLayer->MaskTexture = MaskTexture;

	// Enable layer
	NewLayer->bEnabled = true;

	// Set default blend distance
	NewLayer->BlendDistance = 100.0f;

	// Set RGBA channel index based on manifest channel field
	if (SubLayer.Channel == TEXT("R"))
	{
		NewLayer->ChannelIndex = 0;
	}
	else if (SubLayer.Channel == TEXT("G"))
	{
		NewLayer->ChannelIndex = 1;
	}
	else if (SubLayer.Channel == TEXT("B"))
	{
		NewLayer->ChannelIndex = 2;
	}
	else if (SubLayer.Channel == TEXT("A"))
	{
		NewLayer->ChannelIndex = 3;
	}
	else
	{
		NewLayer->ChannelIndex = -1; // Auto-detect (grayscale)
	}

	UE_LOG(LogTemp, Verbose, TEXT("[Red Atlas Manifest] Layer '%s' using channel %s (index=%d)"),
		*NewLayer->LayerName, *SubLayer.Channel, NewLayer->ChannelIndex);

	// Add species assignments
	for (const FRedAtlasManifestSpecies& ManifestSpecies : SubLayer.Species)
	{
		FRedAtlasSpeciesAssignment Assignment;
		Assignment.SpeciesName = ManifestSpecies.Name;
		// DEPRECATED: Weight removed from FRedAtlasSpeciesAssignment (channel intensity now controls probability)
		// DEPRECATED: DensityMultiplier removed from FRedAtlasSpeciesAssignment (MinimumDistance now controls density)
		Assignment.ChannelIndex = 0; // Default to R channel, can be adjusted manually

		NewLayer->SpeciesAssignments.Add(Assignment);
	}

	return NewLayer;
}

UTexture2D* URedAtlasManifestLoader::FindTextureByName(const FString& TextureName, const FString& SearchPath)
{
	FAssetRegistryModule& AssetRegistryModule = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry");
	IAssetRegistry& AssetRegistry = AssetRegistryModule.Get();

	// Build search filter
	FARFilter Filter;
	Filter.ClassPaths.Add(UTexture2D::StaticClass()->GetClassPathName());

	if (!SearchPath.IsEmpty())
	{
		Filter.PackagePaths.Add(FName(*SearchPath));
		Filter.bRecursivePaths = true;
	}

	TArray<FAssetData> AssetDataList;
	AssetRegistry.GetAssets(Filter, AssetDataList);

	// Search for matching asset name
	for (const FAssetData& AssetData : AssetDataList)
	{
		FString AssetName = AssetData.AssetName.ToString();
		if (AssetName.Contains(TextureName) || TextureName.Contains(AssetName))
		{
			UTexture2D* Texture = Cast<UTexture2D>(AssetData.GetAsset());
			if (Texture)
			{
				UE_LOG(LogTemp, Log, TEXT("[Red Atlas Manifest] Found texture: %s -> %s"),
					*TextureName, *AssetData.GetObjectPathString());
				return Texture;
			}
		}
	}

	UE_LOG(LogTemp, Warning, TEXT("[Red Atlas Manifest] Texture not found: %s"), *TextureName);
	return nullptr;
}
