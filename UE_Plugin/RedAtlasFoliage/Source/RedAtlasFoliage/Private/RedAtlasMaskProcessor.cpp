// Copyright Red Atlas. All Rights Reserved.

#include "RedAtlasMaskProcessor.h"
#include "RedAtlasMaskLayer.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "RenderUtils.h"

URedAtlasMaskProcessor::URedAtlasMaskProcessor()
{
}

float URedAtlasMaskProcessor::SampleMaskIntensity(
	UTexture2D* Mask,
	const FVector2D& WorldPos,
	const FVector& WorldOrigin,
	const FVector& WorldSize,
	int32 ChannelIndex) const
{
	if (!Mask)
	{
		return 0.0f;
	}

	// Convert world position to UV
	FVector WorldPos3D(WorldPos.X, WorldPos.Y, 0.0f);
	FVector2D UV = WorldToMaskUV(WorldPos3D, WorldOrigin, WorldSize);

	return SampleMaskIntensityUV(Mask, UV, ChannelIndex);
}

float URedAtlasMaskProcessor::SampleMaskIntensityUV(UTexture2D* Mask, const FVector2D& UV, int32 ChannelIndex) const
{
	if (!Mask)
	{
		return 0.0f;
	}

	// Get cached pixel data with channel index
	// Note: We need to cache per (texture, channel) pair
	FIntPoint Size;
	const TArray<float>* PixelData = GetOrCachePixelDataWithChannel(Mask, ChannelIndex, Size);

	if (!PixelData || PixelData->Num() == 0)
	{
		return 0.0f;
	}

	// Sample with bilinear filtering
	return SamplePixelBilinear(*PixelData, UV.X, UV.Y, Size.X, Size.Y);
}

URedAtlasMaskLayer* URedAtlasMaskProcessor::GetWinningLayer(
	const TArray<URedAtlasMaskLayer*>& Layers,
	const FVector2D& WorldPos,
	const FVector& WorldOrigin,
	const FVector& WorldSize) const
{
	float OutIntensity;
	return GetWinningLayerWithIntensity(Layers, WorldPos, WorldOrigin, WorldSize, OutIntensity);
}

URedAtlasMaskLayer* URedAtlasMaskProcessor::GetWinningLayerWithIntensity(
	const TArray<URedAtlasMaskLayer*>& Layers,
	const FVector2D& WorldPos,
	const FVector& WorldOrigin,
	const FVector& WorldSize,
	float& OutIntensity) const
{
	// NEW: Additive probability system instead of priority-based override
	// Each layer contributes its intensity to a cumulative probability distribution
	// A random value determines which layer "wins" based on their relative intensities

	TArray<URedAtlasMaskLayer*> ActiveLayers;
	TArray<float> Intensities;
	float TotalIntensity = 0.0f;

	// Sample all layers and collect active ones
	for (URedAtlasMaskLayer* Layer : Layers)
	{
		if (!Layer || !Layer->bEnabled || !Layer->IsMaskTextureValid())
		{
			continue;
		}

		// Sample intensity at this position using layer's channel index
		float Intensity = SampleMaskIntensity(Layer->MaskTexture, WorldPos, WorldOrigin, WorldSize, Layer->ChannelIndex);

		// Check if mask is active at this position (above threshold)
		if (Intensity > Layer->IntensityThreshold)
		{
			ActiveLayers.Add(Layer);
			Intensities.Add(Intensity);
			TotalIntensity += Intensity;
		}
	}

	// If no active layers, return nullptr
	if (ActiveLayers.Num() == 0 || TotalIntensity <= 0.0f)
	{
		OutIntensity = 0.0f;
		return nullptr;
	}

	// If only one active layer, return it
	if (ActiveLayers.Num() == 1)
	{
		OutIntensity = Intensities[0];
		return ActiveLayers[0];
	}

	// Multiple active layers: use random selection weighted by intensity
	// Generate a random value between 0 and TotalIntensity
	// Note: Caller should provide a deterministic seed for consistent results
	float RandomValue = FMath::FRand() * TotalIntensity;

	// Find which layer this random value falls into
	float AccumulatedIntensity = 0.0f;
	for (int32 i = 0; i < ActiveLayers.Num(); ++i)
	{
		AccumulatedIntensity += Intensities[i];
		if (RandomValue <= AccumulatedIntensity)
		{
			OutIntensity = Intensities[i];
			return ActiveLayers[i];
		}
	}

	// Fallback (should not reach here, but just in case)
	OutIntensity = Intensities.Last();
	return ActiveLayers.Last();
}

