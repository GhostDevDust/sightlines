#include "SLScene.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Sightlines.h"
#include "SLMesh.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/PostProcessComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Components/TextRenderComponent.h"
#include "Components/PointLightComponent.h"
#include "DrawDebugHelpers.h"
#include "Misc/Paths.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static TAutoConsoleVariable<int32> CVarFlip(TEXT("sl.FlipWinding"), 1, TEXT("Flip procedural triangle winding (1 if faces render inside-out)"));
static TAutoConsoleVariable<float> CVarSunLux(TEXT("sl.SunLux"), 6.f, TEXT("Sun illuminance (lux) used when the scene is built"));

namespace
{
	FLinearColor S(uint8 R, uint8 G, uint8 B) { return FLinearColor::FromSRGBColor(FColor(R, G, B)); }
	const FLinearColor Asphalt = S(62, 62, 60), Concrete = S(176, 171, 158), Grass = S(96, 112, 62), Paving = S(150, 146, 136);
	const FLinearColor Brick = S(128, 66, 48), Stone = S(178, 170, 152), RedStone = S(150, 74, 54), WindowDark = S(34, 38, 44);
	const FLinearColor Leaf = S(54, 70, 36), Bark = S(70, 58, 46), Wood = S(146, 118, 84), Water = S(52, 74, 80), Trim = S(196, 186, 166);

	/** A prop's colour: its own (sRGB in the data), or one for its material name. */
	FLinearColor PropColor(const FSLPropDef& P, const FLinearColor& Def)
	{
		if (P.bHasColor) return P.Color;
		if (P.Mat == TEXT("wood")) return Wood;
		if (P.Mat == TEXT("metal")) return S(168, 170, 172);
		if (P.Mat == TEXT("white")) return S(230, 230, 226);
		if (P.Mat == TEXT("black")) return S(32, 32, 34);
		if (P.Mat == TEXT("concrete")) return Concrete;
		if (P.Mat == TEXT("asphalt")) return Asphalt;
		if (P.Mat == TEXT("gravel")) return S(128, 124, 116);
		if (P.Mat == TEXT("brick")) return Brick;
		if (P.Mat == TEXT("glass")) return S(110, 128, 140);
		return Def;
	}

	bool PointInPoly(const TArray<FVector2D>& P, const FVector2D& Q)
	{
		bool In = false;
		for (int32 i = 0, j = P.Num() - 1; i < P.Num(); j = i++)
			if (((P[i].Y > Q.Y) != (P[j].Y > Q.Y)) && (Q.X < (P[j].X - P[i].X) * (Q.Y - P[i].Y) / (P[j].Y - P[i].Y) + P[i].X)) In = !In;
		return In;
	}
	float DistToPolyline2D(const TArray<FVector2D>& L, const FVector2D& Q)
	{
		float Best = TNumericLimits<float>::Max();
		for (int32 i = 0; i + 1 < L.Num(); ++i)
		{
			const FVector2D A = L[i], B = L[i + 1], AB = B - A;
			const float T = FMath::Clamp(FVector2D::DotProduct(Q - A, AB) / FMath::Max(AB.SizeSquared(), 1.f), 0.f, 1.f);
			Best = FMath::Min(Best, FVector2D::Distance(A + AB * T, Q));
		}
		return Best;
	}
	float SegPointDist(const FVector& A, const FVector& B, const FVector& P, float* OutT = nullptr)
	{
		const FVector AB = B - A;
		const float T = FMath::Clamp(FVector::DotProduct(P - A, AB) / FMath::Max(AB.SizeSquared(), 1e-6f), 0.f, 1.f);
		if (OutT) *OutT = T;
		return FVector::Distance(A + AB * T, P);
	}
	/** Ray (segment) vs oriented box in the box's local frame. Returns entry parameter in [0,1] or -1. */
	float SegBox(const FVector& L0, const FVector& L1, const FVector& Half)
	{
		float T0 = 0.f, T1 = 1.f;
		const FVector D = L1 - L0;
		for (int32 a = 0; a < 3; ++a)
		{
			if (FMath::Abs(D[a]) < 1e-6f) { if (FMath::Abs(L0[a]) > Half[a]) return -1.f; continue; }
			float E = (-Half[a] - L0[a]) / D[a], X = (Half[a] - L0[a]) / D[a];
			if (E > X) Swap(E, X);
			T0 = FMath::Max(T0, E); T1 = FMath::Min(T1, X);
			if (T0 > T1) return -1.f;
		}
		return T0;
	}
}

float SLSegSegDistSq(const FVector& P0, const FVector& P1, const FVector& Q0, const FVector& Q1, float& OutS)
{
	const FVector D1 = P1 - P0, D2 = Q1 - Q0, R = P0 - Q0;
	const float A = D1.SizeSquared(), E = D2.SizeSquared(), F = FVector::DotProduct(D2, R);
	float Sv, Tv;
	if (A <= 1e-6f && E <= 1e-6f) { OutS = 0; return R.SizeSquared(); }
	if (A <= 1e-6f) { Sv = 0; Tv = FMath::Clamp(F / E, 0.f, 1.f); }
	else
	{
		const float C = FVector::DotProduct(D1, R);
		if (E <= 1e-6f) { Tv = 0; Sv = FMath::Clamp(-C / A, 0.f, 1.f); }
		else
		{
			const float B = FVector::DotProduct(D1, D2), Den = A * E - B * B;
			Sv = Den != 0.f ? FMath::Clamp((B * F - C * E) / Den, 0.f, 1.f) : 0.f;
			Tv = (B * Sv + F) / E;
			if (Tv < 0.f) { Tv = 0.f; Sv = FMath::Clamp(-C / A, 0.f, 1.f); }
			else if (Tv > 1.f) { Tv = 1.f; Sv = FMath::Clamp((B - C) / A, 0.f, 1.f); }
		}
	}
	OutS = Sv;
	return (P0 + D1 * Sv - (Q0 + D2 * Tv)).SizeSquared();
}

ASLScene::ASLScene()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ASLScene::BeginPlay()
{
	Super::BeginPlay();
}

UProceduralMeshComponent* ASLScene::NewMesh(const FString& Name, bool bCollision)
{
	UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(this, FName(*FString::Printf(TEXT("%s_%d"), *Name.Replace(TEXT(" "), TEXT("_")), Meshes.Num())));
	M->SetupAttachment(RootComponent);
	M->bUseAsyncCooking = true;
	M->RegisterComponent();
	M->SetCollisionEnabled(bCollision ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	M->SetCollisionResponseToAllChannels(ECR_Block);
	M->ComponentTags.Add(FName(*Name));
	Meshes.Add(M);
	return M;
}

UMaterialInstanceDynamic* ASLScene::VCMat(float Roughness)
{
	const FString Key = FString::Printf(TEXT("%.2f"), Roughness);
	if (UMaterialInstanceDynamic** Found = MatCache.Find(Key)) return *Found;
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sightlines/Materials/M_VertexColor.M_VertexColor"));
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
	if (M) M->SetScalarParameterValue(TEXT("Roughness"), Roughness);
	MatCache.Add(Key, M);
	return M;
}

bool ASLScene::LoadCase(const FString& CaseId)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / CaseId / TEXT("case.json");
	bLoaded = Case.Load(Path, LoadError);
	if (!bLoaded) { UE_LOG(LogSightlines, Error, TEXT("case load failed: %s"), *LoadError); return false; }
	FSLMesh::bFlip = CVarFlip.GetValueOnGameThread() != 0;
	BuildTerrain();
	BuildStreets();
	BuildBuildings();
	BuildProps();
	BuildTrees();
	BuildCrowds();
	BuildSky();
	SpawnMotorcade();
	SpawnPeople();
	LoadRifle(Case.RifleModel.IsEmpty() ? FString(TEXT("carcano_c2766")) : Case.RifleModel);
	RoundsLeft = Case.Rounds;
	if (Case.bStage) StartT = Case.TimeStartAt;
	Restart(StartT);
	RunChecks();

	// Self-check: muzzle -> President's back point at each CE 884 frame, ours vs the FBI's
	if (LimoActor)
	{
		double SumSq = 0; int32 N = 0;
		for (const FSLSurveyPt& S : Case.Survey)
		{
			const float FT = Case.TAtFrame(S.Frame);
			const FVector K = TargetBackAt(FT);
			const float Ours = FVector::Distance(K, Case.Muzzle) / 30.48f;
			const float Ang = FMath::RadiansToDegrees(FMath::Atan2(Case.Muzzle.Z - K.Z, FVector::Dist2D(K, Case.Muzzle)));
			UE_LOG(LogSightlines, Log, TEXT("check Z%d: FBI %.1f ft %.2f deg | ours %.1f ft %.2f deg | K off by %.1f cm"),
				S.Frame, S.LosFt, S.AngleDeg, Ours, Ang, FVector::Distance(K, S.K));
			SumSq += FMath::Square(Ours - S.LosFt); ++N;
		}
		UE_LOG(LogSightlines, Log, TEXT("check rms vs CE 884 line-of-sight distances: %.2f ft over %d frames"), N ? FMath::Sqrt(SumSq / N) : 0.0, N);
	}
	return true;
}

