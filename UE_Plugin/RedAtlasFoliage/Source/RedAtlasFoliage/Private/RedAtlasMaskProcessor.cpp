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

FLinearColor URedAtlasMaskProcessor::SampleMaskRGBA(
	UTexture2D* Mask,
	const FVector2D& WorldPos,
	const FVector& WorldOrigin,
	const FVector& WorldSize) const
{
	if (!Mask)
	{
		return FLinearColor::Black;
	}

	// Convert world position to UV
	FVector WorldPos3D(WorldPos.X, WorldPos.Y, 0.0f);
	FVector2D UV = WorldToMaskUV(WorldPos3D, WorldOrigin, WorldSize);

	// Sample each channel individually
	FLinearColor Result;
	Result.R = SampleMaskIntensityUV(Mask, UV, 0); // Red channel
	Result.G = SampleMaskIntensityUV(Mask, UV, 1); // Green channel
	Result.B = SampleMaskIntensityUV(Mask, UV, 2); // Blue channel
	Result.A = SampleMaskIntensityUV(Mask, UV, 3); // Alpha channel

	return Result;
}

float URedAtlasMaskProcessor::GetChannelValue(const FLinearColor& ChannelIntensities, int32 ChannelIndex)
{
	switch (ChannelIndex)
	{
	case 0: return ChannelIntensities.R;
	case 1: return ChannelIntensities.G;
	case 2: return ChannelIntensities.B;
	case 3: return ChannelIntensities.A;
	default: return 0.0f;
	}
}

float URedAtlasMaskProcessor::SampleMaskAtPosition(
	URedAtlasMaskLayer* Layer,
	const FVector2D& WorldPos,
	const FVector& WorldOrigin,
	const FVector& WorldSize) const
{
	if (!Layer || !Layer->MaskTexture)
	{
		return 0.0f;
	}

	return SampleMaskIntensity(
		Layer->MaskTexture,
		WorldPos,
		WorldOrigin,
		WorldSize,
		Layer->ChannelIndex
	);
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
	// Two-level priority system:
	// 1. TEXTURE PRIORITY: Layers grouped by MaskTexture pointer - later textures override earlier textures
	// 2. SUBCHANNEL SELECTION: Within a texture group, probabilistic selection based on channel intensities
	//
	// Example: Trees texture (RGB), Flowers texture (RGB)
	//   - Trees_R, Trees_G, Trees_B (same texture) = probabilistic selection among tree species
	//   - Flowers_R, Flowers_G, Flowers_B (same texture) = probabilistic selection among flower species
	//   - If both Trees and Flowers active: Trees wins (higher texture priority)
	//   - Within Trees: Oak(R=255), Pine(G=128), Birch(B=64) → Oak most likely, Pine medium, Birch unlikely

	// Build texture groups by iterating through layers and grouping by MaskTexture pointer
	TMap<UTexture2D*, TArray<int32>> TextureGroups; // Texture -> array of layer indices
	TArray<UTexture2D*> TextureOrder; // Preserve array order of first occurrence

	for (int32 i = 0; i < Layers.Num(); ++i)
	{
		URedAtlasMaskLayer* Layer = Layers[i];
		if (!Layer || !Layer->bEnabled || !Layer->IsMaskTextureValid())
		{
			continue;
		}

		UTexture2D* Texture = Layer->MaskTexture;
		if (!TextureGroups.Contains(Texture))
		{
			TextureOrder.Add(Texture); // Track order of first occurrence
		}
		TextureGroups.FindOrAdd(Texture).Add(i);
	}

	// Iterate through texture groups in REVERSE order (later textures have higher priority)
	for (int32 TexIdx = TextureOrder.Num() - 1; TexIdx >= 0; --TexIdx)
	{
		UTexture2D* Texture = TextureOrder[TexIdx];
		const TArray<int32>& LayerIndices = TextureGroups[Texture];

		// Sample all subchannels (RGBA) for this texture and collect active ones
		TArray<URedAtlasMaskLayer*> ActiveSubchannels;
		TArray<float> Intensities;
		float TotalIntensity = 0.0f;

		for (int32 LayerIndex : LayerIndices)
		{
			URedAtlasMaskLayer* Layer = Layers[LayerIndex];
			if (!Layer)
			{
				continue;
			}

			// Sample this subchannel's intensity
			float Intensity = SampleMaskIntensity(Layer->MaskTexture, WorldPos, WorldOrigin, WorldSize, Layer->ChannelIndex);

			if (Intensity > Layer->IntensityThreshold)
			{
				ActiveSubchannels.Add(Layer);
				Intensities.Add(Intensity);
				TotalIntensity += Intensity;
			}
		}

		// If this texture group has no active subchannels, try the next texture
		if (ActiveSubchannels.Num() == 0 || TotalIntensity <= 0.0f)
		{
			continue;
		}

		// Found active texture group - use probabilistic selection among subchannels
		// If only one subchannel active, return it immediately
		if (ActiveSubchannels.Num() == 1)
		{
			OutIntensity = Intensities[0];
			return ActiveSubchannels[0];
		}

		// Multiple active subchannels: weighted random selection based on channel intensities
		// Use FMath::FRand() for random value (caller should seed RNG for determinism)
		float RandomValue = FMath::FRand() * TotalIntensity;

		float AccumulatedIntensity = 0.0f;
		for (int32 i = 0; i < ActiveSubchannels.Num(); ++i)
		{
			AccumulatedIntensity += Intensities[i];
			if (RandomValue <= AccumulatedIntensity)
			{
				OutIntensity = Intensities[i];
				return ActiveSubchannels[i];
			}
		}

		// Fallback (should rarely reach here due to floating point)
		OutIntensity = Intensities.Last();
		return ActiveSubchannels.Last();
	}

	// No active layers found
	OutIntensity = 0.0f;
	return nullptr;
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