FVector2D URedAtlasMaskProcessor::WorldToMaskUV(
	const FVector& WorldPos,
	const FVector& WorldOrigin,
	const FVector& WorldSize)
{
	// Normalize world position to 0-1 UV space
	FVector2D UV;
	UV.X = (WorldPos.X - WorldOrigin.X) / WorldSize.X;
	UV.Y = (WorldPos.Y - WorldOrigin.Y) / WorldSize.Y;

	// Clamp to valid range
	UV.X = FMath::Clamp(UV.X, 0.0f, 1.0f);
	UV.Y = FMath::Clamp(UV.Y, 0.0f, 1.0f);

	return UV;
}

FVector URedAtlasMaskProcessor::MaskUVToWorld(
	const FVector2D& UV,
	const FVector& WorldOrigin,
	const FVector& WorldSize)
{
	FVector WorldPos;
	WorldPos.X = WorldOrigin.X + (UV.X * WorldSize.X);
	WorldPos.Y = WorldOrigin.Y + (UV.Y * WorldSize.Y);
	WorldPos.Z = 0.0f;

	return WorldPos;
}

bool URedAtlasMaskProcessor::ReadMaskPixels(
	UTexture2D* Texture,
	TArray<float>& OutPixelData,
	int32& OutWidth,
	int32& OutHeight,
	int32 ChannelIndex) const
{
	if (!Texture)
	{
		return false;
	}

	// Get texture dimensions
	OutWidth = Texture->GetSizeX();
	OutHeight = Texture->GetSizeY();

	if (OutWidth <= 0 || OutHeight <= 0)
	{
		return false;
	}

	// Allocate output array
	int32 PixelCount = OutWidth * OutHeight;
	OutPixelData.SetNumUninitialized(PixelCount);

	// Get platform data
	FTexturePlatformData* PlatformData = Texture->GetPlatformData();
	if (!PlatformData || PlatformData->Mips.Num() == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasMaskProcessor: No platform data for texture %s"), *Texture->GetName());
		return false;
	}

	// Get first mip level (highest resolution)
	FTexture2DMipMap& Mip = PlatformData->Mips[0];

	// Lock the bulk data for reading
	void* RawDataPtr = Mip.BulkData.Lock(LOCK_READ_ONLY);
	const uint8* RawData = static_cast<const uint8*>(RawDataPtr);

	if (!RawData)
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasMaskProcessor: Failed to lock texture data for %s"), *Texture->GetName());
		return false;
	}

	// Determine pixel format
	EPixelFormat PixelFormat = PlatformData->PixelFormat;

	// Read pixel data based on format
	if (PixelFormat == PF_G8) // 8-bit grayscale
	{
		for (int32 i = 0; i < PixelCount; ++i)
		{
			OutPixelData[i] = static_cast<float>(RawData[i]) / 255.0f;
		}
	}
	else if (PixelFormat == PF_G16) // 16-bit grayscale
	{
		const uint16* RawData16 = reinterpret_cast<const uint16*>(RawData);
		for (int32 i = 0; i < PixelCount; ++i)
		{
			OutPixelData[i] = static_cast<float>(RawData16[i]) / 65535.0f;
		}
	}
	else if (PixelFormat == PF_B8G8R8A8) // RGBA with channel selection
	{
		// Auto-detect channel if not specified
		int32 Channel = (ChannelIndex >= 0 && ChannelIndex <= 3) ? ChannelIndex : 0; // Default to R channel

		for (int32 i = 0; i < PixelCount; ++i)
		{
			// BGRA format in memory: B at offset 0, G at 1, R at 2, A at 3
			// Map user channel index (R=0, G=1, B=2, A=3) to memory offsets
			int32 ChannelOffset;
			switch (Channel)
			{
			case 0: ChannelOffset = 2; break; // R
			case 1: ChannelOffset = 1; break; // G
			case 2: ChannelOffset = 0; break; // B
			case 3: ChannelOffset = 3; break; // A
			default: ChannelOffset = 2; break; // Default to R
			}

			uint8 Value = RawData[i * 4 + ChannelOffset];
			OutPixelData[i] = static_cast<float>(Value) / 255.0f;
		}
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("RedAtlasMaskProcessor: Unsupported pixel format %d for texture %s"),
			static_cast<int32>(PixelFormat), *Texture->GetName());
		Mip.BulkData.Unlock();
		return false;
	}

	Mip.BulkData.Unlock();
	return true;
}