bool ASLScene::LoadRifle(const FString& ModelId)
{
	const FString Dir = FPaths::ProjectContentDir() / TEXT("Data") / TEXT("Models");
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *(Dir / ModelId + TEXT(".bin"))) || Bytes.Num() < 12 || FMemory::Memcmp(Bytes.GetData(), "SLM1", 4) != 0)
	{
		UE_LOG(LogSightlines, Warning, TEXT("rifle model %s missing"), *ModelId);
		return false;
	}
	uint32 NV = 0, NI = 0;
	FMemory::Memcpy(&NV, Bytes.GetData() + 4, 4);
	FMemory::Memcpy(&NI, Bytes.GetData() + 8, 4);
	const int64 Need = 12 + int64(NV) * 12 * 2 + int64(NV) * 4 + int64(NI) * 4;
	if (Bytes.Num() < Need) { UE_LOG(LogSightlines, Warning, TEXT("rifle model %s truncated"), *ModelId); return false; }
	const float* Pos = reinterpret_cast<const float*>(Bytes.GetData() + 12);
	const float* Nrm = Pos + NV * 3;
	const uint8* Col = reinterpret_cast<const uint8*>(Nrm + NV * 3);
	const uint32* Idx = reinterpret_cast<const uint32*>(Col + NV * 4);
	FSLMesh M;
	M.V.Reserve(NV); M.N.Reserve(NV); M.C.Reserve(NV); M.UV.Reserve(NV);
	for (uint32 k = 0; k < NV; ++k)
	{
		M.V.Add(FVector(Pos[k * 3], Pos[k * 3 + 1], Pos[k * 3 + 2]));
		M.N.Add(FVector(Nrm[k * 3], Nrm[k * 3 + 1], Nrm[k * 3 + 2]));
		FLinearColor C = FLinearColor::FromSRGBColor(FColor(Col[k * 4], Col[k * 4 + 1], Col[k * 4 + 2]));
		C.A = Col[k * 4 + 3] / 255.f;                      // metallic
		M.C.Add(C);
		M.UV.Add(FVector2D(Pos[k * 3], Pos[k * 3 + 2]) * 0.05f);
	}
	for (uint32 t = 0; t + 2 < NI; t += 3)
		M.Tri(Idx[t], Idx[t + 1], Idx[t + 2], M.N[Idx[t]] + M.N[Idx[t + 1]] + M.N[Idx[t + 2]]);
	RifleMesh = NewMesh(TEXT("rifle"), false);
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sightlines/Materials/M_VCMetal.M_VCMetal"));
	if (!Base) Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sightlines/Materials/M_VertexColor.M_VertexColor"));
	M.Commit(RifleMesh, 0, Base, false);
	RifleMesh->SetCastShadow(true);

	// sight key points
	FString Text;
	if (FFileHelper::LoadFileToString(Text, *(Dir / ModelId + TEXT(".json"))))
	{
		TSharedPtr<FJsonObject> Root;
		if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root.IsValid())
		{
			const TSharedPtr<FJsonObject>* K = nullptr;
			if (Root->TryGetObjectField(TEXT("keys"), K))
			{
				auto V3 = [&](const TCHAR* Name, FVector& Out)
				{
					const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
					if ((*K)->TryGetArrayField(Name, A) && A->Num() >= 3) Out = FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
				};
				V3(TEXT("eye_iron"), Rifle.EyeIron); V3(TEXT("eye_scope"), Rifle.EyeScope); V3(TEXT("scope_camera"), Rifle.ScopeCam);
				V3(TEXT("front_tip"), Rifle.FrontTip); V3(TEXT("rear_notch"), Rifle.RearNotch);
				V3(TEXT("eye_dot"), Rifle.EyeDot); V3(TEXT("dot_center"), Rifle.DotCenter);
			}
		}
	}
	Rifle.bLoaded = true;
	UE_LOG(LogSightlines, Log, TEXT("rifle %s: %u verts, %u tris; iron eye %s"), *ModelId, NV, NI / 3, *Rifle.EyeIron.ToString());
	return true;
}

void ASLScene::SetRifleTransform(const FTransform& X)
{
	if (RifleMesh) RifleMesh->SetWorldTransform(X);
}

void ASLScene::BuildTerrain()
{
	FSLMesh M;
	const int32 NX = Case.NX, NY = Case.NY;
	const float C = Case.TerrCell;
	auto Z = [&](int32 i, int32 j) { i = FMath::Clamp(i, 0, NX - 1); j = FMath::Clamp(j, 0, NY - 1); return Case.TerrZ[j * NX + i]; };
	for (int32 j = 0; j < NY; ++j)
		for (int32 i = 0; i < NX; ++i)
		{
			const FVector P(Case.TerrOrigin.X + i * C, Case.TerrOrigin.Y - j * C, Z(i, j));
			const float DX = (Z(i + 1, j) - Z(i - 1, j)) / (2 * C);
			const float DY = -(Z(i, j + 1) - Z(i, j - 1)) / (2 * C);
			const FVector Nr = FVector(-DX, -DY, 1.f).GetSafeNormal();
			bool bGrass = false;
			for (const TArray<FVector2D>& G : Case.Grass) if (PointInPoly(G, FVector2D(P))) { bGrass = true; break; }
			M.Add(P, Nr, bGrass ? Grass : Paving);
		}
	for (int32 j = 0; j + 1 < NY; ++j)
		for (int32 i = 0; i + 1 < NX; ++i)
		{
			const int32 a = j * NX + i, b = a + 1, c = a + NX + 1, d = a + NX;
			M.Tri(a, b, c, FVector::UpVector);
			M.Tri(a, c, d, FVector::UpVector);
		}
	// far ground so the horizon isn't empty beyond the surveyed area
	const float ZFar = Case.TerrZ.Num() ? FMath::Min(Case.TerrZ[0], Case.TerrZ.Last()) - 40.f : 0.f;
	const float R = 400000.f;
	M.Quad(FVector(-R, -R, ZFar), FVector(R, -R, ZFar), FVector(R, R, ZFar), FVector(-R, R, ZFar), FVector::UpVector, S(84, 88, 70));
	M.Commit(NewMesh(TEXT("ground"), false), 0, VCMat(0.92f), false);
}

void ASLScene::BuildStreets()
{
	FSLMesh M;
	for (const FSLStreetDef& St : Case.Streets)
	{
		// resample the centreline every ~1.5 m
		TArray<FVector2D> P;
		for (int32 i = 0; i + 1 < St.Pts.Num(); ++i)
		{
			const FVector2D A = St.Pts[i], B = St.Pts[i + 1];
			const int32 Steps = FMath::Max(1, FMath::CeilToInt(FVector2D::Distance(A, B) / 150.f));
			for (int32 s = 0; s < Steps; ++s) P.Add(FMath::Lerp(A, B, float(s) / Steps));
		}
		if (St.Pts.Num()) P.Add(St.Pts.Last());
		if (P.Num() < 2) continue;
		const float HW = St.WidthCm * 0.5f;
		for (int32 i = 0; i + 1 < P.Num(); ++i)
		{
			auto Dir = [&](int32 k) { const int32 a = FMath::Max(0, k - 1), b = FMath::Min(P.Num() - 1, k + 1); return (P[b] - P[a]).GetSafeNormal(); };
			const FVector2D D0 = Dir(i), D1 = Dir(i + 1);
			const FVector2D R0(-D0.Y, D0.X), R1(-D1.Y, D1.X);       // right of travel (Unreal: X east, Y south)
			auto G = [&](const FVector2D& Q, float Up) { return FVector(Q.X, Q.Y, Case.GroundZ(Q.X, Q.Y) + Up); };
			M.Quad(G(P[i] - R0 * HW, 4), G(P[i + 1] - R1 * HW, 4), G(P[i + 1] + R1 * HW, 4), G(P[i] + R0 * HW, 4), FVector::UpVector, Asphalt);
			for (int32 Side = -1; Side <= 1; Side += 2)
			{
				const float Walk = Side < 0 ? St.WalkLeftCm : St.WalkRightCm;
				const FVector2D N0 = R0 * float(Side), N1 = R1 * float(Side);
				const float Outer = Walk > 0.f ? HW + Walk : HW + 22.f;
				const FLinearColor Col = Concrete;
				M.Quad(G(P[i] + N0 * HW, 15), G(P[i + 1] + N1 * HW, 15), G(P[i + 1] + N1 * Outer, 15), G(P[i] + N0 * Outer, 15), FVector::UpVector, Col);
				// curb face
				const FVector CurbN = FVector(-N0.X, -N0.Y, 0.f);
				M.Quad(G(P[i] + N0 * HW, 2), G(P[i + 1] + N1 * HW, 2), G(P[i + 1] + N1 * HW, 15), G(P[i] + N0 * HW, 15), CurbN, Col);
			}
		}
	}
	M.Commit(NewMesh(TEXT("street"), false), 0, VCMat(0.88f), false);
}

void ASLScene::BuildBuildings()
{
	for (const FSLBuildingDef& B : Case.Buildings)
	{
		if (B.Key == TEXT("tsbd")) { BuildDepository(B); continue; }
		FLinearColor Wall = B.Mat == TEXT("brick") ? Brick : (B.Mat == TEXT("redstone") ? RedStone : Stone);
		if (B.Mat == TEXT("metal")) Wall = S(196, 194, 186);
		if (B.bHasWallCol) Wall = B.WallCol;
		if (B.RoofFaces.Num())
		{
			// a sloped roof fitted to the lidar: walls up to the roof edge at each corner, then the roof planes
			FSLMesh M;
			const TArray<FVector2D>& F = B.Footprint;
			const float Sgn = FSLMesh::SignedArea(F) > 0.f ? 1.f : -1.f;
			const FLinearColor RoofC = B.bHasRoofCol ? B.RoofCol : S(120, 122, 120);
			for (int32 i = 0; i < F.Num(); ++i)
			{
				const int32 j = (i + 1) % F.Num();
				const FVector2D a = F[i], b = F[j];
				if (FVector2D::Distance(a, b) < 1.f) continue;
				const float Ta = B.TopsCm.IsValidIndex(i) ? B.TopsCm[i] : B.RoofCm, Tb = B.TopsCm.IsValidIndex(j) ? B.TopsCm[j] : B.RoofCm;
				const FVector2D d = (b - a).GetSafeNormal();
				const FVector Out(d.Y * Sgn, -d.X * Sgn, 0.f);
				M.Quad(FVector(a, B.BaseCm - 60.f), FVector(b, B.BaseCm - 60.f), FVector(b, Tb), FVector(a, Ta), Out, Wall);
			}
			for (const TArray<FVector>& Face : B.RoofFaces)
			{
				if (Face.Num() < 3) continue;
				FVector Nr = FVector::ZeroVector;                                  // Newell's normal
				for (int32 i = 0; i < Face.Num(); ++i)
				{
					const FVector& Pa = Face[i]; const FVector& Pb = Face[(i + 1) % Face.Num()];
					Nr += FVector((Pa.Y - Pb.Y) * (Pa.Z + Pb.Z), (Pa.Z - Pb.Z) * (Pa.X + Pb.X), (Pa.X - Pb.X) * (Pa.Y + Pb.Y));
				}
				Nr = Nr.GetSafeNormal();
				if (Nr.Z < 0.f) Nr = -Nr;
				TArray<FVector2D> P2;
				for (const FVector& P : Face) P2.Add(FVector2D(P));
				TArray<int32> Tris;
				if (!FSLMesh::Triangulate(P2, Tris)) continue;
				TArray<int32> Idx;
				for (const FVector& P : Face) Idx.Add(M.Add(P, Nr, RoofC));
				for (int32 t = 0; t + 2 < Tris.Num(); t += 3) M.Tri(Idx[Tris[t]], Idx[Tris[t + 1]], Idx[Tris[t + 2]], Nr);
			}
			UProceduralMeshComponent* PM = NewMesh(B.Name, true);
			M.Commit(PM, 0, VCMat(0.8f), true);
			continue;
		}
		FSLMesh M;
		M.Prism(B.Footprint, B.BaseCm - 60.f, B.ParapetCm, Wall, true, B.RoofCm, B.bHasRoofCol ? B.RoofCol : S(92, 90, 86));
		// parapet inner faces
		TArray<FVector2D> In = FSLMesh::Clean(B.Footprint);
		FVector2D Ctr(0, 0); for (const FVector2D& p : In) Ctr += p; Ctr /= FMath::Max(1, In.Num());
		const float Sgn = FSLMesh::SignedArea(In) > 0.f ? 1.f : -1.f;
		for (int32 i = 0; i < In.Num(); ++i)
		{
			const FVector2D a = In[i], b = In[(i + 1) % In.Num()];
			const FVector2D d = (b - a).GetSafeNormal();
			const FVector2D Out(d.Y * Sgn, -d.X * Sgn);
			const FVector2D a2 = a - Out * 30.f, b2 = b - Out * 30.f;
			M.Quad(FVector(b2, B.RoofCm), FVector(a2, B.RoofCm), FVector(a2, B.ParapetCm), FVector(b2, B.ParapetCm), FVector(-Out.X, -Out.Y, 0), Wall);
			M.Quad(FVector(a, B.ParapetCm), FVector(b, B.ParapetCm), FVector(b2, B.ParapetCm), FVector(a2, B.ParapetCm), FVector::UpVector, Trim);
			// window rows
			const float L = FVector2D::Distance(a, b);
			if (L < 400.f || !B.bWindows) continue;
			const FVector On(Out.X, Out.Y, 0.f);
			const int32 Cols = FMath::FloorToInt((L - 150.f) / 300.f);
			for (float Zf = B.BaseCm + 480.f; Zf + 170.f < B.RoofCm - 120.f; Zf += 380.f)
				for (int32 c = 0; c < Cols; ++c)
				{
					const float Ax = (L - (Cols - 1) * 300.f) * 0.5f + c * 300.f;
					const FVector2D Q = a + d * Ax + Out * 2.f;
					const FVector2D H = d * 55.f;
					M.Quad(FVector(Q - H, Zf), FVector(Q + H, Zf), FVector(Q + H, Zf + 170.f), FVector(Q - H, Zf + 170.f), On, WindowDark);
				}
		}
		M.Commit(NewMesh(B.Name, true), 0, VCMat(0.85f), true);
	}
}

