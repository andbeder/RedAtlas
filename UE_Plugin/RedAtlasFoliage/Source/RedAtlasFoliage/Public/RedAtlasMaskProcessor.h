// Copyright Red Atlas. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "UObject/NoExportTypes.h"
#include "RedAtlasMaskProcessor.generated.h"

class URedAtlasMaskLayer;
class UTexture2D;

/**
 * Helper class for processing mask textures and determining layer priority.
 * Handles mask sampling, UV conversion, and winner selection.
 */
UCLASS()
class REDATLASFOLIAGE_API URedAtlasMaskProcessor : public UObject
{
	GENERATED_BODY()

public:
	URedAtlasMaskProcessor();

	// ========================================
	// Mask Sampling
	// ========================================

	/**
	 * Sample mask intensity at a world position.
	 * @param Mask - Mask texture to sample
	 * @param WorldPos - World position (2D XY)
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @param ChannelIndex - RGBA channel to read (0=R, 1=G, 2=B, 3=A, -1=Auto-detect)
	 * @return Intensity value 0.0-1.0, or 0.0 if sampling fails
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	float SampleMaskIntensity(
		UTexture2D* Mask,
		const FVector2D& WorldPos,
		const FVector& WorldOrigin,
		const FVector& WorldSize,
		int32 ChannelIndex = -1) const;

	/**
	 * Sample mask intensity using UV coordinates (0-1 range).
	 * @param Mask - Mask texture to sample
	 * @param UV - UV coordinates (0-1)
	 * @param ChannelIndex - RGBA channel to read (0=R, 1=G, 2=B, 3=A, -1=Auto-detect)
	 * @return Intensity value 0.0-1.0
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	float SampleMaskIntensityUV(UTexture2D* Mask, const FVector2D& UV, int32 ChannelIndex = -1) const;

	/**
	 * Sample all RGBA channels at once (for probabilistic species selection).
	 * Returns normalized intensities for all 4 channels (0.0-1.0).
	 * @param Mask - Mask texture to sample
	 * @param WorldPos - World position (2D XY)
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @return FLinearColor with R/G/B/A channel intensities (0.0-1.0), or black if sampling fails
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	FLinearColor SampleMaskRGBA(
		UTexture2D* Mask,
		const FVector2D& WorldPos,
		const FVector& WorldOrigin,
		const FVector& WorldSize) const;

	/**
	 * Get intensity value from a specific channel of FLinearColor.
	 * @param ChannelIntensities - RGBA intensities
	 * @param ChannelIndex - Channel to extract (0=R, 1=G, 2=B, 3=A)
	 * @return Channel intensity 0.0-1.0
	 */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	static float GetChannelValue(const FLinearColor& ChannelIntensities, int32 ChannelIndex);

	/**
	 * Sample a mask layer's intensity at a specific world position.
	 * Convenience method that wraps SampleMaskIntensity with layer's settings.
	 * @param Layer - Mask layer to sample
	 * @param WorldPos - World position (2D XY)
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @return Intensity value 0.0-1.0, or 0.0 if layer invalid
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	float SampleMaskAtPosition(
		URedAtlasMaskLayer* Layer,
		const FVector2D& WorldPos,
		const FVector& WorldOrigin,
		const FVector& WorldSize) const;

	// ========================================
	// Layer Priority Resolution
	// ========================================

	/**
	 * Determine which mask layer wins at a given world position.
	 * Uses inverted hierarchy: higher priority layers override lower ones.
	 * @param Layers - Array of mask layers to check
	 * @param WorldPos - World position (2D XY)
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @return Winning layer, or nullptr if no layer is active
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	URedAtlasMaskLayer* GetWinningLayer(
		const TArray<URedAtlasMaskLayer*>& Layers,
		const FVector2D& WorldPos,
		const FVector& WorldOrigin,
		const FVector& WorldSize) const;

	/**
	 * Get winning layer and its intensity at a position.
	 * @param Layers - Array of mask layers
	 * @param WorldPos - World position (2D XY)
	 * @param WorldOrigin - World origin
	 * @param WorldSize - World size
	 * @param OutIntensity - Output intensity of winning layer
	 * @return Winning layer, or nullptr if none active
	 */
	UFUNCTION(BlueprintCallable, Category = "Red Atlas")
	URedAtlasMaskLayer* GetWinningLayerWithIntensity(
		const TArray<URedAtlasMaskLayer*>& Layers,
		const FVector2D& WorldPos,
		const FVector& WorldOrigin,
		const FVector& WorldSize,
		float& OutIntensity) const;