float URedAtlasMaskProcessor::SamplePixel(
	const TArray<float>& PixelData,
	int32 X,
	int32 Y,
	int32 Width,
	int32 Height)
{
	// Clamp coordinates
	X = FMath::Clamp(X, 0, Width - 1);
	Y = FMath::Clamp(Y, 0, Height - 1);

	int32 Index = Y * Width + X;
	if (Index >= 0 && Index < PixelData.Num())
	{
		return PixelData[Index];
	}

	return 0.0f;
}

float URedAtlasMaskProcessor::SamplePixelBilinear(
	const TArray<float>& PixelData,
	float U,
	float V,
	int32 Width,
	int32 Height)
{
	// Clamp UV to valid range
	U = FMath::Clamp(U, 0.0f, 1.0f);
	V = FMath::Clamp(V, 0.0f, 1.0f);

	// Convert UV to pixel coordinates
	float X = U * static_cast<float>(Width - 1);
	float Y = V * static_cast<float>(Height - 1);

	// Get integer and fractional parts
	int32 X0 = FMath::FloorToInt(X);
	int32 Y0 = FMath::FloorToInt(Y);
	int32 X1 = FMath::Min(X0 + 1, Width - 1);
	int32 Y1 = FMath::Min(Y0 + 1, Height - 1);

	float FracX = X - static_cast<float>(X0);
	float FracY = Y - static_cast<float>(Y0);

	// Sample four corners
	float V00 = SamplePixel(PixelData, X0, Y0, Width, Height);
	float V10 = SamplePixel(PixelData, X1, Y0, Width, Height);
	float V01 = SamplePixel(PixelData, X0, Y1, Width, Height);
	float V11 = SamplePixel(PixelData, X1, Y1, Width, Height);

	// Bilinear interpolation
	float V0 = FMath::Lerp(V00, V10, FracX);
	float V1 = FMath::Lerp(V01, V11, FracX);
	float Result = FMath::Lerp(V0, V1, FracY);

	return Result;
}

const TArray<float>* URedAtlasMaskProcessor::GetOrCachePixelData(UTexture2D* Texture, FIntPoint& OutSize) const
{
	return GetOrCachePixelDataWithChannel(Texture, -1, OutSize);
}

const TArray<float>* URedAtlasMaskProcessor::GetOrCachePixelDataWithChannel(UTexture2D* Texture, int32 ChannelIndex, FIntPoint& OutSize) const
{
	if (!Texture)
	{
		return nullptr;
	}

	// Create cache key that includes channel index
	// For RGBA textures, we need separate cache entries per channel
	// Use negative index or channel=-1 for grayscale/auto-detect
	uint64 CacheKey = reinterpret_cast<uint64>(Texture);
	if (ChannelIndex >= 0 && ChannelIndex <= 3)
	{
		// Combine texture pointer with channel index in upper bits
		CacheKey |= (static_cast<uint64>(ChannelIndex) << 56);
	}

	// Check cache using fake texture pointer (cache key)
	UTexture2D* FakeCacheTexture = reinterpret_cast<UTexture2D*>(CacheKey);
	const TArray<float>* CachedData = PixelDataCache.Find(FakeCacheTexture);
	if (CachedData)
	{
		const FIntPoint* CachedSize = TextureSizeCache.Find(FakeCacheTexture);
		if (CachedSize)
		{
			OutSize = *CachedSize;
			return CachedData;
		}
	}

	// Read and cache pixel data with channel
	TArray<float> PixelData;
	int32 Width, Height;

	if (ReadMaskPixels(Texture, PixelData, Width, Height, ChannelIndex))
	{
		OutSize = FIntPoint(Width, Height);
		PixelDataCache.Add(FakeCacheTexture, MoveTemp(PixelData));
		TextureSizeCache.Add(FakeCacheTexture, OutSize);

		return PixelDataCache.Find(FakeCacheTexture);
	}

	return nullptr;
}