void ASLScene::BuildDepository(const FSLBuildingDef& B)
{
	// Rectangle from the SE corner: U runs west along the Elm (south) face, -N runs north along the Houston (east) face.
	const FVector2D SE = Case.TsSE, U = Case.TsU.GetSafeNormal(), N = Case.TsN.GetSafeNormal();
	float LS = 2960.f, LE = 3020.f;
	{
		// face lengths from the footprint extents along U and -N
		float MaxU = 0, MaxN = 0;
		for (const FVector2D& p : B.Footprint)
		{
			MaxU = FMath::Max(MaxU, FVector2D::DotProduct(p - SE, U));
			MaxN = FMath::Max(MaxN, FVector2D::DotProduct(p - SE, -N));
		}
		if (MaxU > 2000.f) LS = MaxU;
		if (MaxN > 2000.f) LE = MaxN;
		if (Case.TsLenS > 2000.f) LS = Case.TsLenS;     // same bay grid the data builder used for the window
		if (Case.TsLenE > 2000.f) LE = Case.TsLenE;
	}
	const TArray<float>& Fl = Case.TsFloors;
	if (Fl.Num() < 7) return;
	const float Base = B.BaseCm - 60.f, Roof = B.RoofCm, Top = B.ParapetCm;
	const float F6 = Fl[5], F7 = Fl[6];
	auto At = [&](float Along, float Out) { return SE + U * Along + N * Out; };        // Out > 0 = outside (south)
	auto V3 = [](const FVector2D& P, float Z) { return FVector(P.X, P.Y, Z); };
	const FVector NS(N.X, N.Y, 0.f);   // south face outward normal
	const FVector NE(U.X * -1.f, U.Y * -1.f, 0.f);  // east face outward normal (-U)
	FSLMesh M;

	// --- the four outer faces; the south face is cut around the sniper's window
	const float A0 = Case.TsSniperAlong - Case.TsWinW * 0.5f, A1 = Case.TsSniperAlong + Case.TsWinW * 0.5f;
	const float Z0 = F6 + Case.TsSill, Z1 = F6 + Case.TsSill + Case.TsSashOpen;
	const float ZW = Z0 + Case.TsWinH;            // top of the sniper's window: two 40.75-in sashes
	auto SouthQuad = [&](float a0, float a1, float z0, float z1) { M.Quad(V3(At(a0, 0), z0), V3(At(a1, 0), z0), V3(At(a1, 0), z1), V3(At(a0, 0), z1), NS, Brick); };
	SouthQuad(0, A0, Base, Top); SouthQuad(A1, LS, Base, Top); SouthQuad(A0, A1, Base, Z0); SouthQuad(A0, A1, ZW, Top);
	// east face (SE -> NE), west face (SW -> NW), north face (NW -> NE)
	const FVector2D SW = At(LS, 0), NEc = SE - N * LE, NW = SW - N * LE;
	M.Quad(V3(NEc, Base), V3(SE, Base), V3(SE, Top), V3(NEc, Top), NE, Brick);
	M.Quad(V3(SW, Base), V3(NW, Base), V3(NW, Top), V3(SW, Top), -NE, Brick);
	M.Quad(V3(NW, Base), V3(NEc, Base), V3(NEc, Top), V3(NW, Top), -NS, Brick);
	// roof and parapet
	TArray<FVector2D> RoofPoly = {SE, SW, NW, NEc};
	M.Polygon(RoofPoly, Roof, true, S(96, 92, 86));
	const float Ins = 30.f;
	TArray<FVector2D> In = {At(Ins, -Ins), At(LS - Ins, -Ins), SW - N * (LE - Ins) + U * 0.f - U * Ins, SE - N * (LE - Ins) + U * Ins};
	for (int32 i = 0; i < 4; ++i)
	{
		const FVector2D a = In[i], b = In[(i + 1) % 4];
		const FVector2D Mid = (a + b) * 0.5f, Ctr = (In[0] + In[2]) * 0.5f;
		const FVector2D Inw = (Ctr - Mid).GetSafeNormal();
		M.Quad(V3(a, Roof), V3(b, Roof), V3(b, Top), V3(a, Top), FVector(Inw.X, Inw.Y, 0), Brick);
	}
	// cornice band at the roof line and a belt course under the 7th floor windows
	auto Band = [&](float z0, float z1, float Out, const FLinearColor& Col)
	{
		const FVector2D c0 = At(-Out, Out), c1 = At(LS + Out, Out), c2 = SW + U * Out - N * (LE + Out), c3 = SE - U * Out - N * (LE + Out);
		TArray<FVector2D> R = {c0, c1, c2, c3};
		M.Prism(R, z0, z1, Col, true, z1, Col);
	};
	Band(Roof - 70.f, Roof - 20.f, 22.f, Trim);
	Band(F7 - 25.f, F7 - 5.f, 8.f, Trim);

	// --- windows: 7 bays per face; two sash windows per bay on floors 2-7, wide openings on the ground floor
	struct FFace { FVector2D Origin, Dir, Out; float Len; bool bSouth; };
	const FFace Faces[] = {
		{SE, U, N, LS, true}, {SW, -N, U, LE, false}, {NW, -U, -N, LS, false}, {NEc, N, -U, LE, false} };
	const float Bay = (Faces[0].Len) / 7.f;
	for (const FFace& F : Faces)
	{
		const float BayF = F.Len / 7.f;
		const FVector On(F.Out.X, F.Out.Y, 0.f);
		for (int32 b = 0; b < 7; ++b)
		{
			const float Ctr = (b + 0.5f) * BayF;
			// ground floor: one wide opening per bay
			{
				const FVector2D Q = F.Origin + F.Dir * Ctr + F.Out * 2.f, H = F.Dir * (BayF * 0.33f);
				M.Quad(V3(Q - H, Fl[0] + 40.f), V3(Q + H, Fl[0] + 40.f), V3(Q + H, Fl[0] + 340.f), V3(Q - H, Fl[0] + 340.f), On, WindowDark);
			}
			for (int32 f = 1; f < 7; ++f)
			{
				for (int32 w = -1; w <= 1; w += 2)
				{
					const float Al = Ctr + w * (Case.TsWinW * 0.5f + Case.TsMullion * 0.5f);
					const float Zs = Fl[f] + Case.TsSill, Zt = Zs + (f == 6 ? Case.TsWinH * 0.8f : Case.TsWinH);
					const FVector2D Q = F.Origin + F.Dir * Al + F.Out * 2.f, H = F.Dir * (Case.TsWinW * 0.5f);
					const bool bSniper = F.bSouth && f == 5 && FMath::Abs(Al - Case.TsSniperAlong) < 5.f;
					if (bSniper)
					{
						// lower sash raised 16 in. Above the opening is glass: dark from outside, see-through from inside
						// (one-sided), so the shooter sees out through it; only the sash frames are solid.
						const FVector2D G = F.Origin + F.Dir * Al;
						const FVector2D Lo = G - F.Out * 8.f, Up = G - F.Out * 4.f;        // inner and outer sash tracks
						const FVector2D Hs2 = F.Dir * (Case.TsWinW * 0.5f - 2.5f);
						const float SashH = Case.TsWinH * 0.5f;
						M.Quad(V3(Lo - H, Z1 + 7.f), V3(Lo + H, Z1 + 7.f), V3(Lo + H, Zt), V3(Lo - H, Zt), On, S(60, 70, 78));
						const FLinearColor Frame = S(210, 205, 190);
						M.Beam(V3(Lo - H, Z1 + 3.5f), V3(Lo + H, Z1 + 3.5f), 2.5f, 3.5f, Frame);                    // lower sash bottom rail
						M.Beam(V3(Lo - H, Z1 + SashH - 2.f), V3(Lo + H, Z1 + SashH - 2.f), 2.5f, 2.f, Frame);       // its meeting rail
						M.Beam(V3(Up - H, Zs + SashH + 2.f), V3(Up + H, Zs + SashH + 2.f), 2.5f, 2.f, Frame);       // upper sash meeting rail
						M.Beam(V3(Up - H, Zt - 2.5f), V3(Up + H, Zt - 2.5f), 2.5f, 2.5f, Frame);                     // upper sash top rail
						for (float sd : {-1.f, 1.f})
						{
							M.Beam(V3(Lo + Hs2 * sd, Z1), V3(Lo + Hs2 * sd, Z1 + SashH), 2.5f, 2.5f, Frame);          // stiles
							M.Beam(V3(Up + Hs2 * sd, Zs + SashH), V3(Up + Hs2 * sd, Zt), 2.5f, 2.5f, Frame);
						}
						continue;
					}
					M.Quad(V3(Q - H, Zs), V3(Q + H, Zs), V3(Q + H, Zt), V3(Q - H, Zt), On, WindowDark);
					// meeting rail of the sashes
					M.Beam(V3(Q - H + F.Out * 1.f, (Zs + Zt) * 0.5f), V3(Q + H + F.Out * 1.f, (Zs + Zt) * 0.5f), 1.5f, 2.f, S(200, 196, 184));
				}
			}
		}
	}

	// --- the sixth floor inside: closed inner walls (the sniper's window cut out), floor, ceiling, and the other
	// windows as daylight-lit glass seen from inside
	const float Wt = Case.TsWall;
	const FLinearColor InWall = S(200, 194, 180), Reveal = S(150, 140, 125), DayGlass = S(196, 212, 222);
	auto InnerQuad = [&](float a0, float a1, float z0, float z1) { M.Quad(V3(At(a1, -Wt), z0), V3(At(a0, -Wt), z0), V3(At(a0, -Wt), z1), V3(At(a1, -Wt), z1), -NS, InWall); };
	InnerQuad(Wt, A0, F6, F7); InnerQuad(A1, LS - Wt, F6, F7); InnerQuad(A0, A1, F6, Z0); InnerQuad(A0, A1, ZW, F7);
	// reveal (sill, head, jambs) through the wall, the full height of the window
	M.Quad(V3(At(A0, 0), Z0), V3(At(A1, 0), Z0), V3(At(A1, -Wt), Z0), V3(At(A0, -Wt), Z0), FVector::UpVector, Reveal);
	M.Quad(V3(At(A1, 0), ZW), V3(At(A0, 0), ZW), V3(At(A0, -Wt), ZW), V3(At(A1, -Wt), ZW), FVector::DownVector, Reveal);
	M.Quad(V3(At(A0, -Wt), Z0), V3(At(A0, 0), Z0), V3(At(A0, 0), ZW), V3(At(A0, -Wt), ZW), FVector(U.X, U.Y, 0), Reveal);
	M.Quad(V3(At(A1, 0), Z0), V3(At(A1, -Wt), Z0), V3(At(A1, -Wt), ZW), V3(At(A1, 0), ZW), -FVector(U.X, U.Y, 0), Reveal);
	// inner rectangle corners (inside faces of the four walls)
	const FVector2D iSE = At(Wt, -Wt), iSW = At(LS - Wt, -Wt), iNW = SW - N * (LE - Wt) - U * Wt, iNE = SE - N * (LE - Wt) + U * Wt;
	auto Wall = [&](const FVector2D& P0, const FVector2D& P1, const FVector& Nin)
	{
		M.Quad(V3(P0, F6), V3(P1, F6), V3(P1, F7), V3(P0, F7), Nin, InWall);
	};
	Wall(iSW, iNW, -FVector(U.X, U.Y, 0));                   // west wall, facing east (U points west)
	Wall(iNW, iNE, NS);                                       // north wall, facing south
	Wall(iNE, iSE, FVector(U.X, U.Y, 0));                     // east wall, facing west
	TArray<FVector2D> FloorPoly = {iSE, iSW, iNW, iNE};
	M.Polygon(FloorPoly, F6, true, S(120, 96, 70));
	M.Polygon(FloorPoly, F7 - 30.f, false, S(205, 200, 188));
	// daylight glass on the inside of every other 6th-floor window
	for (const FFace& F : Faces)
	{
		const float BayF = F.Len / 7.f;
		const FVector In3(-F.Out.X, -F.Out.Y, 0.f);
		for (int32 bIdx = 0; bIdx < 7; ++bIdx)
			for (int32 w = -1; w <= 1; w += 2)
			{
				const float Al = (bIdx + 0.5f) * BayF + w * (Case.TsWinW * 0.5f + Case.TsMullion * 0.5f);
				if (F.bSouth && FMath::Abs(Al - Case.TsSniperAlong) < 5.f) continue;
				const FVector2D Q = F.Origin + F.Dir * Al - F.Out * (Wt + 1.f), H = F.Dir * (Case.TsWinW * 0.5f);
				const float Zs = F6 + Case.TsSill, Zt = Zs + Case.TsWinH * 0.8f;
				M.Quad(V3(Q + H, Zs), V3(Q - H, Zs), V3(Q - H, Zt), V3(Q + H, Zt), In3, DayGlass);
			}
	}
	// cartons: the rifle rest under the barrel, a seat behind it, and the stacked walls of the nest
	const FLinearColor Carton = S(170, 138, 96);
	const FQuat BoxRot = FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(U.Y, U.X)), 0).Quaternion();
	auto CartonAt = [&](float Along, float In2, float ZBottom, float H, float WA = 46.f, float WN = 33.f)
	{
		const FVector2D C = At(Along, -In2);
		M.Box(FVector(C.X, C.Y, ZBottom + H * 0.5f), FVector(WA * 0.5f, WN * 0.5f, H * 0.5f), BoxRot, Carton);
	};
	const float RestTop = F6 + Case.TsSill + Case.TsSashOpen * 0.6f - 8.f;     // under the rifle (it pivots in the opening)
	CartonAt(Case.TsSniperAlong, Wt + 18.f, F6, (RestTop - F6) * 0.5f);
	CartonAt(Case.TsSniperAlong, Wt + 18.f, F6 + (RestTop - F6) * 0.5f, (RestTop - F6) * 0.5f, 40.f, 30.f);
	CartonAt(Case.TsSniperAlong + 25.f, Wt + 95.f, F6, 42.f, 46.f, 46.f);
	for (int32 k = 0; k < 6; ++k)
	{
		CartonAt(60.f + k * 50.f, Wt + 260.f, F6, 140.f, 48.f, 36.f);
		CartonAt(60.f + k * 50.f, Wt + 300.f, F6, 140.f, 48.f, 36.f);
	}
	for (int32 k = 0; k < 4; ++k) CartonAt(Bay * 1.45f, Wt + 60.f + k * 50.f, F6, 140.f, 36.f, 48.f);
	M.Commit(NewMesh(TEXT("Texas School Book Depository"), true), 0, VCMat(0.85f), true);
	{
		const FVector2D LP = At(Bay * 0.9f, -Wt - 180.f);
		UPointLightComponent* Fill = NewObject<UPointLightComponent>(this);
		Fill->SetupAttachment(RootComponent);
		Fill->RegisterComponent();
		Fill->SetWorldLocation(FVector(LP.X, LP.Y, F6 + 210.f));
		Fill->SetIntensityUnits(ELightUnits::Candelas);
		Fill->SetIntensity(1.6f);
		Fill->SetAttenuationRadius(900.f);
		Fill->SetCastShadows(false);
		// daylight coming in through the open sniper's window (there is no bounce light on this card)
		const FVector2D WP = At(Case.TsSniperAlong, -Wt - 55.f);
		UPointLightComponent* Day = NewObject<UPointLightComponent>(this);
		Day->SetupAttachment(RootComponent);
		Day->RegisterComponent();
		Day->SetWorldLocation(FVector(WP.X, WP.Y, Z1 + 35.f));
		Day->SetIntensityUnits(ELightUnits::Candelas);
		Day->SetIntensity(5.f);
		Day->SetAttenuationRadius(320.f);
		Day->SetSourceRadius(35.f);
		Day->SetLightColor(FLinearColor(0.92f, 0.95f, 1.f));
		Day->SetCastShadows(false);
	}

	// the Hertz sign on the roof (time/temperature display, 1963)
	{
		FSLMesh H;
		const FVector2D C = At(LS * 0.62f, -560.f);
		const FQuat SR = FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(U.Y, U.X)), 0).Quaternion();
		H.Box(FVector(C.X, C.Y, Roof + 420.f), FVector(560.f, 12.f, 150.f), SR, S(24, 24, 24));
		for (float a : {-480.f, 0.f, 480.f})
		{
			const FVector2D L = C + U * a;
			H.Beam(FVector(L.X, L.Y, Roof), FVector(L.X, L.Y, Roof + 280.f), 8.f, 8.f, S(60, 60, 60));
		}
		H.Commit(NewMesh(TEXT("Hertz sign"), true), 0, VCMat(0.6f), true);
		UTextRenderComponent* Txt = NewObject<UTextRenderComponent>(this);
		Txt->SetupAttachment(RootComponent);
		Txt->RegisterComponent();
		Txt->SetText(FText::FromString(TEXT("Hertz")));
		Txt->SetTextRenderColor(FColor(255, 214, 0));
		Txt->SetWorldSize(190.f);
		Txt->SetHorizontalAlignment(EHTA_Center);
		Txt->SetVerticalAlignment(EVRTA_TextCenter);
		const FVector2D TP = C + N * 14.f;
		Txt->SetWorldLocation(FVector(TP.X, TP.Y, Roof + 420.f));
		Txt->SetWorldRotation(FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(N.Y, N.X)), 0));
	}
}