	// ========================================
	// Coordinate Conversion
	// ========================================

	/**
	 * Convert world position to mask UV coordinates.
	 * @param WorldPos - World position (3D, only X and Y used)
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @return UV coordinates (0-1 range)
	 */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	static FVector2D WorldToMaskUV(
		const FVector& WorldPos,
		const FVector& WorldOrigin,
		const FVector& WorldSize);

	/**
	 * Convert mask UV coordinates to world position.
	 * @param UV - UV coordinates (0-1)
	 * @param WorldOrigin - World origin of mask area
	 * @param WorldSize - World size of mask area
	 * @return World position (Z = 0)
	 */
	UFUNCTION(BlueprintCallable, BlueprintPure, Category = "Red Atlas")
	static FVector MaskUVToWorld(
		const FVector2D& UV,
		const FVector& WorldOrigin,
		const FVector& WorldSize);

	// ========================================
	// Texture Data Access
	// ========================================

	/**
	 * Read raw pixel data from mask texture.
	 * Supports both 8-bit and 16-bit textures, and RGBA with channel selection.
	 * @param Texture - Texture to read
	 * @param OutPixelData - Output array of normalized intensity values (0.0-1.0)
	 * @param OutWidth - Output texture width
	 * @param OutHeight - Output texture height
	 * @param ChannelIndex - RGBA channel to read (0=R, 1=G, 2=B, 3=A, -1=Auto-detect)
	 * @return True if successful
	 */
	bool ReadMaskPixels(
		UTexture2D* Texture,
		TArray<float>& OutPixelData,
		int32& OutWidth,
		int32& OutHeight,
		int32 ChannelIndex = -1) const;

	/**
	 * Sample pixel at specific coordinates (clamped to texture bounds).
	 * @param PixelData - Flat array of pixel intensities
	 * @param X - X coordinate
	 * @param Y - Y coordinate
	 * @param Width - Texture width
	 * @param Height - Texture height
	 * @return Pixel intensity 0.0-1.0
	 */
	static float SamplePixel(
		const TArray<float>& PixelData,
		int32 X,
		int32 Y,
		int32 Width,
		int32 Height);

	/**
	 * Sample with bilinear filtering.
	 * @param PixelData - Flat array of pixel intensities
	 * @param U - U coordinate (0-1)
	 * @param V - V coordinate (0-1)
	 * @param Width - Texture width
	 * @param Height - Texture height
	 * @return Interpolated intensity 0.0-1.0
	 */
	static float SamplePixelBilinear(
		const TArray<float>& PixelData,
		float U,
		float V,
		int32 Width,
		int32 Height);

private:

	/** Cache of texture pixel data for faster sampling */
	mutable TMap<UTexture2D*, TArray<float>> PixelDataCache;

	/** Cache of texture dimensions */
	mutable TMap<UTexture2D*, FIntPoint> TextureSizeCache;

	/** Get or read pixel data from cache (legacy - uses auto-detect) */
	const TArray<float>* GetOrCachePixelData(UTexture2D* Texture, FIntPoint& OutSize) const;

	/** Get or read pixel data from cache with channel index */
	const TArray<float>* GetOrCachePixelDataWithChannel(UTexture2D* Texture, int32 ChannelIndex, FIntPoint& OutSize) const;
};