void ASLScene::BuildProps()
{
	for (const FSLPropDef& P : Case.Props)
	{
		FSLMesh M;
		bool bCol = true;
		if (P.Kind == TEXT("extrude"))
		{
			const FLinearColor Col = P.Mat == TEXT("granite") ? S(150, 140, 134) : S(206, 200, 184);
			M.Prism(P.Footprint, P.BaseCm - 40.f, P.TopCm, Col, true, P.TopCm, Col);
		}
		else if (P.Kind == TEXT("pool"))
		{
			M.Prism(P.Footprint, P.BaseCm - 30.f, P.TopCm, S(196, 190, 176), false, 0, Concrete);
			M.Polygon(P.Footprint, P.TopCm - 12.f, true, Water);
		}
		else if (P.Kind == TEXT("fence"))
		{
			M.Fence(P.Pts, P.HCm, 8.f, Wood);
		}
		else if (P.Kind == TEXT("bridge"))
		{
			const float HW = P.WidthCm * 0.5f;
			for (int32 i = 0; i + 1 < P.Pts.Num(); ++i)
			{
				FVector A = P.Pts[i], B = P.Pts[i + 1];
				A.Z = B.Z = (P.DeckTopCm + P.DeckBottomCm) * 0.5f;
				M.Beam(A, B, HW, (P.DeckTopCm - P.DeckBottomCm) * 0.5f, S(156, 150, 140));
				// handrail on the plaza (east) side
				FVector D = (B - A).GetSafeNormal2D();
				FVector R(-D.Y, D.X, 0.f);
				if (R.X < 0.f) R = -R;
				const FVector Ra = A + R * (HW - 10.f), Rb = B + R * (HW - 10.f);
				M.Beam(FVector(Ra.X, Ra.Y, (P.DeckTopCm + P.RailTopCm) * 0.5f), FVector(Rb.X, Rb.Y, (P.DeckTopCm + P.RailTopCm) * 0.5f), 10.f, (P.RailTopCm - P.DeckTopCm) * 0.5f, S(150, 144, 134));
			}
		}
		else if (P.Kind == TEXT("box"))
		{
			M.Box(P.Pos + FVector(0, 0, P.Size.Z * 0.5f), P.Size * 0.5f, FRotator(0, P.Yaw, 0).Quaternion(), PropColor(P, Brick));
			bCol = P.bCollide;
		}
		else if (P.Kind == TEXT("slab") || P.Kind == TEXT("platform"))
		{
			// a raised floor (a stage, a riser) or any flat-topped block: footprint from base_cm up to top_cm
			const FLinearColor Col = PropColor(P, S(150, 146, 136));
			M.Prism(P.Footprint, P.BaseCm, P.TopCm, Col, true, P.TopCm, Col);
			bCol = P.bCollide;
		}
		else if (P.Kind == TEXT("bleachers"))
		{
			// rows of seats rising away from the front edge; pos = middle of the front edge on the ground, yaw = the way
			// the spectators face
			const FQuat Q = FRotator(0.f, P.Yaw, 0.f).Quaternion();
			const FVector Fw = Q.GetAxisX(), Rt = Q.GetAxisY();
			const FLinearColor Col = PropColor(P, S(178, 180, 182)), Dark = S(96, 98, 100);
			const float W = FMath::Max(P.WidthCm, 100.f);
			for (int32 r = 0; r < FMath::Max(P.Rows, 1); ++r)
			{
				const float Back = r * P.TreadCm, Top = P.Pos.Z + (r + 1) * P.RiseCm;
				const FVector C = P.Pos - Fw * (Back + P.TreadCm * 0.5f);
				// the bench (seat plank) and the riser under it
				M.Box(FVector(C.X, C.Y, Top - 4.f), FVector(P.TreadCm * 0.5f, W * 0.5f, 4.f), Q, Col);
				M.Box(FVector(C.X, C.Y, (Top + P.Pos.Z) * 0.5f) - Fw * (P.TreadCm * 0.45f), FVector(3.f, W * 0.5f, (Top - P.Pos.Z) * 0.5f), Q, Dark);
			}
			// back rail
			const float RailZ = P.Pos.Z + FMath::Max(P.Rows, 1) * P.RiseCm + 100.f;
			const FVector RB = P.Pos - Fw * (FMath::Max(P.Rows, 1) * P.TreadCm);
			M.Beam(FVector(RB.X, RB.Y, RailZ) - Rt * (W * 0.5f), FVector(RB.X, RB.Y, RailZ) + Rt * (W * 0.5f), 3.f, 3.f, Dark);
			for (float s : {-0.5f, -0.25f, 0.f, 0.25f, 0.5f})
			{
				const FVector Pb = RB + Rt * (W * s);
				M.Beam(FVector(Pb.X, Pb.Y, P.Pos.Z), FVector(Pb.X, Pb.Y, RailZ), 3.f, 3.f, Dark);
			}
			bCol = P.bCollide;
		}
		else if (P.Kind == TEXT("pole") || P.Kind == TEXT("cylinder"))
		{
			const float R = P.RadiusCm > 0.f ? P.RadiusCm : 8.f;
			M.Cylinder(P.Pos, P.Pos + FVector(0, 0, P.HCm), R, PropColor(P, S(120, 120, 120)), P.Kind == TEXT("pole") ? 8 : 20, true);
			bCol = P.bCollide;
		}
		else if (P.Kind == TEXT("rail"))
		{
			// see-through barrier (chain link, bike racks): posts and rails only
			const FLinearColor Col = PropColor(P, S(150, 152, 154));
			const float H = P.HCm > 0.f ? P.HCm : 110.f;
			for (int32 i = 0; i + 1 < P.Pts.Num(); ++i)
			{
				const FVector A = P.Pts[i], B = P.Pts[i + 1];
				const float L = FVector::Dist2D(A, B);
				const int32 N = FMath::Max(1, FMath::CeilToInt(L / 300.f));
				for (int32 k = 0; k <= N; ++k)
				{
					if (k == 0 && i > 0) continue;
					const FVector Q = FMath::Lerp(A, B, float(k) / N);
					M.Beam(Q, Q + FVector(0, 0, H), 2.5f, 2.5f, Col);
				}
				for (float z : {H, H * 0.12f}) M.Beam(A + FVector(0, 0, z), B + FVector(0, 0, z), 1.8f, 1.8f, Col);
			}
			bCol = false;
		}
		else if (P.Kind == TEXT("canopy"))
		{
			// a tent: posts at the corners of the footprint and a thin roof at top_cm
			const FLinearColor Col = PropColor(P, S(236, 236, 232));
			M.Prism(P.Footprint, P.TopCm - 12.f, P.TopCm, Col, true, P.TopCm, Col);
			for (const FVector2D& Cn : P.Footprint)
				M.Beam(FVector(Cn, P.BaseCm), FVector(Cn, P.TopCm - 12.f), 3.f, 3.f, S(140, 140, 140));
			bCol = P.bCollide;
		}
		M.Commit(NewMesh(P.Name, bCol), 0, VCMat(0.85f), bCol);
	}
	for (const FSLSignDef& Sg : Case.Signs)
	{
		FSLMesh M;
		const FRotator R(0, Sg.Yaw, 0);
		const FVector Ax = R.Quaternion().GetAxisX(), Ay = R.Quaternion().GetAxisY();
		M.Box(Sg.Pos + FVector(0, 0, Sg.BottomCm + Sg.HCm * 0.5f), FVector(Sg.WCm * 0.5f, 3.f, Sg.HCm * 0.5f), R.Quaternion(), S(26, 96, 58));
		for (float s : {-0.38f, 0.38f})
		{
			const FVector Base = Sg.Pos + Ax * (Sg.WCm * s) - Ay * 4.f;
			M.Beam(Base, Base + FVector(0, 0, Sg.BottomCm + Sg.HCm), 4.f, 4.f, S(120, 120, 120));
		}
		M.Commit(NewMesh(Sg.Name, true), 0, VCMat(0.6f), true);
		for (int32 side = -1; side <= 1; side += 2)
		{
			UTextRenderComponent* Txt = NewObject<UTextRenderComponent>(this);
			Txt->SetupAttachment(RootComponent);
			Txt->RegisterComponent();
			Txt->SetText(FText::FromString(TEXT("STEMMONS FREEWAY\nKEEP RIGHT")));
			Txt->SetTextRenderColor(FColor::White);
			Txt->SetWorldSize(17.f);
			Txt->SetHorizontalAlignment(EHTA_Center);
			Txt->SetVerticalAlignment(EVRTA_TextCenter);
			Txt->SetWorldLocation(Sg.Pos + FVector(0, 0, Sg.BottomCm + Sg.HCm * 0.5f) + Ay * (4.f * side));
			Txt->SetWorldRotation(FRotator(0, Sg.Yaw + (side > 0 ? 90.f : -90.f), 0));
		}
	}
}

void ASLScene::BuildTrees()
{
	for (int32 Ti = 0; Ti < Case.Trees.Num(); ++Ti)
	{
		const FSLTreeDef& Tr = Case.Trees[Ti];
		FSLMesh M;
		float MinZ = TNumericLimits<float>::Max();
		FRandomStream Rng(1963 + Ti);
		for (const FVector4& L : Tr.Leaves)
		{
			const float Tint = Rng.FRandRange(0.82f, 1.15f);
			M.Sphere(FVector(L.X, L.Y, L.Z), L.W * 1.02f, Leaf * Tint, 1);
			MinZ = FMath::Min(MinZ, float(L.Z - (Ti == 0 && Tr.Name == TEXT("oak tree") ? 0.f : L.W * 0.5f)));
		}
		const FVector Base = Tr.Pos;
		M.Cylinder(Base - FVector(0, 0, 30), FVector(Base.X, Base.Y, MinZ + 120.f), Tr.TrunkCm, Bark, 10, false);
		// a few limbs
		for (int32 k = 0; k < 5; ++k)
		{
			const float Ang = k * 72.f + 20.f + Ti * 17.f;
			const FVector Tip = FVector(Base.X, Base.Y, MinZ + 150.f) + FRotator(35.f, Ang, 0).Vector() * Tr.RadiusCm * 0.75f;
			M.Cylinder(FVector(Base.X, Base.Y, MinZ - 40.f), Tip, FMath::Max(Tr.TrunkCm * 0.35f, 5.f), Bark, 8, false);
		}
		M.Commit(NewMesh(Tr.Name, false), 0, VCMat(0.9f), false);
	}
}

void ASLScene::BuildCrowds()
{
	for (const FSLCrowdDef& Cr : Case.Crowds)
	{
		// simple figures on a jittered grid: the area is documented, the individual places are not
		FSLMesh M;
		FRandomStream Rng(Cr.Seed);
		FBox2D Bx(ForceInit);
		for (const FVector2D& P : Cr.Area) Bx += P;
		const float Sp = 100.f / FMath::Sqrt(FMath::Max(Cr.PerM2, 0.02f));
		int32 N = 0;
		for (float y = Bx.Min.Y + Sp * 0.5f; y < Bx.Max.Y; y += Sp)
			for (float x = Bx.Min.X + Sp * 0.5f; x < Bx.Max.X; x += Sp)
			{
				const FVector2D Q(x + Rng.FRandRange(-0.4f, 0.4f) * Sp, y + Rng.FRandRange(-0.4f, 0.4f) * Sp);
				if (!PointInPoly(Cr.Area, Q)) continue;
				const float Z = Cr.ZCm >= 0.f ? Cr.ZCm : Case.GroundZ(Q.X, Q.Y);
				const float H = Cr.HCm * Rng.FRandRange(0.92f, 1.06f) * (Cr.bSeated ? 0.72f : 1.f);
				const FLinearColor Col = FLinearColor(0.86f, 0.86f, 0.84f) * Rng.FRandRange(0.8f, 1.f);
				const FVector Base(Q.X, Q.Y, Z);
				M.Cylinder(Base, Base + FVector(0, 0, H * 0.80f), Cr.bSeated ? 21.f : 19.f, Col, 6, true);
				M.Sphere(Base + FVector(0, 0, H * 0.90f), 11.f, Col, 0);
				++N;
			}
		if (!M.IsEmpty()) M.Commit(NewMesh(Cr.Name.IsEmpty() ? FString(TEXT("crowd")) : Cr.Name, false), 0, VCMat(0.7f), false);
		UE_LOG(LogSightlines, Log, TEXT("crowd %s: %d figures"), *Cr.Name, N);
	}
}

void ASLScene::BuildSky()
{
	UWorld* W = GetWorld();
	FActorSpawnParameters SP;
	Sun = W->SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FTransform::Identity, SP);
	if (Sun)
	{
		Sun->GetRootComponent()->SetMobility(EComponentMobility::Movable);
		// light travels away from the sun: yaw = azimuth + 90 in Unreal's frame (yaw = compass bearing - 90)
		Sun->SetActorRotation(FRotator(-Case.SunElevation, Case.SunAzimuth + 180.f - 90.f, 0.f));
		UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(Sun->GetLightComponent());
		L->SetIntensity(CVarSunLux.GetValueOnGameThread());
		L->SetAtmosphereSunLight(true);
		L->DynamicShadowDistanceMovableLight = 30000.f;
		L->SetDynamicShadowCascades(3);
		L->MarkRenderStateDirty();
	}
	ASkyLight* Sky = W->SpawnActor<ASkyLight>(ASkyLight::StaticClass(), FTransform::Identity, SP);
	if (Sky)
	{
		USkyLightComponent* SC = Sky->GetLightComponent();
		SC->SetMobility(EComponentMobility::Movable);
		SC->bRealTimeCapture = true;
		SC->SetIntensity(1.0f);
		SC->MarkRenderStateDirty();
	}
	AActor* Atmo = W->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, SP);
	if (Atmo)
	{
		USkyAtmosphereComponent* A = NewObject<USkyAtmosphereComponent>(Atmo);
		Atmo->SetRootComponent(A);
		A->RegisterComponent();
	}
	AExponentialHeightFog* Fog = W->SpawnActor<AExponentialHeightFog>(AExponentialHeightFog::StaticClass(), FTransform(FVector(0, 0, 0)), SP);
	if (Fog)
	{
		Fog->GetComponent()->SetFogDensity(0.004f);
		Fog->GetComponent()->SetFogHeightFalloff(0.08f);
	}
	APostProcessVolume* PP = W->SpawnActor<APostProcessVolume>(APostProcessVolume::StaticClass(), FTransform::Identity, SP);
	if (PP)
	{
		PP->bUnbound = true;
		FPostProcessSettings& St = PP->Settings;
		St.bOverride_AutoExposureMethod = true; St.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
		St.bOverride_AutoExposureApplyPhysicalCameraExposure = true; St.AutoExposureApplyPhysicalCameraExposure = false;
		St.bOverride_AutoExposureBias = true; St.AutoExposureBias = 0.0f;
		St.bOverride_VignetteIntensity = true; St.VignetteIntensity = 0.f;
	}
}

void ASLScene::SpawnMotorcade()
{
	float KSeatX = 0.f;
	for (const FSLVehicleDef& D : Case.Vehicles)
		for (const FSLSeat& S : D.Seats)
			if (S.bTarget) KSeatX = S.X;
	for (const FSLVehicleDef& D : Case.Vehicles)
	{
		ASLVehicle* V = GetWorld()->SpawnActor<ASLVehicle>(ASLVehicle::StaticClass(), FTransform::Identity);
		if (!V) continue;
		V->Setup(D, &Case, KSeatX);
		Vehicles.Add(V);
		if (D.Model == TEXT("limo")) LimoActor = V;
	}
}

void ASLScene::SpawnPeople()
{
	for (const FSLPersonDef& P : Case.People)
	{
		ASLPerson* A = GetWorld()->SpawnActor<ASLPerson>(ASLPerson::StaticClass(), FTransform(FRotator(0, P.Yaw, 0), P.Pos));
		if (!A) continue;
		if (P.Track.Num()) A->SetupTracked(P, &Case);
		else A->Setup(P.Who, ASLPerson::ParsePose(P.Pose), P.bTarget);
		Bystanders.Add(A);
		if (P.bTarget || (!Case.TargetWho.IsEmpty() && P.Who == Case.TargetWho)) TargetPerson = A;
		if (!Case.ShooterWho.IsEmpty() && P.Who == Case.ShooterWho) ShooterPerson = A;
	}
}

ASLPerson* ASLScene::FindPerson(const FString& Who) const
{
	for (ASLPerson* P : Bystanders) if (P && P->Who == Who) return P;
	return nullptr;
}

void ASLScene::Restart(float InStart)
{
	Shots.Reset();
	Bullets.Reset();
	LastShotT = -1000.f;
	RoundsLeft = Case.Rounds;
	SetTime(InStart);
}

void ASLScene::UpdateWorldAt(float AtT)
{
	for (ASLPerson* P : Bystanders) if (P && P->IsTracked()) P->UpdateAt(AtT);
	if (RifleMesh) RifleMesh->SetVisibility(RifleShownAt(AtT));
	if (Sun && Case.SunTrack.Num() && FMath::Abs(AtT - LastSunT) > 4.f)
	{
		float El, Az;
		Case.SunAt(AtT, El, Az);
		Sun->SetActorRotation(FRotator(-El, Az + 180.f - 90.f, 0.f));
		LastSunT = AtT;
	}
}

void ASLScene::SetTime(float NewT)
{
	T = FMath::Clamp(NewT, Case.TStart(), Case.TEnd());
	for (ASLVehicle* V : Vehicles) V->UpdateAt(T);
	UpdateWorldAt(T);
	if (T < LastShotT) LastShotT = -1000.f;
	// bullets in flight belong to the moment they were fired; scrubbing drops them
	for (FSLBullet& B : Bullets) if (B.bAlive && FMath::Abs(B.T - T) > 0.5f) B.bAlive = false;
}

void ASLScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bLoaded) return;
	if (!bDocShotsReady && GetWorld()->GetTimeSeconds() > 1.5f) ComputeDocShots();   // after collision has cooked
	if (!bPaused)
	{
		const float Dt = DeltaSeconds * Rate;
		T = FMath::Clamp(T + Dt, Case.TStart(), Case.TEnd());
		if ((Rate > 0.f && T >= Case.TEnd()) || (Rate < 0.f && T <= Case.TStart())) bPaused = true;
		for (ASLVehicle* V : Vehicles) V->UpdateAt(T);
		UpdateWorldAt(T);
		if (Dt > 0.f) StepBullets(Dt);
		else for (FSLBullet& B : Bullets) B.bAlive = false;
	}
	DrawDebug();
}

void ASLScene::RunChecks()
{
	// documented distances against the scene, logged at load (stage cases; JFK checks against CE 884 above)
	for (const FSLCheck& C : Case.Checks)
	{
		auto Pt = [&](const FString& Who, const FString& Mark, bool bP, const FVector& P, bool bFrom, FVector& Out) -> bool
		{
			if (bP) { Out = P; return true; }
			if (Who.IsEmpty()) { Out = bFrom ? Case.Muzzle : TargetHeadAt(C.T); return true; }
			const ASLPerson* A = FindPerson(Who);
			return A && A->LandmarkWorldAt(C.T, FName(*(Mark.IsEmpty() ? FString(TEXT("head")) : Mark)), Out);
		};
		FVector A, B;
		if (!Pt(C.FromWho, C.FromMark, C.bFromP, C.FromP, true, A) || !Pt(C.ToWho, C.ToMark, C.bToP, C.ToP, false, B))
		{
			UE_LOG(LogSightlines, Warning, TEXT("check %s: could not place both ends"), *C.What);
			continue;
		}
		const float Ft = FVector::Distance(A, B) / 30.48f, Ft2 = FVector::Dist2D(A, B) / 30.48f;
		const float Drop = FMath::RadiansToDegrees(FMath::Atan2(A.Z - B.Z, FVector::Dist2D(A, B)));
		UE_LOG(LogSightlines, Log, TEXT("check %s: documented %.0f ft | ours %.1f ft (%.1f m), horizontal %.1f ft, %.2f deg down  [%s]"),
			*C.What, C.DocFt, Ft, Ft * 0.3048f, Ft2, Drop, *C.Src);
	}
}

bool ASLScene::CanFire() const
{
	return bLoaded && RoundsLeft > 0 && (T - LastShotT) >= Case.MinShotInterval;
}

float ASLScene::BoltRemaining() const
{
	return FMath::Max(0.f, Case.MinShotInterval - (T - LastShotT));
}

void ASLScene::Fire(const FVector& Muzzle, const FVector& Dir)
{
	if (!CanFire()) return;
	FSLShot S;
	S.Index = Shots.Num() + 1;
	S.TFired = T; S.Frame = Case.FrameAt(T); S.Rate = Rate;
	S.Origin = Muzzle; S.Dir = Dir.GetSafeNormal();
	S.TargetRangeFt = FVector::Distance(TargetBackAt(T), Muzzle) / 30.48f;
	S.Trail.Add(Muzzle);
	S.TrailT.Add(T);
	Shots.Add(S);
	FSLBullet B;
	B.P = Muzzle; B.Vel = S.Dir * Case.MuzzleVelFps * 30.48f; B.T = T; B.Shot = Shots.Num() - 1;
	Bullets.Add(B);
	RoundsLeft--;
	LastShotT = T;
}

void ASLScene::StepBullets(float SimDt)
{
	for (FSLBullet& B : Bullets)
	{
		int32 Guard = 0;
		while (B.bAlive && B.T < T - 1e-5f && Guard++ < 4000)
			StepBullet(B, Shots[B.Shot], FMath::Min(0.0005f, T - B.T));
	}
	Bullets.RemoveAll([](const FSLBullet& B) { return !B.bAlive; });
}

bool ASLScene::StepBullet(FSLBullet& B, FSLShot& Shot, float H)
{
	const FVector G(0, 0, -980.665f);
	const float Cd = Case.DragPerCm;   // 1/cm: v(x) = v0 exp(-c x) (JFK: fitted to the Army/FBI velocities, 2165 -> 1904 ft/s at 180 ft)
	const FVector P0 = B.P, V0 = B.Vel;
	const FVector V1 = V0 + (G - V0 * (Cd * V0.Size())) * H;
	const FVector P1 = P0 + (V0 + V1) * 0.5f * H;
	const float Tm = B.T + H * 0.5f;

	float BestS = 2.f;
	FString What;
	enum { None, Person, Car, Static, Ground } Kind = None;
	const ASLPerson* WhoHit = nullptr;
	bool bHead = false;
	// motorcade: occupants and car bodies, evaluated at the bullet's own time
	for (ASLVehicle* V : Vehicles)
	{
		const FTransform X = V->TransformAt(Tm);
		const FVector L0 = X.InverseTransformPosition(P0), L1 = X.InverseTransformPosition(P1);
		if (FMath::PointDistToSegment(FVector::ZeroVector, L0, L1) > V->Def.LenCm + 300.f) continue;
		for (const auto& Occ : V->LocalCapsules())
		{
			if (B.AlreadyHit.Contains(Occ.Key)) continue;
			for (const FSLCapsule& C : Occ.Value)
			{
				float Sp;
				if (SLSegSegDistSq(L0, L1, C.A, C.B, Sp) < C.R * C.R && Sp < BestS)
				{
					BestS = Sp; Kind = Person; WhoHit = Occ.Key; bHead = C.bHead;
					What = FString::Printf(TEXT("%s: %s"), *Occ.Key->Who, *C.Part.ToString());
				}
			}
		}
		for (const FSLBoxPart& Bx : V->Parts())
		{
			if (!Bx.bSolid) continue;
			const FTransform BX(Bx.Rot, Bx.Center);
			const float Sp = SegBox(BX.InverseTransformPosition(L0), BX.InverseTransformPosition(L1), Bx.Half);
			if (Sp >= 0.f && Sp < BestS) { BestS = Sp; Kind = Car; What = FString::Printf(TEXT("%s (%s)"), *V->Def.Name, *Bx.Part); }
		}
	}
	// bystanders
	for (ASLPerson* A : Bystanders)
	{
		if (B.AlreadyHit.Contains(A)) continue;
		if (FMath::PointDistToSegment(A->GetActorLocation() + FVector(0, 0, 90), P0, P1) > 160.f) continue;
		TArray<FSLCapsule> Caps;
		A->GetCapsulesWorld(Caps);
		for (const FSLCapsule& C : Caps)
		{
			float Sp;
			if (SLSegSegDistSq(P0, P1, C.A, C.B, Sp) < C.R * C.R && Sp < BestS)
			{
				BestS = Sp; Kind = Person; WhoHit = A; bHead = C.bHead;
				What = FString::Printf(TEXT("%s: %s"), *A->Who, *C.Part.ToString());
			}
		}
	}
	// buildings, props
	FHitResult Hit;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(SLBullet), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, P0, P1, ECC_Visibility, QP))
	{
		const float Sp = Hit.Time;
		if (Sp < BestS)
		{
			BestS = Sp; Kind = Static;
			What = Hit.GetComponent() && Hit.GetComponent()->ComponentTags.Num() ? Hit.GetComponent()->ComponentTags[0].ToString() : TEXT("a structure");
		}
	}
	// ground
	if (P1.Z < Case.GroundZ(P1.X, P1.Y) + 4.f)
	{
		float Lo = 0.f, Hi = 1.f;
		for (int32 k = 0; k < 20; ++k)
		{
			const float Mid = (Lo + Hi) * 0.5f;
			const FVector Q = FMath::Lerp(P0, P1, Mid);
			if (Q.Z < Case.GroundZ(Q.X, Q.Y) + 4.f) Hi = Mid; else Lo = Mid;
		}
		if (Hi < BestS) { BestS = Hi; Kind = Ground; What = SurfaceAt(FMath::Lerp(P0, P1, Hi)); }
	}
	if (!B.bFoliage && FoliageBlocks(P0, P1))
	{
		B.bFoliage = true;
		Shot.Log.Add(TEXT("passed through the oak's leaves"));
	}

	const float RangeFt = (B.Flown + FVector::Distance(P0, P1) * FMath::Min(BestS, 1.f)) / 30.48f;
	if (Kind == None)
	{
		B.P = P1; B.Vel = V1; B.T += H; B.Flown += FVector::Distance(P0, P1);
		if (Shot.Trail.Num() == 0 || FVector::Distance(Shot.Trail.Last(), P1) > 150.f) { Shot.Trail.Add(P1); Shot.TrailT.Add(B.T); }
		if (B.Flown > 80000.f || B.T - Shot.TFired > 3.f)
		{
			B.bAlive = false; Shot.bDone = true; Shot.Impact = P1;
			Shot.Log.Add(TEXT("no impact within 800 m"));
		}
		return false;
	}
	const FVector HitP = FMath::Lerp(P0, P1, BestS);
	Shot.Trail.Add(HitP);
	Shot.TrailT.Add(B.T + H * BestS);
	B.Flown += FVector::Distance(P0, HitP);
	const float Fps = (V0 + (V1 - V0) * BestS).Size() / 30.48f;
	if (Kind == Person)
	{
		Shot.Log.Add(FString::Printf(TEXT("hit %s  (%.0f ft from the muzzle, %.0f ft/s)"), *What, RangeFt, Fps));
		if (WhoHit && WhoHit->bTarget) { Shot.bHitTarget = true; Shot.bHeadHit |= bHead; }
		B.AlreadyHit.Add(WhoHit);
		B.Bodies++;
		// a head shot fragments; a bullet that has already passed through one body stops in the second
		// (as the Commission's bullet stopped in Governor Connally)
		if (bHead || B.Bodies >= 2)
		{
			if (!bHead) Shot.Log.Last() += TEXT("  - bullet stops here");
			B.bAlive = false; Shot.bDone = true; Shot.Impact = HitP;
			return true;
		}
		// soft tissue: continue with ~7% less velocity (Army tests: 1904 -> 1772-1798 ft/s through the neck)
		B.P = HitP + (V1.GetSafeNormal() * 2.f);
		B.Vel = V1 * 0.93f;
		B.T += H * BestS;
		return true;
	}
	if (Kind == Car) Shot.Log.Add(FString::Printf(TEXT("struck the %s  (%.0f ft)"), *What, RangeFt));
	else if (Kind == Static) Shot.Log.Add(FString::Printf(TEXT("struck the %s  (%.0f ft)"), *What, RangeFt));
	else Shot.Log.Add(FString::Printf(TEXT("struck the %s  (%.0f ft)"), *What, RangeFt));
	B.bAlive = false; Shot.bDone = true; Shot.Impact = HitP;
	return true;
}

FVector ASLScene::TargetBackAt(float AtT) const
{
	if (LimoActor) return LimoActor->TransformAt(AtT).TransformPosition(LimoActor->TargetBackLocal);
	FVector P = FVector::ZeroVector;
	if (TargetPerson && !TargetPerson->LandmarkWorldAt(AtT, TEXT("chest"), P)) TargetPerson->LandmarkWorldAt(AtT, TEXT("back"), P);
	return P;
}

FVector ASLScene::TargetHeadAt(float AtT) const
{
	if (LimoActor) return LimoActor->TransformAt(AtT).TransformPosition(LimoActor->TargetHeadLocal);
	FVector P = FVector::ZeroVector;
	if (TargetPerson) TargetPerson->LandmarkWorldAt(AtT, TEXT("head"), P);
	return P;
}

float ASLScene::LimoMphAt(float AtT) const
{
	return LimoActor ? LimoActor->SpeedAt(AtT) / 44.704f : 0.f;
}

bool ASLScene::FoliageBlocks(const FVector& A, const FVector& B, FString* OutTree) const
{
	for (const FSLTreeDef& Tr : Case.Trees)
	{
		// quick reject against the canopy's bounding sphere
		if (FMath::PointDistToSegment(FVector(Tr.Pos.X, Tr.Pos.Y, Tr.TopCm - Tr.RadiusCm * 1.2f), A, B) > Tr.RadiusCm * 2.5f) continue;
		for (const FVector4& L : Tr.Leaves)
			if (SegPointDist(A, B, FVector(L.X, L.Y, L.Z)) < L.W)
			{
				if (OutTree) *OutTree = Tr.Name;
				return true;
			}
	}
	return false;
}

ESLView ASLScene::ViewFromMuzzle(const FVector& From, const FVector& To, FString* OutWhat) const
{
	FHitResult Hit;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(SLView), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, QP))
	{
		const FString Tag = Hit.GetComponent() && Hit.GetComponent()->ComponentTags.Num() ? Hit.GetComponent()->ComponentTags[0].ToString() : TEXT("structure");
		if (OutWhat) *OutWhat = Tag;
		return Tag.Contains(TEXT("Depository")) ? ESLView::OutOfWindow : ESLView::Structure;
	}
	FString Tree;
	if (FoliageBlocks(From, To, &Tree)) { if (OutWhat) *OutWhat = Tree; return ESLView::Foliage; }
	return ESLView::Clear;
}

FVector ASLScene::LeadAim(const FVector& Muzzle, float FireT, bool bHead) const
{
	const float V0 = Case.MuzzleVelFps * 30.48f;
	float Tof = 0.12f;
	FVector Aim = bHead ? TargetHeadAt(FireT) : TargetBackAt(FireT);
	for (int32 k = 0; k < 5; ++k)
	{
		Aim = bHead ? TargetHeadAt(FireT + Tof) : TargetBackAt(FireT + Tof);
		const float D = FVector::Distance(Aim, Muzzle);
		Tof = (FMath::Exp(Case.DragPerCm * D) - 1.f) / (Case.DragPerCm * V0);     // time along v = v0 exp(-c x)
	}
	Aim.Z += 0.5f * 980.665f * Tof * Tof;
	return (Aim - Muzzle).GetSafeNormal();
}

float ASLScene::RayToMotorcadeOrPeople(const FVector& Start, const FVector& Dir, float MaxD) const
{
	float Best = MaxD;
	const FVector End = Start + Dir * MaxD;
	for (ASLVehicle* V : Vehicles)
	{
		const FTransform X = V->TransformAt(T);
		const FVector L0 = X.InverseTransformPosition(Start), L1 = X.InverseTransformPosition(End);
		for (const auto& Occ : V->LocalCapsules())
			for (const FSLCapsule& C : Occ.Value)
			{
				float Sp;
				if (SLSegSegDistSq(L0, L1, C.A, C.B, Sp) < C.R * C.R) Best = FMath::Min(Best, Sp * MaxD);
			}
		for (const FSLBoxPart& Bx : V->Parts())
		{
			const FTransform BX(Bx.Rot, Bx.Center);
			const float Sp = SegBox(BX.InverseTransformPosition(L0), BX.InverseTransformPosition(L1), Bx.Half);
			if (Sp >= 0.f) Best = FMath::Min(Best, Sp * MaxD);
		}
	}
	for (ASLPerson* A : Bystanders)
	{
		if (FMath::PointDistToSegment(A->GetActorLocation() + FVector(0, 0, 90), Start, End) > 160.f) continue;
		TArray<FSLCapsule> Caps;
		A->GetCapsulesWorld(Caps);
		for (const FSLCapsule& C : Caps)
		{
			float Sp;
			if (SLSegSegDistSq(Start, End, C.A, C.B, Sp) < C.R * C.R) Best = FMath::Min(Best, Sp * MaxD);
		}
	}
	return Best;
}

FString ASLScene::SurfaceAt(const FVector& P) const
{
	const FVector2D Q(P);
	for (const FSLStreetDef& St : Case.Streets)
	{
		const float D = DistToPolyline2D(St.Pts, Q);
		if (D < St.WidthCm * 0.5f) return St.Name + TEXT(" pavement");
		if (D < St.WidthCm * 0.5f + FMath::Max(St.WalkLeftCm, St.WalkRightCm) + 25.f) return St.Name + TEXT(" curb/sidewalk");
	}
	for (const TArray<FVector2D>& G : Case.Grass) if (PointInPoly(G, Q)) return TEXT("plaza lawn");
	return TEXT("ground");
}

FVector ASLScene::ResolveWaypoint(const FSLWaypoint& W, float AtT, bool& bOk, int32* OutCar) const
{
	bOk = true;
	if (W.At == TEXT("muzzle")) return Case.Muzzle;
	if (W.At == TEXT("knoll")) return Case.KnollPoint;
	if (W.At == TEXT("world")) return W.P;
	for (int32 Vi = 0; Vi < Vehicles.Num(); ++Vi)
	{
		const ASLVehicle* V = Vehicles[Vi];
		FVector L;
		const bool bHit = W.At == TEXT("car") ? V->Def.Id == W.Car : (W.At == TEXT("person") && V->FindLandmark(W.Who, FName(*W.Mark), L));
		if (!bHit) continue;
		if (OutCar) *OutCar = Vi;
		return V->TransformAt(AtT).TransformPosition(W.At == TEXT("car") ? W.P : L);
	}
	// people outside the cars (stage cases): where that body point was at that moment
	if (W.At == TEXT("person"))
		if (const ASLPerson* P = FindPerson(W.Who))
		{
			FVector L;
			if (P->LandmarkWorldAt(AtT, FName(*W.Mark), L)) return L + W.P;     // p: an optional offset (cm)
		}
	bOk = false;
	return FVector::ZeroVector;
}

TArray<int32> ASLScene::ActiveBullets() const
{
	TArray<int32> Out;
	for (int32 i = 0; i < DocShots.Num(); ++i) if (DocShots[i].Scenario == Scenario) Out.Add(i);
	return Out;
}

void ASLScene::ComputeDocShots()
{
	bDocShotsReady = true;
	DocShots.Reset();
	const float V = 60000.f;     // ~2,000 ft/s: only used to draw the flight progressively
	for (int32 Si = 0; Si < Case.Scenarios.Num(); ++Si)
		for (int32 Bi = 0; Bi < Case.Scenarios[Si].Bullets.Num(); ++Bi)
		{
			const FSLBulletDef& X = Case.Scenarios[Si].Bullets[Bi];
			FSLDocShot D;
			D.Scenario = Si; D.Index = Bi; D.Id = X.Id; D.Label = X.Label; D.Notes = X.Notes;
			D.Tag = X.Tag.IsEmpty() ? FString::Printf(TEXT("bullet %d"), Bi + 1) : X.Tag;
			D.From = X.From.IsEmpty() ? FString(TEXT("window")) : X.From;
			D.Band0 = X.Band0; D.Band1 = X.Band1; D.bBand = X.bBand;
			D.bUndetermined = !X.bTimed;
			D.TImpact = D.bUndetermined ? -1000.f : Case.TAtFrame(X.ImpactFrame);
			float TRef = D.bUndetermined ? (X.bAppear ? Case.TAtFrame(X.AppearFrame) : Case.TEnd()) : D.TImpact;
			const float Cd = X.DragPerCm > 0.f ? X.DragPerCm : Case.DragPerCm, V0 = (X.MuzzleVelFps > 0.f ? X.MuzzleVelFps : Case.MuzzleVelFps) * 30.48f;
			auto Flight = [&](float Dist) { return (FMath::Exp(Cd * Dist) - 1.f) / (Cd * V0); };
			// where every point of the path was at that moment (people and car points ride with the car)
			auto Resolve = [&](float AtT, FSLDocLine& Out, bool bLog)
			{
				Out = FSLDocLine();
				for (const FSLWaypoint& Wp : X.Path)
				{
					bool bOk;
					int32 Car = -1;
					Out.P.Add(ResolveWaypoint(Wp, AtT, bOk, &Car));
					if (D.GhostCar < 0 && Car >= 0 && !D.bUndetermined) D.GhostCar = Car;
					Out.Note.Add(Wp.Note);
					if (bLog && !bOk && Wp.At != TEXT("lerp")) UE_LOG(LogSightlines, Warning, TEXT("bullet %s: could not place %s %s %s"), *X.Id, *Wp.At, *Wp.Who, *Wp.Mark);
				}
				for (int32 k = 0; k < X.Path.Num(); ++k)
					if (X.Path[k].At == TEXT("lerp") && Out.P.IsValidIndex(X.Path[k].A) && Out.P.IsValidIndex(X.Path[k].B))
						Out.P[k] = FMath::Lerp(Out.P[X.Path[k].A], Out.P[X.Path[k].B], X.Path[k].LerpT);
			};
			FSLDocLine Main;
			if (X.FireT > -1e8f)
			{
				// the shot's time is known (audio): it reached the first point one flight time later
				Resolve(X.FireT, Main, false);
				if (Main.P.Num() >= 2) { D.TImpact = X.FireT + Flight(FVector::Distance(Main.P[0], Main.P[1])); TRef = D.TImpact; }
			}
			D.TRef = TRef;
			Resolve(TRef, Main, true);
			if (Main.P.Num() < 2) continue;
			D.TFire = D.bUndetermined ? TRef : (X.FireT > -1e8f ? X.FireT : D.TImpact - Flight(FVector::Distance(Main.P[0], Main.P[1])));
			Main.T.Add(D.TFire);
			for (int32 k = 1; k < Main.P.Num(); ++k)
			{
				Main.T.Add(Main.T[k - 1] + FVector::Distance(Main.P[k - 1], Main.P[k]) / V);
				Main.Dashed.Add(X.Path[k].bDashed);
			}
			for (int32 k = Main.Note.Num() - 1; k >= 1; --k) if (!Main.Note[k].IsEmpty()) { D.Result = Main.Note[k]; break; }
			D.Lines.Add(Main);
			// fragments break off where the path says
			for (const FSLBranch& Br : X.Branches)
			{
				if (!D.Lines[0].P.IsValidIndex(Br.From)) continue;
				FSLDocLine L;
				L.P.Add(D.Lines[0].P[Br.From]); L.T.Add(D.Lines[0].T[Br.From]); L.Note.Add(FString());
				for (const FSLWaypoint& Wp : Br.Path)
				{
					bool bOk;
					const FVector Q = ResolveWaypoint(Wp, TRef, bOk);
					L.T.Add(L.T.Last() + FVector::Distance(L.P.Last(), Q) / V);
					L.P.Add(Q); L.Note.Add(Wp.Note); L.Dashed.Add(Wp.bDashed);
				}
				D.Lines.Add(L);
			}
			const bool bFromShooter = D.From == TEXT("window") || (Case.bStage && X.Path.Num() && X.Path[0].At == TEXT("muzzle"));
			if (bFromShooter && !D.bUndetermined)
			{
				FString What;
				const ESLView Vw = ViewFromMuzzle(Case.Muzzle, Case.bStage ? TargetHeadAt(D.TFire) : TargetBackAt(D.TFire), &What);
				D.ViewAtFire = Vw == ESLView::Clear ? TEXT("clear") : (Vw == ESLView::OutOfWindow ? TEXT("outside the window opening") : TEXT("blocked by ") + (What.StartsWith(TEXT("a ")) || What.StartsWith(TEXT("the ")) ? What : TEXT("the ") + What));
			}
			UE_LOG(LogSightlines, Log, TEXT("bullet [%s] %s: %d lines, fired t%+.2f, view %s, ends: %s"), *Case.Scenarios[Si].Name, *D.Label,
				D.Lines.Num(), D.TFire, *D.ViewAtFire, *D.Result);
			DocShots.Add(D);
		}
}

void ASLScene::DrawDebug()
{
	UWorld* W = GetWorld();
	if (bShowTrails && Scenario >= 0)
	{
		const APlayerController* PCv = W->GetFirstPlayerController();
		const APlayerCameraManager* PCM = PCv ? PCv->PlayerCameraManager : nullptr;
		const FVector CamLoc = PCM ? PCM->GetCameraLocation() : FVector::ZeroVector;
		const bool bAtWindow = FVector::Distance(CamLoc, Case.Muzzle) < 600.f;     // the shooter's own view
		// debug-line thickness is in world units: scale it with distance so a path reads ~2.5 px wide from anywhere
		FVector2D VS(1600.f, 900.f);
		if (UGameViewportClient* GV = W->GetGameViewport()) GV->GetViewportSize(VS);
		const float CmPerPxPerCm = 2.f * FMath::Tan(FMath::DegreesToRadians((PCM ? PCM->GetFOVAngle() : 60.f) * 0.5f)) / FMath::Max(VS.X, 1.f);
		auto Piece = [&](const FVector& A, const FVector& B, const FColor& C)
		{
			const float Th = bAtWindow ? 0.f : FMath::Clamp(FVector::Distance(CamLoc, (A + B) * 0.5f) * CmPerPxPerCm * 2.5f, 0.3f, 80.f);
			DrawDebugLine(W, A, B, C, false, -1.f, SDPG_Foreground, Th);
		};
		auto Segment = [&](const FVector& A, const FVector& B, const FColor& C, bool bDash)
		{
			const FVector Dir = (B - A).GetSafeNormal();
			const float Len = FVector::Distance(A, B);
			if (bDash) for (float d = 0.f; d < Len; d += 90.f) Piece(A + Dir * d, A + Dir * FMath::Min(d + 50.f, Len), C);
			else for (float d = 0.f; d < Len; d += 250.f) Piece(A + Dir * d, A + Dir * FMath::Min(d + 250.f, Len), C);
		};
		for (const FSLDocShot& D : DocShots)
		{
			if (D.Scenario != Scenario || !D.bShow || T < D.TFire) continue;
			if (!bAtWindow && !D.bUndetermined && T - D.TFire < 0.35f && D.Lines.Num() && D.Lines[0].P.Num())
				DrawDebugSphere(W, D.Lines[0].P[0], 14.f, 8, FColor(255, 170, 60), false, -1.f, SDPG_Foreground, 1.f);   // muzzle flash
			// where the car was when this bullet reached it (the path stays there as the car drives on)
			if (Vehicles.IsValidIndex(D.GhostCar) && D.Lines.Num() && D.Lines[0].T.Num() > 1 && T >= D.Lines[0].T[1])
			{
				const ASLVehicle* GV = Vehicles[D.GhostCar];
				const FTransform GX = GV->TransformAt(D.TRef);
				DrawDebugBox(W, GX.TransformPosition(FVector(0.f, 0.f, 62.f)), FVector(GV->Def.LenCm * 0.5f, GV->Def.WidCm * 0.5f, 46.f), GX.GetRotation(),
					FColor(150, 180, 220), false, -1.f, SDPG_World, 0.f);
			}
			for (const FSLDocLine& L : D.Lines)
			{
				for (int32 i = 0; i + 1 < L.P.Num(); ++i)
				{
					if (L.T[i] > T) break;
					const float A = L.T[i + 1] > T ? (T - L.T[i]) / FMath::Max(L.T[i + 1] - L.T[i], 1e-4f) : 1.f;
					FVector P0 = L.P[i], P1 = FMath::Lerp(L.P[i], L.P[i + 1], A);
					if (bAtWindow)
					{
						// keep the first 3 m clear so the line doesn't fill the shooter's own sight picture
						const float D0 = FVector::Distance(P0, Case.Muzzle), D1 = FVector::Distance(P1, Case.Muzzle);
						if (D1 < 300.f) continue;
						if (D0 < 300.f) P0 = FMath::Lerp(P0, P1, (300.f - D0) / FMath::Max(D1 - D0, 1.f));
					}
					const bool bDash = L.Dashed.IsValidIndex(i) && L.Dashed[i];
					Segment(P0, P1, bDash ? FColor(255, 150, 140) : FColor(255, 25, 15), bDash);
				}
				// a dot at each point the bullet (or fragment) reached; the HUD writes what happened there. Not in the
				// shooter's own view: the dots grow with the scope's magnification and would hide the target
				for (int32 i = 1; i < L.P.Num() && !bAtWindow; ++i)
				{
					if (L.T[i] > T) break;
					const bool bDash = L.Dashed.IsValidIndex(i - 1) && L.Dashed[i - 1];
					DrawDebugPoint(W, L.P[i], bAtWindow ? 4.f : 6.f, bDash ? FColor(255, 150, 140) : FColor(255, 235, 60), false, -1.f, SDPG_Foreground);
				}
			}
		}
	}
	if (bShowTrails)
		for (const FSLShot& S : Shots)
			for (int32 i = 0; i + 1 < S.Trail.Num(); ++i)
				DrawDebugLine(W, S.Trail[i], S.Trail[i + 1], S.bHitTarget ? FColor(255, 60, 40) : FColor(255, 210, 60), false, -1.f, 0, 1.5f);
	if (!bShowSurvey || !LimoActor) return;
	for (const FSLSurveyPt& Sv : Case.Survey)
	{
		DrawDebugSphere(W, Sv.K, 12.f, 8, FColor(60, 200, 255), false, -1.f, 0, 1.f);
		DrawDebugLine(W, Case.Muzzle, Sv.K, FColor(60, 200, 255, 120), false, -1.f, 0, 0.6f);
	}
	const FVector K = TargetBackAt(T);
	const ESLView V = ViewFromMuzzle(Case.Muzzle, K);
	DrawDebugLine(W, Case.Muzzle, K, V == ESLView::Clear ? FColor::Green : FColor::Red, false, -1.f, 0, 2.f);
}
