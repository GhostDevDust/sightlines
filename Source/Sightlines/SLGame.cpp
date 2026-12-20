#include "SLGame.h"
#include "Sightlines.h"
#include "SLScene.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Components/LineBatchComponent.h"
#include "Components/PointLightComponent.h"
#include "ProceduralMeshComponent.h"
#include "ImageUtils.h"
#include "HAL/FileManager.h"
#include "Engine/Canvas.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SViewport.h"
#include "HAL/PlatformApplicationMisc.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "CanvasItem.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"
#include "TimerManager.h"
#include "HAL/IConsoleManager.h"

// ------------------------------------------------------------------------------------------------ game mode, pawn

ASLGameMode::ASLGameMode()
{
	DefaultPawnClass = ASLViewer::StaticClass();
	PlayerControllerClass = ASLPlayerController::StaticClass();
	HUDClass = ASLHUD::StaticClass();
}

void ASLGameMode::StartPlay()
{
	Super::StartPlay();
	FString CaseId = TEXT("JFK");
	FParse::Value(FCommandLine::Get(), TEXT("case="), CaseId);
	Scene = GetWorld()->SpawnActor<ASLScene>(ASLScene::StaticClass(), FTransform::Identity);
	if (Scene) Scene->LoadCase(CaseId);
}

ASLViewer::ASLViewer()
{
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	RootComponent = Camera;
	Camera->bConstrainAspectRatio = false;
	Pip = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("Pip"));
	Pip->SetupAttachment(Camera);
	Pip->SetUsingAbsoluteLocation(true);
	Pip->SetUsingAbsoluteRotation(true);
	Pip->bCaptureEveryFrame = false;
	Pip->bCaptureOnMovement = false;
	Pip->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
	HeadFill = CreateDefaultSubobject<UPointLightComponent>(TEXT("HeadFill"));
	HeadFill->SetupAttachment(Camera);
	HeadFill->SetRelativeLocation(FVector(-60.f, 15.f, 25.f));
	HeadFill->SetIntensityUnits(ELightUnits::Candelas);
	HeadFill->SetIntensity(0.6f);
	HeadFill->SetAttenuationRadius(180.f);
	HeadFill->SetSourceRadius(20.f);
	HeadFill->SetCastShadows(false);
	HeadFill->SetVisibility(false);
	SetActorEnableCollision(false);
}

// ------------------------------------------------------------------------------------------------ controller

ASLScene* ASLPlayerController::Scene() const
{
	const ASLGameMode* GM = GetWorld() ? Cast<ASLGameMode>(GetWorld()->GetAuthGameMode()) : nullptr;
	return GM ? GM->Scene : nullptr;
}

void ASLPlayerController::BeginPlay()
{
	Super::BeginPlay();
	// a free cursor for the timeline; hold the right mouse button to look or orbit
	FInputModeGameAndUI Mode;
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	Mode.SetHideCursorDuringCapture(true);
	SetInputMode(Mode);
	bShowMouseCursor = true;
	// The game viewport only passes a mouse button to the game while it captures the mouse (CaptureDuringMouseDown,
	// set by this input mode). InputKey switches the cursor hiding per button: hidden and frozen for a right drag
	// (look/orbit), visible and moving for a left drag (scrub the timeline, click the bullet boxes).
}

void ASLPlayerController::SetPip(bool bOn)
{
	bPip = bOn;
	ASLViewer* V = Cast<ASLViewer>(GetPawn());
	if (!V) return;
	if (bOn && !PipRT)
	{
		PipRT = NewObject<UTextureRenderTarget2D>(this);
		PipRT->RenderTargetFormat = ETextureRenderTargetFormat::RTF_RGBA8;
		PipRT->ClearColor = FLinearColor::Black;
		PipRT->InitAutoFormat(512, 512);
		PipRT->UpdateResourceImmediate(true);
		V->Pip->TextureTarget = PipRT;
		FPostProcessSettings& P = V->Pip->PostProcessSettings;
		P.bOverride_AutoExposureMethod = true; P.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
		P.bOverride_AutoExposureApplyPhysicalCameraExposure = true; P.AutoExposureApplyPhysicalCameraExposure = false;
		P.bOverride_AutoExposureBias = true; P.AutoExposureBias = 0.f;
		V->Pip->PostProcessBlendWeight = 1.f;
	}
	V->Pip->bCaptureEveryFrame = bOn;
}

FString ASLPlayerController::Tgt() const
{
	const ASLScene* S = Scene();
	return S ? S->Case.TargetLabel : FString(TEXT("the President"));
}

FString ASLPlayerController::TrackName() const
{
	const ASLScene* S = Scene();
	const bool bStage = S && S->Case.bStage;
	switch (Track)
	{
	case ESLTrack::Back: return FString::Printf(TEXT("tracking %s's %s"), *Tgt(), bStage ? TEXT("upper body") : TEXT("upper back"));
	case ESLTrack::Head: return FString::Printf(TEXT("tracking %s's head"), *Tgt());
	default: return TEXT("free look (hold the right mouse button to look around)");
	}
}

FString ASLPlayerController::ViewName() const
{
	const ASLScene* S = Scene();
	switch (Cam)
	{
	case ESLCam::Shooter:
		if (S && S->Case.bStage) return FString::Printf(TEXT("1  The shooter's view from %s: %s, %s"), *S->Case.ShooterPlace, *SightName(Sight), *TrackName());
		return FString::Printf(TEXT("1  The shooter's view from the 6th-floor window: %s, %s"), *SightName(Sight), *TrackName());
	case ESLCam::Zapruder:
		return FString(TEXT("2  ")) + (S && S->Case.bHasFilm ? S->Case.FilmName : FString(TEXT("Abraham Zapruder's position on the pedestal")))
			+ (S && !S->Case.FilmNote.IsEmpty() ? TEXT("  (") + S->Case.FilmNote + TEXT(")") : FString());
	case ESLCam::Orbit: case ESLCam::Free:
		return FString(Cam == ESLCam::Orbit ? TEXT("3") : TEXT("4")) + TEXT("  God's eye: fly anywhere (controls at the top right)")
			+ (bGodFollow ? (S && S->Case.bStage ? FString(TEXT(", following ")) + Tgt() : FString(TEXT(", riding along with the car"))) : FString());
	case ESLCam::Witness:
		if (S && S->Case.Viewpoints.IsValidIndex(WitnessIdx))
			return FString::Printf(TEXT("5  %s  (%s)"), *S->Case.Viewpoints[WitnessIdx].Name, *S->Case.Viewpoints[WitnessIdx].Note);
		return TEXT("5  Witnesses");
	default: return TEXT("");
	}
}

FString ASLPlayerController::SightName(ESLSight Sg) const
{
	switch (Sg)
	{
	case ESLSight::Scope: return TEXT("4x scope");
	case ESLSight::Dot: return TEXT("red-dot sight (no magnification)");
	case ESLSight::Iron: return TEXT("iron sights (no magnification)");
	default: return TEXT("naked eye");
	}
}

TArray<ESLSight> ASLPlayerController::AvailableSights() const
{
	TArray<ESLSight> Out;
	if (const ASLScene* S = Scene())
		for (const FString& N : S->Case.Sights)
		{
			if (N == TEXT("iron")) Out.AddUnique(ESLSight::Iron);
			else if (N == TEXT("scope")) Out.AddUnique(ESLSight::Scope);
			else if (N == TEXT("dot")) Out.AddUnique(ESLSight::Dot);
		}
	if (Out.Num() == 0) Out.Add(ESLSight::Iron);
	return Out;
}

ESLSight ASLPlayerController::RealSight() const
{
	const TArray<ESLSight> A = AvailableSights();
	return A.Contains(Sight) ? Sight : A[0];
}

void ASLPlayerController::NextSight()
{
	const TArray<ESLSight> A = AvailableSights();
	const int32 I = A.Find(Sight);
	Sight = A[(I == INDEX_NONE ? 0 : I + 1) % A.Num()];
}

void ASLPlayerController::RigFor(const FQuat& Aim, ESLSight Sg, FQuat& OutRifleRot, FVector& OutOrigin, FVector& OutEye, FVector& OutCam) const
{
	const ASLScene* S = Scene();
	if (!S) return;
	const FSLRifleModel& R = S->Rifle;
	const FSLCase& C = S->Case;
	// eye positions from the 3-D rifle: cheek on the stock behind the iron sights, or head up behind the scope
	const FVector EyeL = Sg == ESLSight::Scope ? R.EyeScope : (Sg == ESLSight::Dot ? R.EyeDot : R.EyeIron);
	// the sight line (eye -> front blade, or the scope axis) points at the target; the bore lies just under it
	const FVector SightL = Sg == ESLSight::Scope ? FVector::ForwardVector : (Sg == ESLSight::Dot ? (R.DotCenter - R.EyeDot).GetSafeNormal() : (R.FrontTip - R.EyeIron).GetSafeNormal());
	OutRifleRot = Aim * SightL.ToOrientationQuat().Inverse();
	if (C.ShooterRig == TEXT("prone"))
	{
		// lying on a roof: the eye stays where the shooter's head was; the rifle hangs in front of it on the sight line
		const FVector D = Aim.GetForwardVector();
		OutEye = !C.ShooterEye.IsZero() ? C.ShooterEye : C.Muzzle - FVector(D.X, D.Y, 0.f).GetSafeNormal() * C.EyeBack + FVector(0.f, 0.f, C.EyeUp);
		OutOrigin = OutEye - OutRifleRot.RotateVector(EyeL);
		OutCam = Sg == ESLSight::Scope ? OutOrigin + OutRifleRot.RotateVector(R.ScopeCam) : OutEye;
		return;
	}
	// The shooter's eye sits just behind the window opening (3 cm behind the inner face of the wall), placed on the
	// line of sight through the documented muzzle point (CE 884) where it crosses the outer face of the wall. From
	// there the opening fills the view, and the barrel pokes out of the window by about a foot (photographer Malcolm
	// Couch saw about a foot of the rifle drawn back in). The muzzle point still anchors every distance and shot path.
	const FVector2D Uw = C.TsU.GetSafeNormal(), In2 = -C.TsN.GetSafeNormal();
	const FVector InW(In2.X, In2.Y, 0.f);
	const FVector D = Aim.GetForwardVector();
	const float Out = FMath::Max(0.05f, -FVector::DotProduct(D, InW));       // how directly the aim points out of the wall
	const float MuzzleDepth = FVector2D::DotProduct(FVector2D(C.Muzzle) - C.TsSE, In2);
	const float Back = FMath::Min((C.TsWall + 3.f - MuzzleDepth) / Out, 120.f);
	// cross the outer face a little above the middle of the 16-in opening (the barrel ~21 cm over the sill), so the
	// sill stays out of the view when aiming steeply down
	const float SillZ = (C.TsFloors.Num() > 5 ? C.TsFloors[5] : C.Muzzle.Z - 78.f) + C.TsSill;
	const FVector Cross(C.Muzzle.X, C.Muzzle.Y, SillZ + C.TsSashOpen * 0.6f);
	OutEye = Cross - D * Back;
	// keep the head behind the window (not behind the wall beside it), leaning away from the side it aims toward
	const float Across = FVector2D::DotProduct(FVector2D(OutEye) - C.TsSE, Uw) - C.TsSniperAlong;
	const float AimSide = FVector2D::DotProduct(FVector2D(D.X, D.Y), Uw);
	const float Lim = C.TsWinW * 0.5f - 10.f;
	const float Want = FMath::Clamp(Across - 6.f * FMath::Sign(AimSide), -Lim, Lim);
	OutEye += FVector(Uw.X, Uw.Y, 0.f) * (Want - Across);
	OutOrigin = OutEye - OutRifleRot.RotateVector(EyeL);
	OutCam = Sg == ESLSight::Scope ? OutOrigin + OutRifleRot.RotateVector(R.ScopeCam) : OutEye;
}

FVector ASLPlayerController::EyeFor(const FRotator& Aim, ESLSight Sg) const
{
	FQuat Q; FVector O, E, C;
	RigFor(Aim.Quaternion(), Sg, Q, O, E, C);
	return E;
}

void ASLPlayerController::ShooterPose(float AtT, ESLTrack Tr, float OYaw, float OPitch, ESLSight Sg, FVector& OutLoc, FRotator& OutRot, FTransform* OutRifle) const
{
	const ASLScene* S = Scene();
	if (!S) return;
	float Y = Yaw, P = Pitch;
	if (Tr != ESLTrack::Manual)
	{
		const FVector Tgt = Tr == ESLTrack::Head ? S->TargetHeadAt(AtT) : S->TargetBackAt(AtT);
		for (int32 k = 0; k < 4; ++k)
		{
			const FRotator R = (Tgt - EyeFor(FRotator(P, Y, 0.f), Sg)).Rotation();
			Y = R.Yaw + OYaw; P = R.Pitch + OPitch;
		}
	}
	// a rifleman at that window (or lying on a roof) can only swing so far either side of square to it
	const float Normal = S->Case.ShooterRig == TEXT("prone") ? S->Case.AimYaw : FMath::RadiansToDegrees(FMath::Atan2(S->Case.TsN.Y, S->Case.TsN.X));
	Y = Normal + FMath::Clamp(FMath::FindDeltaAngleDegrees(Normal, Y), -S->Case.AimYawLimit, S->Case.AimYawLimit);
	P = FMath::Clamp(P, S->Case.PitchMin, S->Case.PitchMax);
	OutRot = FRotator(P, Y, 0.f);
	FQuat Q; FVector Origin, Eye, CamPos;
	RigFor(OutRot.Quaternion(), Sg, Q, Origin, Eye, CamPos);
	OutLoc = CamPos;
	if (OutRifle) *OutRifle = FTransform(Q, Origin);
}

void ASLPlayerController::InspectRifle(int32 Which)
{
	ASLScene* S = Scene();
	if (!S || !S->RifleMesh) return;
	const FTransform X = S->RifleMesh->GetComponentTransform();
	static const FVector Offsets[] = {FVector(-48, 62, 14), FVector(-112, -34, 22), FVector(-30, 6, 70)};
	static const FVector Looks[] = {FVector(-50, 0, 0), FVector(-50, 0, 0), FVector(-48, 0, 0)};
	const int32 I = ((Which % 3) + 3) % 3;
	SetCam(ESLCam::Free);
	InspectIdx = I;
	FreePos = X.TransformPosition(Offsets[I]);
	const FRotator R = (X.TransformPosition(Looks[I]) - FreePos).Rotation();
	FreeYaw = R.Yaw; FreePitch = R.Pitch;
	FreeSpeed = 150.f;
}

int32 ASLPlayerController::NumFocus() const
{
	const ASLScene* S = Scene();
	return S && S->Case.Spots.Num() ? S->Case.Spots.Num() + 1 : 5;
}

float ASLPlayerController::FocusDist() const
{
	const ASLScene* S = Scene();
	if (S && S->Case.Spots.Num()) return OrbitFocus == 0 ? 1800.f : S->Case.Spots[FMath::Clamp(OrbitFocus - 1, 0, S->Case.Spots.Num() - 1)].DistCm;
	static const float Dists[] = {2600.f, 1500.f, 2600.f, 1800.f, 1800.f};
	return Dists[FMath::Clamp(OrbitFocus, 0, 4)];
}

FString ASLPlayerController::OrbitFocusName() const
{
	const ASLScene* S = Scene();
	if (S && S->Case.Spots.Num()) return OrbitFocus == 0 ? Tgt() : S->Case.Spots[FMath::Clamp(OrbitFocus - 1, 0, S->Case.Spots.Num() - 1)].Name;
	static const TCHAR* Names[] = {TEXT("the limousine"), TEXT("the sniper's window"), TEXT("the head-shot spot (Z313)"), TEXT("Zapruder's pedestal"), TEXT("the knoll fence")};
	return Names[FMath::Clamp(OrbitFocus, 0, 4)];
}

FVector ASLPlayerController::OrbitFocusPoint() const
{
	const ASLScene* S = Scene();
	if (!S) return FVector::ZeroVector;
	if (S->Case.Spots.Num() && OrbitFocus > 0)
	{
		const FSLSpot& Sp = S->Case.Spots[FMath::Clamp(OrbitFocus - 1, 0, S->Case.Spots.Num() - 1)];
		FVector P;
		if (!Sp.Who.IsEmpty())
			if (const ASLPerson* A = S->FindPerson(Sp.Who))
				if (A->LandmarkWorldAt(S->T, TEXT("head"), P)) return P;
		return Sp.Pos;
	}
	switch (OrbitFocus)
	{
	case 1: return S->Case.Muzzle;
	case 2: return S->TargetBackAt(S->Case.TAtFrame(313));
	case 3: return S->Case.bHasFilm ? S->Case.FilmCam : S->Case.ZapruderCam;
	case 4: return S->Case.KnollPoint;
	default: return S->TargetBackAt(S->T);
	}
}

float ASLPlayerController::ViewFov() const
{
	const ASLScene* S = Scene();
	if (IsScoped() && S)
	{
		// the scope circle spans 86% of the screen height and shows the scope's true field (18 ft at 100 yd)
		int32 VX = 16, VY = 9;
		GetViewportSize(VX, VY);
		const float Aspect = VY > 0 ? float(VX) / VY : 16.f / 9.f;
		const float VFov = S->Case.ScopeTrueFov / 0.86f;
		return FMath::RadiansToDegrees(2.f * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(VFov * 0.5f)) * Aspect));
	}
	if (IsIron() || IsDot()) return IronFov;
	switch (Cam)
	{
	case ESLCam::Zapruder: return ZoomFov > 0.f ? ZoomFov : (S ? S->Case.FilmFov : 26.f);
	case ESLCam::Witness:
		if (ZoomFov > 0.f) return ZoomFov;
		return (S && S->Case.Viewpoints.IsValidIndex(WitnessIdx)) ? S->Case.Viewpoints[WitnessIdx].Fov : 55.f;
	case ESLCam::Orbit: case ESLCam::Free: return 60.f;
	default: return 70.f;
	}
}

void ASLPlayerController::SetCam(ESLCam NewCam)
{
	const bool bWasGod = IsGod();
	if (NewCam == ESLCam::Free && PlayerCameraManager)
	{
		FreePos = PlayerCameraManager->GetCameraLocation();
		const FRotator R = PlayerCameraManager->GetCameraRotation();
		FreeYaw = R.Yaw; FreePitch = FMath::Clamp(R.Pitch, -89.f, 89.f);
		bGodFollow = false;
	}
	if (NewCam != Cam) { LookYaw = 0.f; LookPitch = 0.f; ZoomFov = 0.f; InspectIdx = -1; bFreeInit = false; }
	Cam = NewCam;
	bGodCarValid = false;
	if (NewCam == ESLCam::Orbit)
		if (const ASLScene* S = Scene())
		{
			OrbitFocus = 0;
			GodFrame(S->TargetBackAt(S->T), 2600.f, true, bWasGod);
		}
}

void ASLPlayerController::GodFrame(const FVector& Target, float Dist, bool bFollow, bool bKeepAngle)
{
	if (!bKeepAngle) { FreeYaw = OrbitYaw; FreePitch = OrbitPitch; }
	FreePos = Target - FRotator(FreePitch, FreeYaw, 0.f).Vector() * Dist;
	bGodFollow = bFollow;
	bGodCarValid = false;
	GodPivot = Target; GodPivotDist = Dist;
}

FVector ASLPlayerController::ViewPivot(float& OutDist) const
{
	const ASLScene* S = Scene();
	const FVector From = PlayerCameraManager ? PlayerCameraManager->GetCameraLocation() : FreePos;
	const FVector Dir = PlayerCameraManager ? PlayerCameraManager->GetCameraRotation().Vector() : FRotator(FreePitch, FreeYaw, 0.f).Vector();
	const float Far = 200000.f;
	float D = Far;
	FHitResult Hit;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(SLPivot), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, From + Dir * 20.f, From + Dir * Far, ECC_Visibility, QP)) D = Hit.Distance + 20.f;
	if (S)                                                   // the ground, which traces may not see
		for (float d = 50.f; d < D; d += FMath::Max(50.f, d * 0.02f))
		{
			const FVector Q = From + Dir * d;
			if (Q.Z < S->Case.GroundZ(Q.X, Q.Y)) { D = d; break; }
		}
	OutDist = D >= Far ? 2000.f : FMath::Max(D, 100.f);
	return From + Dir * OutDist;
}

bool ASLPlayerController::OverHudControl(float MX, float MY) const
{
	int32 VX, VY;
	GetViewportSize(VX, VY);
	FVector2D Min, Max;
	TimelineRect(VX, VY, Min, Max);
	if (MX > Min.X - 12 && MX < Max.X + 12 && MY > Min.Y - 30 && MY < Max.Y + 14) return true;
	if (LockApplies() && LockBoxRect(VX, VY, Min, Max) && MX >= Min.X - 4 && MX <= Max.X && MY >= Min.Y - 4 && MY <= Max.Y + 4) return true;
	const ASLScene* S = Scene();
	const int32 NB = S && S->Scenario >= 0 ? S->ActiveBullets().Num() : 0;
	for (int32 k = 0; k < NB; ++k)
		if (BulletBoxRect(VX, VY, k, NB, Min, Max) && MX >= Min.X - 4 && MX <= Max.X && MY >= Min.Y - 4 && MY <= Max.Y + 4) return true;
	return false;
}

void ASLPlayerController::ToggleLock()
{
	if (IsGod()) { bGodFollow = !bGodFollow; bGodCarValid = false; }
	else SetLock(!bLock);
}

void ASLPlayerController::SetLock(bool bOn)
{
	if (bOn == bLock) return;
	bLock = bOn;
	if (bOn)
	{
		Track = LockPoint;
		OffYaw = OffPitch = 0.f; LookYaw = LookPitch = 0.f;
		return;
	}
	// free look starts exactly where the view points now
	const FRotator Now = PlayerCameraManager ? PlayerCameraManager->GetCameraRotation() : GetControlRotation();
	Yaw = Now.Yaw; Pitch = Now.Pitch;
	FreeRot = FRotator(Now.Pitch, Now.Yaw, 0.f);
	Track = ESLTrack::Manual;
	bFreeInit = true;
}

bool ASLPlayerController::LockBoxRect(float W, float H, FVector2D& Min, FVector2D& Max)
{
	FVector2D BMin, BMax;
	BulletBoxRect(W, H, 0, 1, BMin, BMax);
	const float U = FMath::Clamp(H / 900.f, 0.8f, 2.2f);
	Min = FVector2D(14.f * U, BMin.Y - 42.f * U);
	Max = FVector2D(Min.X + 640.f * U, BMin.Y - 16.f * U);
	return true;
}

void ASLPlayerController::StepTime(float Seconds, bool bPause)
{
	if (ASLScene* S = Scene())
	{
		if (bPause) S->bPaused = true;
		S->SetTime(S->T + Seconds);
	}
}

void ASLPlayerController::TimelineRect(float W, float H, FVector2D& Min, FVector2D& Max)
{
	const float U = FMath::Clamp(H / 900.f, 0.8f, 2.2f);
	Min = FVector2D(70.f * U, H - 58.f * U);
	Max = FVector2D(W - 70.f * U, H - 40.f * U);
}

bool ASLPlayerController::BulletBoxRect(float W, float H, int32 I, int32 N, FVector2D& Min, FVector2D& Max)
{
	if (N <= 0 || I < 0 || I >= N) return false;
	FVector2D TMin, TMax;
	TimelineRect(W, H, TMin, TMax);
	const float U = FMath::Clamp(H / 900.f, 0.8f, 2.2f);
	const float Cell = (TMax.X - TMin.X) / N;
	Min = FVector2D(TMin.X + Cell * I, TMin.Y - 70.f * U);
	Max = FVector2D(Min.X + Cell - 12.f * U, TMin.Y - 46.f * U);
	return true;
}

void ASLPlayerController::ToggleBullet(int32 I)
{
	ASLScene* S = Scene();
	if (!S) return;
	const TArray<int32> Ids = S->ActiveBullets();
	if (!Ids.IsValidIndex(I)) return;
	FSLDocShot& D = S->DocShots[Ids[I]];
	if (!S->bShowTrails) { S->bShowTrails = true; D.bShow = true; }   // all paths were off: turning one on shows it
	else D.bShow = !D.bShow;
}

TArray<float> ASLPlayerController::KeyTimes() const
{
	TArray<float> F;
	const ASLScene* S = Scene();
	if (!S) return F;
	for (const FSLEventDef& E : S->Case.Events) if (S->Case.EventTimed(E)) F.AddUnique(S->Case.EventT(E));
	for (const FSLDocShot& D : S->DocShots)
		if (D.Scenario == S->Scenario && !D.bUndetermined) F.AddUnique(S->Case.bStage ? D.TFire : D.TImpact);
	F.Sort();
	return F;
}

bool ASLPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	if (Params.Key == EKeys::MouseX) { MouseDX += Params.AmountDepressed; return true; }
	if (Params.Key == EKeys::MouseY) { MouseDY += Params.AmountDepressed; return true; }
	if (Params.Event == IE_Pressed)
	{
		// runs before the viewport takes the capture for this press
		if (Params.Key == EKeys::LeftMouseButton || Params.Key == EKeys::RightMouseButton || Params.Key == EKeys::MiddleMouseButton)
			if (UGameViewportClient* GV = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
			{
				float MX = -1.f, MY = -1.f;
				GetMousePosition(MX, MY);
				GV->SetHideCursorDuringCapture(Params.Key != EKeys::LeftMouseButton || (IsGod() && !OverHudControl(MX, MY)));
			}
		Held.Add(Params.Key);
		HandlePress(Params.Key);
	}
	else if (Params.Event == IE_Released)
	{
		Held.Remove(Params.Key);
		if (Params.Key == EKeys::LeftMouseButton) { bScrubbing = false; bGodDrag = false; }
	}
	return Super::InputKey(Params);
}

void ASLPlayerController::HandlePress(const FKey& Key)
{
	ASLScene* S = Scene();
	if (!S) return;
	const TArray<float>& Speeds = S->Case.Rates;
	const float Frame = S->Case.Step();
	if (Key == EKeys::LeftMouseButton)
	{
		float MX, MY;
		int32 VX, VY;
		GetViewportSize(VX, VY);
		if (!GetMousePosition(MX, MY)) return;
		FVector2D Ln, Lx;
		if (LockApplies() && LockBoxRect(VX, VY, Ln, Lx) && MX >= Ln.X - 4 && MX <= Lx.X && MY >= Ln.Y - 4 && MY <= Lx.Y + 4) { ToggleLock(); return; }
		const int32 NB = S->Scenario >= 0 ? S->ActiveBullets().Num() : 0;
		for (int32 k = 0; k < NB; ++k)
		{
			FVector2D Bn, Bx;
			if (BulletBoxRect(VX, VY, k, NB, Bn, Bx) && MX >= Bn.X - 4 && MX <= Bx.X && MY >= Bn.Y - 4 && MY <= Bx.Y + 4) { ToggleBullet(k); return; }
		}
		FVector2D Min, Max;
		TimelineRect(VX, VY, Min, Max);
		if (MX > Min.X - 12 && MX < Max.X + 12 && MY > Min.Y - 30 && MY < Max.Y + 14) bScrubbing = true;
		else if (IsGod()) { bGodDrag = true; GodPivot = ViewPivot(GodPivotDist); }       // drag on the scene: move / Alt-orbit
	}
	else if (Key == EKeys::MiddleMouseButton && IsGod()) GodPivot = ViewPivot(GodPivotDist);
	else if (Key == EKeys::SpaceBar)
	{
		if (S->bPaused && S->Rate > 0.f && S->T >= S->Case.TEnd() - 0.01f) S->SetTime(S->StartT);
		if (S->bPaused && S->Rate < 0.f && S->T <= S->Case.TStart() + 0.01f) S->Rate = -S->Rate;
		S->bPaused = !S->bPaused;
	}
	else if (Key == EKeys::LeftBracket || Key == EKeys::RightBracket)
	{
		const float Mag = FMath::Abs(S->Rate), Sign = S->Rate < 0.f ? -1.f : 1.f;
		int32 i = FMath::Max(0, Speeds.IndexOfByPredicate([](float V) { return FMath::IsNearlyEqual(V, 1.f); }));
		for (int32 k = 0; k < Speeds.Num(); ++k) if (FMath::IsNearlyEqual(Mag, Speeds[k])) i = k;
		i = FMath::Clamp(i + (Key == EKeys::RightBracket ? 1 : -1), 0, Speeds.Num() - 1);
		S->Rate = Speeds[i] * Sign;
	}
	else if (Key == EKeys::R || Key == EKeys::BackSpace) { S->Rate = -S->Rate; S->bPaused = false; }
	else if (Key == EKeys::Left) StepTime(Ctrl() ? -5.f : (Shift() ? -1.f : -Frame), !Ctrl() && !Shift());
	else if (Key == EKeys::Right) StepTime(Ctrl() ? 5.f : (Shift() ? 1.f : Frame), !Ctrl() && !Shift());
	else if (Key == EKeys::Up) StepTime(1.f, false);
	else if (Key == EKeys::Down) StepTime(-1.f, false);
	else if (Key == EKeys::PageUp) StepTime(5.f, false);
	else if (Key == EKeys::PageDown) StepTime(-5.f, false);
	else if (Key == EKeys::Home) S->SetTime(S->Case.TStart());
	else if (Key == EKeys::End) S->SetTime(S->Case.TEnd());
	else if (Key == EKeys::J)
	{
		const TArray<float> F = KeyTimes();
		const float Now = S->T, Tol = 0.5f * S->Case.Step();
		float Pick = Now;
		if (Shift()) { for (int32 i = F.Num() - 1; i >= 0; --i) if (F[i] < Now - Tol) { Pick = F[i]; break; } }
		else { for (float f : F) if (f > Now + Tol) { Pick = f; break; } }
		S->bPaused = true;
		S->SetTime(Pick);
	}
	else if (Shift() && (Key == EKeys::One || Key == EKeys::Two || Key == EKeys::Three || Key == EKeys::Four || Key == EKeys::Five
		|| Key == EKeys::Six || Key == EKeys::Seven || Key == EKeys::Eight || Key == EKeys::Nine || Key == EKeys::Zero))
	{
		static const FKey Num[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero};
		for (int32 k = 0; k < 10; ++k) if (Key == Num[k]) ToggleBullet(k);
	}
	else if (Key == EKeys::One) SetCam(ESLCam::Shooter);
	else if (Key == EKeys::Two) SetCam(ESLCam::Zapruder);
	else if (Key == EKeys::Three) SetCam(ESLCam::Orbit);
	else if (Key == EKeys::Four) SetCam(ESLCam::Free);
	else if (Key == EKeys::Five)
	{
		if (Cam == ESLCam::Witness && S->Case.Viewpoints.Num()) { WitnessIdx = (WitnessIdx + 1) % S->Case.Viewpoints.Num(); LookYaw = LookPitch = 0.f; ZoomFov = 0.f; }
		SetCam(ESLCam::Witness);
	}
	else if (Key == EKeys::Z) NextSight();
	else if (Key == EKeys::I) InspectRifle(Cam == ESLCam::Free && InspectIdx >= 0 ? InspectIdx + 1 : 0);
	else if (Key == EKeys::T)
	{
		LockPoint = LockPoint == ESLTrack::Head ? ESLTrack::Back : ESLTrack::Head;
		OffYaw = OffPitch = 0.f; LookYaw = LookPitch = 0.f;
		if (bLock) Track = LockPoint; else SetLock(true);
	}
	else if (Key == EKeys::K) ToggleLock();
	else if (Key == EKeys::O)
	{
		OrbitFocus = (OrbitFocus + 1) % NumFocus();
		if (!IsGod()) SetCam(ESLCam::Orbit);
		GodFrame(OrbitFocusPoint(), FocusDist(), OrbitFocus == 0, true);
	}
	else if (Key == EKeys::F)
	{
		if (!IsGod()) SetCam(ESLCam::Orbit);
		else { OrbitFocus = 0; GodFrame(S->TargetBackAt(S->T), 2200.f, true, true); }
	}
	else if (Key == EKeys::P) SetPip(!bPip);
	else if (Key == EKeys::V)
	{
		const int32 N = S->Case.Scenarios.Num();
		S->Scenario = S->Scenario + 1 >= N ? -1 : S->Scenario + 1;
	}
	else if (Key == EKeys::Y) S->bShowSurvey = !S->bShowSurvey;
	else if (Key == EKeys::G) S->bShowTrails = !S->bShowTrails;
	else if (Key == EKeys::L) S->bShowLabels = !S->bShowLabels;
	else if (Key == EKeys::Tab)
	{
		NotesPage = (NotesPage + 1) % 3;
		if (NotesPage == 1 && S->Scenario < 0) NotesPage = 2;   // no reconstruction shown: no shots page
	}
	else if (Key == EKeys::F1 || Key == EKeys::H) bHelp = !bHelp;
	else if (Key == EKeys::MouseScrollUp || Key == EKeys::MouseScrollDown)
	{
		const bool bIn = Key == EKeys::MouseScrollUp;
		float MX, MY;
		int32 VX, VY;
		GetViewportSize(VX, VY);
		FVector2D Min, Max;
		TimelineRect(VX, VY, Min, Max);
		if (GetMousePosition(MX, MY) && MY > Min.Y - 40 && MY < Max.Y + 30)
		{
			const float A = FMath::Clamp((MX - Min.X) / FMath::Max(Max.X - Min.X, 1.f), 0.f, 1.f);
			const float At = FMath::Lerp(TlV0, TlV1, A);
			const float Full = S->Case.TEnd() - S->Case.TStart();
			const float Span = FMath::Clamp((TlV1 - TlV0) * (bIn ? 0.8f : 1.25f), FMath::Min(2.f, Full), Full);
			TlV0 = FMath::Clamp(At - A * Span, S->Case.TStart(), S->Case.TEnd() - Span);
			TlV1 = TlV0 + Span;
			return;
		}
		if (IsIron() || IsDot()) IronFov = FMath::Clamp(IronFov * (bIn ? 0.85f : 1.18f), 5.f, 48.f);
		else if (IsGod())
		{
			if (Held.Contains(EKeys::RightMouseButton)) FreeSpeed = FMath::Clamp(FreeSpeed * (bIn ? 1.25f : 0.8f), 50.f, 30000.f);
			else
			{
				// in or out along the view, a step proportional to how far away the thing in the middle is
				float D;
				ViewPivot(D);
				const float Step = FMath::Clamp(D * 0.15f, 25.f, 20000.f);
				FreePos += FRotator(FreePitch, FreeYaw, 0.f).Vector() * (bIn ? Step : -Step);
			}
		}
		else if (Cam == ESLCam::Zapruder || Cam == ESLCam::Witness) ZoomFov = FMath::Clamp((ZoomFov > 0.f ? ZoomFov : ViewFov()) * (bIn ? 0.85f : 1.18f), 4.f, 100.f);
	}
	else if (Key == EKeys::Escape) ConsoleCommand(TEXT("quit"));
}

void ASLPlayerController::FireRifle()
{
	ASLScene* S = Scene();
	if (!S || S->bPaused || !S->CanFire()) return;
	FVector Loc; FRotator Rot;
	ShooterPose(S->T, Track, OffYaw, OffPitch, Sight, Loc, Rot);
	const FVector Eye = Loc, Dir = Rot.Vector();
	FHitResult Hit;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(SLAim), true);
	float D = 30000.f;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Eye + Dir * 100.f, Eye + Dir * 40000.f, ECC_Visibility, QP)) D = FMath::Max(1500.f, Hit.Distance + 100.f);
	for (float d = 1000.f; d < D; d += 100.f)
	{
		const FVector Q = Eye + Dir * d;
		if (Q.Z < S->Case.GroundZ(Q.X, Q.Y)) { D = d; break; }
	}
	D = FMath::Min(D, S->RayToMotorcadeOrPeople(Eye, Dir, D));
	FVector AimPt = Eye + Dir * D;
	const float V0 = S->Case.MuzzleVelFps * 30.48f;
	const float Dm = FVector::Distance(AimPt, S->Case.Muzzle);
	const float Tof = (FMath::Exp(S->Case.DragPerCm * Dm) - 1.f) / (S->Case.DragPerCm * V0);
	AimPt.Z += 0.5f * 980.665f * Tof * Tof;
	S->Fire(S->Case.Muzzle, (AimPt - S->Case.Muzzle).GetSafeNormal());
}

void ASLPlayerController::AimAtFrame(float Frame, bool bHead)
{
	ASLScene* S = Scene();
	if (!S) return;
	const FVector Dir = S->LeadAim(S->Case.Muzzle, S->Case.TAtFrame(Frame), bHead);
	const FVector Target = S->Case.Muzzle + Dir * 5000.f;
	SetLock(false);
	Track = ESLTrack::Manual;
	for (int32 k = 0; k < 4; ++k)
	{
		const FRotator R = (Target - EyeFor(FRotator(Pitch, Yaw, 0.f), Sight)).Rotation();
		Yaw = R.Yaw; Pitch = R.Pitch;
	}
}

void ASLPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	ASLScene* S = Scene();
	APawn* P = GetPawn();
	if (!S || !P || !S->bLoaded) return;
	if (!bViewInit)
	{
		bViewInit = true;
		Sight = AvailableSights()[0];
		Yaw = S->Case.AimYaw - (S->Case.bStage ? 0.f : 8.f); Pitch = S->Case.bStage ? -2.f : -24.f;
		FreePos = S->Case.Muzzle + FVector(-3000, 4000, 2500);
		if (S->Case.bStage)
		{
			// a stage case's timeline runs for hours: open on the minutes around the start, wheel out for the rest
			TlV0 = FMath::Max(S->Case.TStart(), S->T - 240.f);
			TlV1 = FMath::Min(S->Case.TEnd(), TlV0 + 480.f);
		}
	}
	const float Sens = 0.07f * (ViewFov() / 70.f);
	const bool bLook = Held.Contains(EKeys::RightMouseButton);         // only a right drag looks or orbits
	const float DX = bLook ? MouseDX * Sens : 0.f, DY = bLook ? MouseDY * Sens : 0.f;
	const float RawX = MouseDX, RawY = MouseDY;
	MouseDX = MouseDY = 0.f;
	const float T = S->T;

	// timeline scrubbing
	if (bScrubbing && Held.Contains(EKeys::LeftMouseButton))
	{
		float MX, MY;
		int32 VX, VY;
		GetViewportSize(VX, VY);
		FVector2D Min, Max;
		TimelineRect(VX, VY, Min, Max);
		if (GetMousePosition(MX, MY))
		{
			const float A = FMath::Clamp((MX - Min.X) / FMath::Max(Max.X - Min.X, 1.f), 0.f, 1.f);
			S->bPaused = true;
			S->SetTime(FMath::Lerp(TlV0, TlV1, A));
		}
	}

	{
		const float Span = TlV1 - TlV0;
		if (!bScrubbing && (T > TlV1 || T < TlV0))
		{
			TlV0 = FMath::Clamp(T - Span * 0.25f, S->Case.TStart(), FMath::Max(S->Case.TStart(), S->Case.TEnd() - Span));
			TlV1 = TlV0 + Span;
		}
	}
	FVector Loc = P->GetActorLocation();
	FRotator Rot = P->GetActorRotation();
	FTransform RifleX = FTransform::Identity;
	bool bRifleSet = false;
	switch (Cam)
	{
	case ESLCam::Shooter:
		if (!bLock && !bFreeInit)
		{
			// came into this view unlocked: start from where the lock would point
			FVector L0; FRotator R0;
			ShooterPose(T, LockPoint, 0.f, 0.f, Sight, L0, R0);
			Yaw = R0.Yaw; Pitch = R0.Pitch; bFreeInit = true;
		}
		if (!bLock) Track = ESLTrack::Manual;
		if (Track == ESLTrack::Manual) { Yaw += DX; Pitch += DY; }
		else { OffYaw += DX; OffPitch += DY; }
		ShooterPose(T, Track, OffYaw, OffPitch, Sight, Loc, Rot, &RifleX);
		if (Track == ESLTrack::Manual) { Yaw = Rot.Yaw; Pitch = Rot.Pitch; }
		bRifleSet = true;
		break;
	case ESLCam::Zapruder:
	{
		Loc = S->Case.bHasFilm ? S->Case.FilmCam : S->Case.ZapruderCam;
		FVector Aim = S->TargetHeadAt(T);                                   // the camera followed the target
		if (!S->Case.FilmLookWho.IsEmpty())
			if (const ASLPerson* A = S->FindPerson(S->Case.FilmLookWho)) A->LandmarkWorldAt(T, TEXT("head"), Aim);
		const FRotator Base = (Aim - Loc).Rotation();
		if (bLock)
		{
			LookYaw += DX; LookPitch = FMath::Clamp(LookPitch + DY, -40.f, 40.f);
			Rot = FRotator(Base.Pitch + LookPitch, Base.Yaw + LookYaw, 0.f);
		}
		else
		{
			if (!bFreeInit) { FreeRot = FRotator(Base.Pitch + LookPitch, Base.Yaw + LookYaw, 0.f); bFreeInit = true; }
			FreeRot.Yaw += DX; FreeRot.Pitch = FMath::Clamp(FreeRot.Pitch + DY, -85.f, 85.f);
			Rot = FreeRot;
		}
		break;
	}
	case ESLCam::Orbit:
	case ESLCam::Free:
	{
		// riding along with the car: move by however far it moved since the last frame (also when scrubbing)
		const FVector Car = S->TargetBackAt(T);
		if (bGodFollow && bGodCarValid) { FreePos += Car - GodCarPrev; GodPivot += Car - GodCarPrev; }
		GodCarPrev = Car; bGodCarValid = true;
		const bool bRMB = Held.Contains(EKeys::RightMouseButton), bMMB = Held.Contains(EKeys::MiddleMouseButton);
		const bool bLMB = bGodDrag && Held.Contains(EKeys::LeftMouseButton);
		const bool bAlt = Held.Contains(EKeys::LeftAlt) || Held.Contains(EKeys::RightAlt);
		const float LookK = Sens * 1.3f;                                       // degrees per mouse count
		FRotator R(FreePitch, FreeYaw, 0.f);
		const FVector Right = FRotationMatrix(R).GetUnitAxis(EAxis::Y), Up = FRotationMatrix(R).GetUnitAxis(EAxis::Z);
		if (bRMB) { FreeYaw += RawX * LookK; FreePitch = FMath::Clamp(FreePitch + RawY * LookK, -89.f, 89.f); }
		else if (bMMB)
		{
			const float K = FMath::Max(GodPivotDist, 200.f) * 0.0015f;
			FreePos += Right * (RawX * K) + Up * (RawY * K);
		}
		else if (bLMB && bAlt)
		{
			FreeYaw += RawX * LookK; FreePitch = FMath::Clamp(FreePitch + RawY * LookK, -89.f, 89.f);
			FreePos = GodPivot - FRotator(FreePitch, FreeYaw, 0.f).Vector() * GodPivotDist;
		}
		else if (bLMB)
		{
			FreeYaw += RawX * LookK;
			FreePos += FRotator(0.f, FreeYaw, 0.f).Vector() * (RawY * FMath::Max(FreeSpeed, 300.f) * 0.004f);
		}
		R = FRotator(FreePitch, FreeYaw, 0.f);
		FVector Mv = FVector::ZeroVector;
		if (Held.Contains(EKeys::W)) Mv += R.Vector();
		if (Held.Contains(EKeys::S)) Mv -= R.Vector();
		if (Held.Contains(EKeys::D)) Mv += FRotationMatrix(R).GetUnitAxis(EAxis::Y);
		if (Held.Contains(EKeys::A)) Mv -= FRotationMatrix(R).GetUnitAxis(EAxis::Y);
		if (Held.Contains(EKeys::E)) Mv += FVector::UpVector;
		if (Held.Contains(EKeys::Q)) Mv -= FVector::UpVector;
		FreePos += Mv.GetSafeNormal() * FreeSpeed * (Shift() ? 4.f : 1.f) * DeltaTime;
		Loc = FreePos;
		Rot = R;
		break;
	}
	case ESLCam::Witness:
	{
		if (!S->Case.Viewpoints.IsValidIndex(WitnessIdx)) break;
		const FSLViewpoint& V = S->Case.Viewpoints[WitnessIdx];
		Loc = V.bEyeOnTarget ? S->TargetHeadAt(T) + FVector(0, 0, 4) : V.Eye;
		if (!V.EyeWho.IsEmpty())
			if (const ASLPerson* A = S->FindPerson(V.EyeWho)) A->LandmarkWorldAt(T, TEXT("eyes"), Loc);
		FVector LookAt = S->Case.bStage ? S->TargetHeadAt(T) : S->TargetBackAt(T);
		if (V.Look == TEXT("window") || V.Look == TEXT("muzzle")) LookAt = S->Case.Muzzle;
		else if (V.Look == TEXT("knoll")) LookAt = S->Case.KnollPoint;
		else if (V.Look == TEXT("point")) LookAt = V.LookAt;
		else if (V.Look == TEXT("person"))
		{
			if (const ASLPerson* A = S->FindPerson(V.LookWho)) A->LandmarkWorldAt(T, TEXT("head"), LookAt);
		}
		const FRotator Base = (LookAt - Loc).Rotation();
		if (bLock)
		{
			LookYaw += DX; LookPitch = FMath::Clamp(LookPitch + DY, -80.f, 80.f);
			Rot = FRotator(Base.Pitch + LookPitch, Base.Yaw + LookYaw, 0.f);
		}
		else
		{
			if (!bFreeInit) { FreeRot = FRotator(Base.Pitch + LookPitch, Base.Yaw + LookYaw, 0.f); bFreeInit = true; }
			FreeRot.Yaw += DX; FreeRot.Pitch = FMath::Clamp(FreeRot.Pitch + DY, -85.f, 85.f);
			Rot = FreeRot;
		}
		break;
	}
	default: break;
	}
	P->SetActorLocationAndRotation(Loc, Rot);
	SetControlRotation(Rot);
	if (!bRifleSet)
	{
		FVector RL; FRotator RR;
		ShooterPose(T, LockPoint, 0.f, 0.f, RealSight(), RL, RR, &RifleX);
	}
	S->SetRifleTransform(RifleX);
	if (ASLViewer* V = Cast<ASLViewer>(P))
	{
		V->Camera->SetFieldOfView(ViewFov());
		V->HeadFill->SetVisibility(Cam == ESLCam::Shooter);
		{
			FPostProcessSettings& PPS = V->Camera->PostProcessSettings;
			const bool bIronDof = IsIron() || (Cam == ESLCam::Shooter && Sight == ESLSight::Eye);
			// a daylight human eye: ~3 mm pupil (about f/13.5 at this lens), focused on the front blade (~80 cm):
			// the parts at the eye blur heavily, the rear notch and the street only slightly
			PPS.bOverride_DepthOfFieldFocalDistance = bIronDof; PPS.DepthOfFieldFocalDistance = 80.f;
			PPS.bOverride_DepthOfFieldFstop = bIronDof; PPS.DepthOfFieldFstop = 13.5f;
			PPS.bOverride_DepthOfFieldSensorWidth = bIronDof; PPS.DepthOfFieldSensorWidth = 36.f;
			V->Camera->PostProcessBlendWeight = 1.f;
		}
		if (bPip && Cam != ESLCam::Shooter)
		{
			FVector PL; FRotator PR;
			const ESLSight PipSight = RealSight();
			ShooterPose(T, LockPoint, 0.f, 0.f, PipSight, PL, PR);
			V->Pip->SetWorldLocationAndRotation(PL, PR);
			V->Pip->FOVAngle = PipSight == ESLSight::Scope ? S->Case.ScopeTrueFov / 0.94f : 30.f;
			V->Pip->bCaptureEveryFrame = true;
			if (S->ShooterPerson) V->Pip->HiddenActors.AddUnique(S->ShooterPerson);
			// a real scope shows no shot paths: keep the debug line batchers out of the inset
			for (UWorld::ELineBatcherType LT : {UWorld::ELineBatcherType::World, UWorld::ELineBatcherType::WorldPersistent, UWorld::ELineBatcherType::Foreground})
				if (ULineBatchComponent* LB = GetWorld()->GetLineBatcher(LT)) V->Pip->HideComponent(LB);
		}
		else V->Pip->bCaptureEveryFrame = false;
	}
	// riding in his seat, his own body would fill the view
	const bool bInSeat = Cam == ESLCam::Witness && S->Case.Viewpoints.IsValidIndex(WitnessIdx) && S->Case.Viewpoints[WitnessIdx].bEyeOnTarget;
	if (S->Limo())
		for (ASLPerson* O : S->Limo()->Occupants)
			if (O->bTarget) O->SetActorHiddenInGame(bInSeat);
	// the shooter's own body would fill the shooter's view; so would a witness's, riding in their eyes
	const FString RideWho = Cam == ESLCam::Witness && S->Case.Viewpoints.IsValidIndex(WitnessIdx) ? S->Case.Viewpoints[WitnessIdx].EyeWho : FString();
	for (ASLPerson* A : S->Bystanders)
		if (A && A->IsTracked())
			A->SetViewerHidden((A == S->ShooterPerson && Cam == ESLCam::Shooter) || (!RideWho.IsEmpty() && A->Who == RideWho));
}

// ------------------------------------------------------------------------------------------------ HUD

void ASLHUD::Panel(float X, float Y, float W, float H, float Alpha)
{
	FCanvasTileItem Tile(FVector2D(X, Y), FVector2D(W, H), FLinearColor(0.f, 0.f, 0.f, Alpha));
	Tile.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Tile);
}

void ASLHUD::Rect(float X, float Y, float W, float H, const FLinearColor& C)
{
	FCanvasTileItem Tile(FVector2D(X, Y), FVector2D(W, H), C);
	Tile.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Tile);
}

float ASLHUD::Line(const FString& S, float X, float Y, const FLinearColor& C, float Scale, bool bBig)
{
	UFont* Font = bBig ? GEngine->GetMediumFont() : GEngine->GetSmallFont();
	FCanvasTextItem Txt(FVector2D(X, Y), FText::FromString(S), Font, C);
	Txt.Scale = FVector2D(UI * Scale);
	Txt.EnableShadow(FLinearColor(0, 0, 0, 0.8f));
	Canvas->DrawItem(Txt);
	return Y + Font->GetMaxCharHeight() * UI * Scale + 3.f * UI;
}

void ASLHUD::ScopeMask(const FVector2D& C, float R, const FVector2D& BoxMin, const FVector2D& BoxMax)
{
	// black between the scope circle and the box edges
	const int32 Segs = 96;
	TArray<FCanvasUVTri> Tris;
	auto Edge = [&](float A)
	{
		const FVector2D D(FMath::Cos(A), FMath::Sin(A));
		float T = 1e9f;
		if (D.X > 1e-4f) T = FMath::Min(T, (BoxMax.X - C.X) / D.X);
		if (D.X < -1e-4f) T = FMath::Min(T, (BoxMin.X - C.X) / D.X);
		if (D.Y > 1e-4f) T = FMath::Min(T, (BoxMax.Y - C.Y) / D.Y);
		if (D.Y < -1e-4f) T = FMath::Min(T, (BoxMin.Y - C.Y) / D.Y);
		return C + D * T;
	};
	for (int32 i = 0; i < Segs; ++i)
	{
		const float A0 = 2.f * PI * i / Segs, A1 = 2.f * PI * (i + 1) / Segs;
		const FVector2D P0 = C + FVector2D(FMath::Cos(A0), FMath::Sin(A0)) * R, P1 = C + FVector2D(FMath::Cos(A1), FMath::Sin(A1)) * R;
		const FVector2D Q0 = Edge(A0), Q1 = Edge(A1), QM = Edge((A0 + A1) * 0.5f);
		auto Tri = [&](FVector2D a, FVector2D b, FVector2D c)
		{
			FCanvasUVTri T; T.V0_Pos = a; T.V1_Pos = b; T.V2_Pos = c; T.V0_Color = T.V1_Color = T.V2_Color = FLinearColor::Black;
			Tris.Add(T);
		};
		Tri(P0, Q0, QM); Tri(P0, QM, P1); Tri(P1, QM, Q1);
	}
	FCanvasTriangleItem Fan(Tris, GWhiteTexture);
	Canvas->DrawItem(Fan);
	const FLinearColor Ret(0.02f, 0.02f, 0.02f, 1.f);
	FCanvasLineItem L1(FVector2D(C.X - R, C.Y), FVector2D(C.X + R, C.Y)); L1.SetColor(Ret); L1.LineThickness = 1.6f; Canvas->DrawItem(L1);
	FCanvasLineItem L2(FVector2D(C.X, C.Y - R), FVector2D(C.X, C.Y + R)); L2.SetColor(Ret); L2.LineThickness = 1.6f; Canvas->DrawItem(L2);
}

void ASLHUD::DrawTimeline(ASLPlayerController* PC, ASLScene* S)
{
	const FSLCase& C = S->Case;
	FVector2D Min, Max;
	ASLPlayerController::TimelineRect(Canvas->ClipX, Canvas->ClipY, Min, Max);
	const float T0 = PC->TlV0, T1 = PC->TlV1, H = Max.Y - Min.Y;
	auto X = [&](float t) { return FMath::Clamp(Min.X + (t - T0) / FMath::Max(T1 - T0, 0.01f) * (Max.X - Min.X), Min.X, Max.X); };
	auto In = [&](float t) { return t >= T0 - 0.001f && t <= T1 + 0.001f; };
	Panel(Min.X - 60.f * UI, Min.Y - 38.f * UI, (Max.X - Min.X) + 120.f * UI, H + 70.f * UI, 0.62f);
	if (!C.bStage)
	{
		// the span the Zapruder film covers (Z133-Z486)
		Rect(X(C.TAtFrame(133)), Min.Y, X(C.TAtFrame(486)) - X(C.TAtFrame(133)), H, FLinearColor(0.32f, 0.30f, 0.22f, 0.85f));
	}
	for (const FSLSpan& Sp : C.Spans)
		if (Sp.T1 >= T0 && Sp.T0 <= T1) Rect(X(Sp.T0), Min.Y, FMath::Max(1.f, X(Sp.T1) - X(Sp.T0)), H, Sp.Color);
	Rect(Min.X, Min.Y + H * 0.42f, Max.X - Min.X, H * 0.16f, FLinearColor(0.6f, 0.6f, 0.6f, 0.7f));
	// active reconstruction: shot windows and impacts
	if (S->Scenario >= 0)
		for (const FSLDocShot& D : S->DocShots)
		{
			const float TM = C.bStage ? D.TFire : D.TImpact;
			if (D.Scenario != S->Scenario || D.bUndetermined || !In(TM)) continue;
			const float Dim = D.bShow && S->bShowTrails ? 1.f : 0.35f;
			if (D.bBand) Rect(X(C.TAtFrame(D.Band0)), Min.Y - 2.f, FMath::Max(2.f, X(C.TAtFrame(D.Band1)) - X(C.TAtFrame(D.Band0))), H + 4.f, FLinearColor(0.9f, 0.15f, 0.1f, 0.45f * Dim));
			const float XI = X(TM);
			Rect(XI - 1.5f * UI, Min.Y - 6.f * UI, 3.f * UI, H + 12.f * UI, FLinearColor(1.f, 0.2f, 0.15f, 0.95f * Dim));
		}
	// clock ticks (finer when zoomed in)
	if (!C.bStage)
	{
		const float Step = (T1 - T0) <= 12.f ? 1.f : ((T1 - T0) <= 45.f ? 5.f : 10.f);
		for (float t = FMath::CeilToFloat(T0 / Step) * Step; t <= T1; t += Step)
		{
			const int32 Sec = FMath::FloorToInt(1800.f + t);
			Rect(X(t), Max.Y, 1.f, 5.f * UI, FLinearColor(0.8f, 0.8f, 0.8f, 0.8f));
			Line(FString::Printf(TEXT("12:%02d:%02d"), Sec / 60, Sec % 60), X(t) - 22.f * UI, Max.Y + 4.f * UI, FLinearColor(0.75f, 0.75f, 0.75f), 0.75f);
		}
	}
	else
	{
		// on round clock times
		static const float Steps[] = {1.f, 2.f, 5.f, 10.f, 15.f, 30.f, 60.f, 120.f, 300.f, 600.f, 900.f, 1800.f, 3600.f};
		float Step = 3600.f;
		for (float St : Steps) if ((T1 - T0) / St <= 12.f) { Step = St; break; }
		for (double c = FMath::CeilToDouble((C.Clock0 + T0) / Step) * Step; c <= C.Clock0 + T1 + 1e-3; c += Step)
		{
			const float t = float(c - C.Clock0);
			const int32 W = FMath::FloorToInt(FMath::Fmod(c + 86400.0 * 4, 86400.0) + 1e-3);
			const int32 H24 = W / 3600, H12 = H24 % 12 == 0 ? 12 : H24 % 12;
			const FString Lb = Step >= 60.f ? FString::Printf(TEXT("%d:%02d"), H12, (W / 60) % 60) : FString::Printf(TEXT("%d:%02d:%02d"), H12, (W / 60) % 60, W % 60);
			Rect(X(t), Max.Y, 1.f, 5.f * UI, FLinearColor(0.8f, 0.8f, 0.8f, 0.8f));
			Line(Lb, X(t) - 18.f * UI, Max.Y + 4.f * UI, FLinearColor(0.75f, 0.75f, 0.75f), 0.75f);
		}
	}
	// documented moments
	int32 Row = 0;
	for (const FSLEventDef& E : C.Events)
	{
		if (!C.EventTimed(E) || !In(C.EventT(E))) continue;
		const float XE = X(C.EventT(E));
		Rect(XE - 0.5f, Min.Y, 1.5f, H, FLinearColor(1.f, 1.f, 1.f, 0.85f));
		if (C.bStage)
		{
			// the main moments get a short label; zoomed in, all of them
			if (E.Kind == TEXT("key") || (T1 - T0) <= 40.f)
			{
				const FString Short = E.Clock.IsEmpty() ? C.ClockAt(C.EventT(E)) : E.Clock;
				Line(Fit(Short + TEXT(" ") + E.Text, 150.f * UI, 0.7f), XE - 10.f * UI, Min.Y - (Row % 2 ? 30.f : 19.f) * UI, FLinearColor(1, 0.92f, 0.7f), 0.7f);
				++Row;
			}
			continue;
		}
		const bool bLabel = (T1 - T0) <= 15.f || E.Frame == 133 || E.Frame == 166 || E.Frame == 186 || E.Frame == 210 || E.Frame == 225 || E.Frame == 255 || E.Frame == 313 || E.Frame == 486;
		if (bLabel) { Line(FString::Printf(TEXT("Z%d"), E.Frame), XE - 10.f * UI, Min.Y - (Row % 2 ? 30.f : 19.f) * UI, FLinearColor(1, 0.92f, 0.7f), 0.75f); ++Row; }
	}
	// visible range label and playhead
	{
		const float Sp = T1 - T0;
		const FString Shown = Sp > 5400.f ? FString::Printf(TEXT("%.1f h"), Sp / 3600.f) : (Sp > 150.f ? FString::Printf(TEXT("%.0f min"), Sp / 60.f) : FString::Printf(TEXT("%.0f s"), Sp));
		Line(FString::Printf(TEXT("showing %s  (wheel over the bar to zoom)"), *Shown), Min.X, Min.Y - 34.f * UI, FLinearColor(0.6f, 0.6f, 0.6f), 0.7f);
	}
	const float XP = X(S->T);
	Rect(XP - 1.5f * UI, Min.Y - 8.f * UI, 3.f * UI, H + 16.f * UI, FLinearColor(0.35f, 0.85f, 1.f, 1.f));
	Rect(XP - 6.f * UI, Min.Y - 17.f * UI, 12.f * UI, 10.f * UI, FLinearColor(0.35f, 0.85f, 1.f, 1.f));          // grab handle
	// hovering: where a click or drag would put the playhead
	float MX, MY;
	if (PC->GetMousePosition(MX, MY) && MX > Min.X - 12.f && MX < Max.X + 12.f && MY > Min.Y - 30.f * UI && MY < Max.Y + 14.f * UI)
	{
		const float Th = FMath::Lerp(T0, T1, FMath::Clamp((MX - Min.X) / FMath::Max(Max.X - Min.X, 1.f), 0.f, 1.f));
		Rect(MX - 0.5f, Min.Y - 4.f * UI, 1.5f, H + 8.f * UI, FLinearColor(1.f, 1.f, 1.f, 0.8f));
		const int32 Cs = FMath::FloorToInt(1800.f + Th);
		const FString Lb = C.bStage ? FString::Printf(TEXT("%s  t %+.1f s"), *C.ClockAt(Th, 1), Th)
			: FString::Printf(TEXT("%s12:%02d:%02d  t %+.2f s"), Th >= 0.f ? *FString::Printf(TEXT("Z%.0f  "), C.FrameAt(Th)) : TEXT(""), Cs / 60, Cs % 60, Th);
		Line(Lb, MX + 6.f * UI, Min.Y - 30.f * UI, FLinearColor(1.f, 1.f, 1.f), 0.75f);
	}
	auto RateTxt = [](float R) { return R >= 10.f ? FString::Printf(TEXT("%.0fx"), R) : FString::Printf(TEXT("%.2gx"), R); };
	const FString Dir = S->bPaused ? TEXT("paused") : (S->Rate < 0.f ? TEXT("<< ") + RateTxt(-S->Rate) + TEXT(" reverse") : TEXT(">> ") + RateTxt(S->Rate));
	Line(Dir, Min.X - 56.f * UI, Min.Y - 2.f * UI, FLinearColor(0.35f, 0.85f, 1.f), 0.8f);
}

void ASLHUD::DrawPip(ASLPlayerController* PC, ASLScene* S)
{
	UTextureRenderTarget2D* RT = PC->GetPipRT();
	if (!PC->bPip || !RT || PC->Cam == ESLCam::Shooter || PC->NotesPage) return;
	FVector2D TMin, TMax;
	ASLPlayerController::TimelineRect(Canvas->ClipX, Canvas->ClipY, TMin, TMax);
	const float Sz = Canvas->ClipY * 0.32f;
	const FVector2D Pos(Canvas->ClipX - Sz - 18.f * UI, TMin.Y - 104.f * UI - Sz);
	Canvas->K2_DrawTexture(RT, Pos, FVector2D(Sz, Sz), FVector2D(0, 0), FVector2D(1, 1), FLinearColor::White, BLEND_Opaque);
	const bool bScopeInset = PC->RealSight() == ESLSight::Scope;
	if (bScopeInset) ScopeMask(Pos + FVector2D(Sz, Sz) * 0.5f, Sz * 0.47f, Pos, Pos + FVector2D(Sz, Sz));
	Line(FString(TEXT("Shooter's view: ")) + PC->SightName(PC->RealSight()) + (PC->LockPoint == ESLTrack::Head ? TEXT(", on the head") : TEXT("")),
		Pos.X, Pos.Y - 20.f * UI, FLinearColor(0.85f, 0.85f, 0.85f), 0.8f);
}

FString ASLHUD::Fit(const FString& In, float MaxW, float Scale)
{
	UFont* Font = GEngine->GetSmallFont();
	float TW, TH;
	Canvas->TextSize(Font, In, TW, TH, Scale * UI, Scale * UI);
	if (TW <= MaxW) return In;
	// the longest beginning that fits, found by halving (long event texts made a char-by-char search cost whole frames)
	int32 Lo = 3, Hi = In.Len();
	while (Hi - Lo > 1)
	{
		const int32 Mid = (Lo + Hi) / 2;
		Canvas->TextSize(Font, In.Left(Mid) + TEXT("..."), TW, TH, Scale * UI, Scale * UI);
		if (TW <= MaxW) Lo = Mid; else Hi = Mid;
	}
	return In.Left(Lo).TrimEnd() + TEXT("...");
}

void ASLHUD::DrawNotes(ASLPlayerController* PC, ASLScene* S)
{
	const FSLCase& C = S->Case;
	const float W = 860.f * UI;
	const float X = Canvas->ClipX - W - 18.f * UI, Top = 190.f * UI;
	FVector2D BMin, BMax;
	ASLPlayerController::BulletBoxRect(Canvas->ClipX, Canvas->ClipY, 0, 1, BMin, BMax);
	const float Bottom = BMin.Y - 16.f * UI;
	const float CharH = GEngine->GetSmallFont()->GetMaxCharHeight();
	float Scale = 0.95f, LineH = 0.f;
	TArray<TPair<FString, FLinearColor>> L;
	for (int32 Pass = 0; Pass < 3; ++Pass)       // shrink the text if the page doesn't fit above the timeline
	{
		L.Reset();
		const int32 Chars = FMath::RoundToInt(118.f * 0.95f / Scale);
		auto Wrap = [&](const FString& In, const FString& Indent, const FLinearColor& Col)
		{
			FString Rest = In;
			const int32 Max = FMath::Max(20, Chars - Indent.Len());
			while (Rest.Len() > 0)
			{
				int32 Cut = FMath::Min(Rest.Len(), Max);
				if (Cut < Rest.Len()) { int32 Sp; if (Rest.Left(Cut).FindLastChar(TEXT(' '), Sp)) Cut = Sp; }
				L.Add({Indent + Rest.Left(Cut), Col});
				Rest = Rest.Mid(Cut).TrimStart();
			}
		};
		if (PC->NotesPage == 1 && C.Scenarios.IsValidIndex(S->Scenario))
		{
			const FSLScenario& Sc = C.Scenarios[S->Scenario];
			const TArray<int32> Ids = S->ActiveBullets();
			L.Add({(C.bStage ? FString::Printf(TEXT("%s: %d paths  [%s]"), *Sc.Name, Ids.Num(), *Sc.Src) : FString::Printf(TEXT("%s: %d shots  [%s]"), *Sc.Name, Ids.Num(), *Sc.Src)), FLinearColor(1.f, 0.55f, 0.45f)});
			Wrap(Sc.Summary, TEXT("  "), FLinearColor(0.9f, 0.85f, 0.85f));
			Wrap(C.bStage ? FString(TEXT("Solid red: the documented path. Dashed pink: possible, not established. Yellow dot: what happened there (L hides the words). "
				"Each path is drawn where everyone was at the moment that bullet arrived."))
				: FString(TEXT("Solid red: the documented path. Dashed pink: possible, not established. Yellow dot: what happened there (L hides the words). "
				"Blue outline: where the car was when that bullet reached it. The paths stay where they happened while the car drives on.")), TEXT("  "), FLinearColor(0.7f, 0.7f, 0.7f));
			for (int32 k = 0; k < Ids.Num(); ++k)
			{
				const FSLDocShot& D = S->DocShots[Ids[k]];
				const FString When = C.bStage
					? (D.bUndetermined ? FString(TEXT("time not determined")) : FString::Printf(TEXT("fired %s (t %+.2f s)"), *C.ClockAt(D.TFire, 1), D.TFire))
					: D.bUndetermined
					? FString::Printf(TEXT("time not determined (drawn from Z%.0f)"), C.FrameAt(D.TFire))
					: FString::Printf(TEXT("fired Z%.1f (t %+.2f s), at the car Z%.1f"), C.FrameAt(D.TFire), D.TFire, C.FrameAt(D.TImpact));
				L.Add({FString::Printf(TEXT("[%s] %s   -   %s"), D.bShow ? TEXT("x") : TEXT(" "), *D.Label, *When), D.bShow ? FLinearColor(1.f, 0.8f, 0.7f) : FLinearColor(0.6f, 0.55f, 0.55f)});
				if (!D.ViewAtFire.IsEmpty())
					L.Add({(C.bStage ? FString::Printf(TEXT("      view from the muzzle to %s's head when fired: "), *C.TargetLabel) : FString(TEXT("      view from the window when fired: "))) + D.ViewAtFire,
						D.ViewAtFire == TEXT("clear") ? FLinearColor(0.5f, 1.f, 0.5f) : FLinearColor(1.f, 0.6f, 0.45f)});
				for (int32 li = 0; li < D.Lines.Num(); ++li)
				{
					TArray<FString> Steps;
					for (int32 i = 1; i < D.Lines[li].Note.Num(); ++i)
					{
						const FString& N = D.Lines[li].Note[i];
						if (N.IsEmpty()) continue;
						const bool bPossible = D.Lines[li].Dashed.IsValidIndex(i - 1) && D.Lines[li].Dashed[i - 1]
							&& !N.StartsWith(TEXT("possib")) && !N.StartsWith(TEXT("direction"));
						Steps.Add((bPossible ? TEXT("(possible) ") : TEXT("")) + N);
					}
					// the main path, then each piece it broke into
					if (Steps.Num()) Wrap((li == 0 ? TEXT("path: ") : TEXT("  - ")) + FString::Join(Steps, TEXT(" > ")), li == 0 ? TEXT("      ") : TEXT("          "), FLinearColor(0.88f, 0.88f, 0.88f));
				}
				for (const FString& N : D.Notes) Wrap(N, TEXT("      "), FLinearColor(0.72f, 0.72f, 0.72f));
			}
		}
		else
		{
			if (C.bStage)
			{
				// the list follows the playhead: a few entries before now, then what comes next
				L.Add({FString::Printf(TEXT("Documented timeline (local time, %s). Grey: still to come. Each entry's source is in docs/%s-DATA.md"), *C.ClockZone, *C.Id.ToUpper()), FLinearColor(1, 0.92f, 0.75f)});
				int32 Cur = -1;
				for (int32 i = 0; i < C.Events.Num(); ++i) if (C.EventT(C.Events[i]) <= S->T + 1e-3f) Cur = i;
				const int32 First = FMath::Clamp(Cur - 8, 0, FMath::Max(0, C.Events.Num() - 1));
				if (First > 0) L.Add({FString::Printf(TEXT("   ... %d earlier"), First), FLinearColor(0.55f, 0.55f, 0.55f)});
				for (int32 i = First; i < C.Events.Num() && i < First + 30; ++i)
				{
					const FSLEventDef& E = C.Events[i];
					const FString When = E.Clock.IsEmpty() ? C.ClockAt(C.EventT(E)) : E.Clock;
					const bool bPast = i <= Cur;
					Wrap(FString::Printf(TEXT("%-14s %s"), *When, *E.Text), TEXT(""), i == Cur ? FLinearColor(0.55f, 0.95f, 1.f) : (bPast ? FLinearColor::White : FLinearColor(0.6f, 0.6f, 0.6f)));
				}
				if (First + 30 < C.Events.Num()) L.Add({FString::Printf(TEXT("   ... %d more"), C.Events.Num() - First - 30), FLinearColor(0.55f, 0.55f, 0.55f)});
			}
			else
			{
				L.Add({TEXT("Documented timeline (Zapruder camera: 18.3 frames per second)"), FLinearColor(1, 0.92f, 0.75f)});
				for (const FSLEventDef& E : C.Events)
				{
					const float Et = E.Frame >= 0 ? C.TAtFrame(E.Frame) : E.T;
					const FString When = E.Frame >= 0 ? FString::Printf(TEXT("Z%d  %+6.2f s"), E.Frame, Et) : E.Clock;
					L.Add({FString::Printf(TEXT("%-15s %s"), *When, *E.Text), S->T >= Et ? FLinearColor::White : FLinearColor(0.6f, 0.6f, 0.6f)});
				}
			}
			L.Add({C.ClockNote, FLinearColor(0.7f, 0.7f, 0.7f)});
			if (!C.SightsNote.IsEmpty())
			{
				L.Add({TEXT(""), FLinearColor::White});
				L.Add({TEXT("Rifle and sights: ") + C.RifleName, FLinearColor(0.75f, 0.9f, 1.f)});
				Wrap(C.SightsNote, TEXT("  "), FLinearColor(0.85f, 0.9f, 0.95f));
			}
		}
		LineH = (CharH * Scale + 3.f) * UI;
		const float Need = L.Num() * LineH + 16.f * UI;
		if (Need <= Bottom - Top || Pass == 2) break;
		Scale = FMath::Max(0.6f, Scale * (Bottom - Top) / Need);
	}
	float Y = Top;
	Panel(X - 10.f * UI, Y - 8.f * UI, W + 20.f * UI, L.Num() * LineH + 16.f * UI, 0.74f);
	for (const auto& P : L) Y = Line(P.Key, X, Y, P.Value, Scale);
}

void ASLHUD::DrawBulletBoxes(ASLPlayerController* PC, ASLScene* S)
{
	if (S->Scenario < 0) return;
	const TArray<int32> Ids = S->ActiveBullets();
	if (Ids.Num() == 0) return;
	FVector2D Min0, Max0, MinN, MaxN;
	ASLPlayerController::BulletBoxRect(Canvas->ClipX, Canvas->ClipY, 0, Ids.Num(), Min0, Max0);
	ASLPlayerController::BulletBoxRect(Canvas->ClipX, Canvas->ClipY, Ids.Num() - 1, Ids.Num(), MinN, MaxN);
	Panel(Min0.X - 60.f * UI, Min0.Y - 5.f * UI, (MaxN.X - Min0.X) + 132.f * UI, (Max0.Y - Min0.Y) + 10.f * UI, 0.62f);
	Line(S->bShowTrails ? TEXT("paths") : TEXT("paths off"), Min0.X - 56.f * UI, (Min0.Y + Max0.Y) * 0.5f - 8.f * UI, FLinearColor(0.75f, 0.75f, 0.75f), 0.75f);
	for (int32 k = 0; k < Ids.Num(); ++k)
	{
		const FSLDocShot& D = S->DocShots[Ids[k]];
		FVector2D Mn, Mx;
		ASLPlayerController::BulletBoxRect(Canvas->ClipX, Canvas->ClipY, k, Ids.Num(), Mn, Mx);
		const float B = 15.f * UI, E = 1.5f * UI, BY = (Mn.Y + Mx.Y) * 0.5f - B * 0.5f;
		const bool bOn = D.bShow && S->bShowTrails;
		const FLinearColor Edge = bOn ? FLinearColor::White : FLinearColor(0.6f, 0.6f, 0.6f);
		Rect(Mn.X, BY, B, E, Edge); Rect(Mn.X, BY + B - E, B, E, Edge); Rect(Mn.X, BY, E, B, Edge); Rect(Mn.X + B - E, BY, E, B, Edge);
		if (bOn) Rect(Mn.X + 3.5f * UI, BY + 3.5f * UI, B - 7.f * UI, B - 7.f * UI, D.bUndetermined ? FLinearColor(1.f, 0.6f, 0.55f) : FLinearColor(1.f, 0.12f, 0.08f));
		const bool bFired = S->T >= D.TFire;
		const FLinearColor TC = !bOn ? FLinearColor(0.55f, 0.55f, 0.55f) : (bFired ? FLinearColor::White : FLinearColor(0.78f, 0.78f, 0.78f));
		Line(Fit(D.Label, Mx.X - Mn.X - B - 10.f * UI, 0.8f), Mn.X + B + 7.f * UI, (Mn.Y + Mx.Y) * 0.5f - 8.f * UI, TC, 0.8f);
	}
}

void ASLHUD::DrawLockBox(ASLPlayerController* PC, ASLScene* S)
{
	if (!PC->LockApplies()) return;
	FVector2D Mn, Mx;
	ASLPlayerController::LockBoxRect(Canvas->ClipX, Canvas->ClipY, Mn, Mx);
	Panel(Mn.X - 6.f * UI, Mn.Y - 3.f * UI, Mx.X - Mn.X + 12.f * UI, Mx.Y - Mn.Y + 6.f * UI, 0.62f);
	const float B = 16.f * UI, E = 1.5f * UI, BY = (Mn.Y + Mx.Y) * 0.5f - B * 0.5f;
	const FLinearColor Edge = FLinearColor::White;
	Rect(Mn.X, BY, B, E, Edge); Rect(Mn.X, BY + B - E, B, E, Edge); Rect(Mn.X, BY, E, B, Edge); Rect(Mn.X + B - E, BY, E, B, Edge);
	if (PC->IsLocked()) Rect(Mn.X + 4.f * UI, BY + 4.f * UI, B - 8.f * UI, B - 8.f * UI, FLinearColor(0.35f, 0.85f, 1.f, 1.f));
	const bool bHead = PC->LockPoint == ESLTrack::Head;
	const bool bStage = S->Case.bStage;
	const FString Tg = PC->Tgt();
	const FString What = PC->IsGod()
		? (PC->bGodFollow ? (bStage ? FString::Printf(TEXT("Lock on target: the camera follows %s   (K or click: leave it where it is;  F: frame %s)"), *Tg, *Tg)
				: FString(TEXT("Lock on target: the camera rides along with the car   (K or click: leave it where it is;  F: frame the President)")))
			: (bStage ? FString::Printf(TEXT("Lock on target: OFF - the camera stays where you put it   (K or click: follow %s)"), *Tg)
				: FString(TEXT("Lock on target: OFF - the camera stays where you put it   (K or click: ride along with the car)"))))
		: PC->bLock
		? FString::Printf(TEXT("Lock on target: following %s's %s   (T: lock on the %s;  K or click: free look)"), *(bStage ? Tg : FString(TEXT("the President"))),
			bHead ? TEXT("head") : (bStage ? TEXT("upper body") : TEXT("upper back")), bHead ? (bStage ? TEXT("upper body") : TEXT("back")) : TEXT("head"))
		: FString(TEXT("Lock on target: OFF - hold the right mouse button and move the mouse to look around   (K or click: lock on)"));
	Line(What, Mn.X + B + 8.f * UI, (Mn.Y + Mx.Y) * 0.5f - 8.f * UI, PC->IsLocked() ? FLinearColor(0.85f, 0.95f, 1.f) : FLinearColor(1.f, 0.85f, 0.5f), 0.8f);
}

void ASLHUD::DrawBulletLabels(ASLPlayerController* PC, ASLScene* S)
{
	if (!S->bShowTrails || !S->bShowLabels || S->Scenario < 0 || !PC->PlayerCameraManager) return;
	const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
	const FVector Fwd = PC->PlayerCameraManager->GetCameraRotation().Vector();
	if (FVector::Distance(CamLoc, S->Case.Muzzle) < 600.f) return;     // the shooter's own sight picture stays clean
	UFont* Font = GEngine->GetSmallFont();
	const float Sc = 0.78f;
	TArray<FBox2D> Placed;
	for (const FSLDocShot& D : S->DocShots)
	{
		if (D.Scenario != S->Scenario || !D.bShow || S->T < D.TFire) continue;
		for (int32 li = -1; li < D.Lines.Num(); ++li)
		{
			// li -1: the outline of the car where it was when this bullet reached it
			const bool bGhost = li < 0;
			if (bGhost && !(S->Vehicles.IsValidIndex(D.GhostCar) && D.Lines.Num() && D.Lines[0].T.Num() > 1 && S->T >= D.Lines[0].T[1])) continue;
			const FSLDocLine& L = D.Lines[FMath::Max(li, 0)];
			for (int32 i = 1; i < (bGhost ? 2 : L.P.Num()); ++i)
			{
				if (!bGhost && L.T[i] > S->T) break;
				if (!bGhost && L.Note[i].IsEmpty()) continue;
				FVector Wp = bGhost ? FVector::ZeroVector : L.P[i];
				FString GhostTxt;
				if (bGhost)
				{
					const ASLVehicle* GV = S->Vehicles[D.GhostCar];
					const FTransform GX = GV->TransformAt(D.TRef);
					Wp = GX.TransformPosition(FVector(0.f, -GV->Def.WidCm * 0.5f, 108.f));
					GhostTxt = FString::Printf(TEXT("%s: the car at Z%.1f, when this bullet reached it"), *D.Tag, S->Case.FrameAt(D.TRef));
				}
				if (FVector::Distance(CamLoc, Wp) > 9000.f || FVector::DotProduct(Wp - CamLoc, Fwd) < 30.f) continue;
				const FVector Sp = Project(Wp, false);
				if (Sp.Z <= 0.f || Sp.X < 0.f || Sp.Y < 0.f || Sp.X > Canvas->ClipX || Sp.Y > Canvas->ClipY) continue;
				const bool bDash = !bGhost && L.Dashed.IsValidIndex(i - 1) && L.Dashed[i - 1];
				const FString Txt = bGhost ? GhostTxt : D.Tag + TEXT(": ") + L.Note[i];
				float TW, TH;
				Canvas->TextSize(Font, Txt, TW, TH, Sc * UI, Sc * UI);
				const FVector2D Pad(4.f * UI, 2.f * UI);
				FVector2D P(Sp.X + 14.f * UI, Sp.Y - TH - 10.f * UI);
				if (P.X + TW > Canvas->ClipX - 8.f * UI) P.X = Sp.X - 14.f * UI - TW;      // flip to the left near the edge
				FBox2D Bx(P - Pad, P + FVector2D(TW, TH) + Pad);
				for (int32 Tries = 0; Tries < 24; ++Tries)                                // stack labels whose points are close
				{
					bool bHit = false;
					for (const FBox2D& Q : Placed) if (Q.Intersect(Bx)) { bHit = true; break; }
					if (!bHit) break;
					P.Y += TH + 2.f * Pad.Y + 2.f * UI;
					Bx = FBox2D(P - Pad, P + FVector2D(TW, TH) + Pad);
				}
				Placed.Add(Bx);
				FCanvasLineItem Lead(FVector2D(Sp.X, Sp.Y), FVector2D(P.X < Sp.X ? Bx.Max.X : Bx.Min.X, P.Y + TH * 0.5f));
				Lead.SetColor(FLinearColor(1.f, 0.9f, 0.3f, 0.75f));
				Lead.LineThickness = 1.f;
				Canvas->DrawItem(Lead);
				Rect(Bx.Min.X, Bx.Min.Y, Bx.Max.X - Bx.Min.X, Bx.Max.Y - Bx.Min.Y, FLinearColor(0.f, 0.f, 0.f, 0.6f));
				Line(Txt, P.X, P.Y, bGhost ? FLinearColor(0.7f, 0.8f, 0.95f) : (bDash ? FLinearColor(1.f, 0.72f, 0.68f) : FLinearColor(1.f, 1.f, 1.f)), Sc);
			}
		}
	}
}

void ASLHUD::DrawHUD()
{
	Super::DrawHUD();
	ASLPlayerController* PC = Cast<ASLPlayerController>(GetOwningPlayerController());
	ASLScene* S = PC ? PC->Scene() : nullptr;
	if (!Canvas) return;
	UI = FMath::Clamp(Canvas->ClipY / 900.f, 0.8f, 2.2f);
	LastCanvas = FVector2D(Canvas->ClipX, Canvas->ClipY);
	if (!S || !S->bLoaded)
	{
		Line(S ? (TEXT("Case failed to load: ") + S->LoadError) : TEXT("Loading..."), 40, 40, FLinearColor::White, 1.2f, true);
		return;
	}
	const FSLCase& C = S->Case;
	DrawBulletLabels(PC, S);
	if (PC->IsScoped())
		ScopeMask(FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f), Canvas->ClipY * 0.43f, FVector2D(0, 0), FVector2D(Canvas->ClipX, Canvas->ClipY));
	if (PC->IsDot())
	{
		// the red dot sits on the aim point, at the centre of the view (drawn larger than its ~2 MOA so it shows on screen)
		const FVector2D Ctr(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
		FCanvasNGonItem Glow(Ctr, FVector2D(4.5f * UI, 4.5f * UI), 18, FLinearColor(1.f, 0.05f, 0.03f, 0.35f));
		Glow.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Glow);
		FCanvasNGonItem Dot(Ctr, FVector2D(2.2f * UI, 2.2f * UI), 14, FLinearColor(1.f, 0.12f, 0.08f, 1.f));
		Canvas->DrawItem(Dot);
	}


	// --- top-left: when, and the measurements that matter
	const float T = S->T;
	const bool bStage = C.bStage;
	const FVector K = bStage ? S->TargetHeadAt(T) : S->TargetBackAt(T);
	const float RangeFt = FVector::Distance(K, C.Muzzle) / 30.48f;
	const float Below = FMath::RadiansToDegrees(FMath::Atan2(C.Muzzle.Z - K.Z, FVector::Dist2D(K, C.Muzzle)));
	FString What;
	const ESLView View = S->ViewFromMuzzle(C.Muzzle, K, &What);
	const int32 SecsAfterNoon = FMath::FloorToInt(30.f * 60.f + T);       // 12:30:00 at Z133 (approximate)
	const FString Clock = bStage ? C.ClockAt(T, 1) + TEXT(" ") + C.ClockZone : FString::Printf(TEXT("~12:%02d:%02d pm CST"), SecsAfterNoon / 60, SecsAfterNoon % 60);
	float Y = 18.f * UI;
	const float X = 18.f * UI;
	Panel(X - 8 * UI, Y - 6 * UI, 760.f * UI, (PC->Cam == ESLCam::Shooter ? 160.f : 140.f) * UI);
	Y = Line(FString::Printf(TEXT("%s  -  %s"), *C.Title.ToUpper(), *C.Subtitle), X, Y, FLinearColor(1, 0.92f, 0.75f), 1.f, true);
	if (bStage)
	{
		Y = Line(FString::Printf(TEXT("%s    t %+.2f s from %s"), *Clock, T, *C.ClockRef), X, Y, FLinearColor::White);
		const bool bHere = S->TargetPerson && S->TargetPerson->PresentAt(T);
		Y = Line(bHere ? FString::Printf(TEXT("%s's head: %.1f ft (%.1f m) from the muzzle, %.1f deg below horizontal"), *C.TargetLabel, RangeFt, RangeFt * 0.3048f, Below)
			: FString::Printf(TEXT("%s is not in view of the stage area at this time"), *C.TargetLabel), X, Y, FLinearColor::White);
	}
	else
	{
		Y = Line(FString::Printf(TEXT("%s    %s    t %+.2f s from Z133"), *Clock,
			T >= 0.f ? *FString::Printf(TEXT("Zapruder frame Z%.1f"), C.FrameAt(T)) : TEXT("(before Zapruder resumes filming)"), T), X, Y, FLinearColor::White);
		Y = Line(FString::Printf(TEXT("Limousine %.1f mph    President %.1f ft (%.1f m) from the window, %.1f deg below horizontal"),
			S->LimoMphAt(T), RangeFt, RangeFt * 0.3048f, Below), X, Y, FLinearColor::White);
	}
	const FLinearColor VC = View == ESLView::Clear ? FLinearColor(0.4f, 1.f, 0.4f) : FLinearColor(1.f, 0.45f, 0.35f);
	const FString VT = View == ESLView::Clear ? TEXT("CLEAR") : (View == ESLView::Foliage ? TEXT("BLOCKED by the ") + What :
		(View == ESLView::OutOfWindow ? TEXT("outside the open part of the window") : (TEXT("BLOCKED by ") + What)));
	// stage cases: the sight line only means something while the shooter is in position and the target is there
	if (bStage && !(S->TargetPerson && S->TargetPerson->PresentAt(T) && T >= C.RifleShowT0 && T <= C.RifleShowT1))
		Y = Line(FString::Printf(TEXT("Line of sight from the muzzle to %s's head: not shown (the shooter is not in position, or %s is not on stage)"), *C.TargetLabel, *C.TargetLabel), X, Y, FLinearColor(0.7f, 0.7f, 0.7f));
	else
	Y = Line((bStage ? FString::Printf(TEXT("Line of sight from the muzzle to %s's head: "), *C.TargetLabel) : FString(TEXT("Line of sight from the window to the President: "))) + VT, X, Y, VC);
	const FString Sc = S->Scenario >= 0 && C.Scenarios.IsValidIndex(S->Scenario)
		? (bStage ? FString::Printf(TEXT("%s, %d paths"), *C.Scenarios[S->Scenario].Name, S->ActiveBullets().Num()) : FString::Printf(TEXT("%s, %d shots"), *C.Scenarios[S->Scenario].Name, S->ActiveBullets().Num())) : FString(TEXT("none"));
	Y = Line((bStage ? TEXT("Paths shown: ") : TEXT("Shots shown: ")) + Sc + TEXT("   (V to change, Tab for details)"), X, Y, FLinearColor(1.f, 0.7f, 0.6f));
	Y = Line(PC->ViewName(), X, Y, FLinearColor(0.75f, 0.85f, 1.f));
	if (PC->Cam == ESLCam::Shooter)
		Y = Line(bStage ? C.ShooterHudNote : FString(TEXT("The rifle carried a 4x scope on a side mount; its iron sights were usable under it. Which one was used is not documented (Tab).")),
			X, Y, FLinearColor(0.7f, 0.75f, 0.8f), 0.85f);
	if ((PC->IsIron() || PC->IsDot()) && PC->IronFov < 47.f)
		Y = Line(FString::Printf(TEXT("Zoomed %.1fx to inspect. %s do not magnify: wheel back out for life-size."), 48.f / PC->IronFov, PC->IsDot() ? TEXT("Red-dot sights") : TEXT("Iron sights")),
			X, Y, FLinearColor(1.f, 0.8f, 0.4f), 0.85f);

	// --- documented moments and shots near now
	float EY = Canvas->ClipY * 0.28f;
	const float Win = bStage ? FMath::Max(3.f, 3.f * FMath::Abs(S->Rate)) : 3.f;     // fast playback: keep them up long enough to read
	int32 NTick = 0;
	auto Ticker = [&](float Et, const FString& Text, const FLinearColor& Col)
	{
		const float Dt = T - Et;
		if (Dt < -0.05f || Dt > Win || NTick >= 7) return;
		++NTick;
		const float A = FMath::Clamp((Win - Dt) / (Win / 3.f), 0.f, 1.f);
		Panel(X - 8 * UI, EY - 4 * UI, 760.f * UI, 26.f * UI, 0.45f * A);
		Line(Text, X, EY, FLinearColor(Col.R, Col.G, Col.B, A));
		EY += 30.f * UI;
	};
	for (int32 i = C.Events.Num() - 1; i >= 0; --i)      // newest first
	{
		const FSLEventDef& E = C.Events[i];
		if (!bStage) { if (E.Frame >= 0) Ticker(C.TAtFrame(E.Frame), FString::Printf(TEXT("Z%d  %s"), E.Frame, *E.Text), FLinearColor(1.f, 0.9f, 0.5f)); }
		else if (C.EventTimed(E) && T - C.EventT(E) >= -0.05f && T - C.EventT(E) <= Win) Ticker(C.EventT(E), Fit((E.Clock.IsEmpty() ? C.ClockAt(C.EventT(E)) : E.Clock) + TEXT("  ") + E.Text, 745.f * UI, 1.f), FLinearColor(1.f, 0.9f, 0.5f));
	}
	if (S->Scenario >= 0 && S->bShowTrails)
		for (const FSLDocShot& D : S->DocShots)
			if (D.Scenario == S->Scenario && D.bShow && D.TFire > -999.f)
				Ticker(D.TFire, D.bUndetermined ? TEXT("PATH  ") + D.Label + TEXT(": when it was fired is not determined; drawn from here")
					: TEXT("SHOT  ") + D.Label + (D.Result.IsEmpty() ? FString() : TEXT("  ->  ") + D.Result), FLinearColor(1.f, 0.5f, 0.4f));

	// --- help (top right)
	if (PC->bHelp && !PC->NotesPage)
	{
		TArray<TPair<FString, FLinearColor>> Keys;
		const FLinearColor Dim(0.85f, 0.85f, 0.85f), Hi(0.65f, 0.92f, 1.f);
		FString SightKeys;
		for (ESLSight Sg : PC->AvailableSights()) SightKeys += (SightKeys.IsEmpty() ? TEXT("") : TEXT(" / ")) + PC->SightName(Sg);
		if (bStage)
		{
			Keys.Add({FString::Printf(TEXT("Space play/pause    [ ] speed (up to %.0fx)    R reverse    Left/Right %.1f s (Shift 1 s, Ctrl 5 s)"), C.Rates.Num() ? C.Rates.Last() : 1.f, C.Step()), Dim});
			Keys.Add({TEXT("J / Shift+J next/previous documented moment    Home/End    click or drag on the timeline (wheel over it zooms)"), Dim});
			Keys.Add({TEXT("1 shooter's view   2 camera position   3 god's eye   4 god's eye from here   5 witnesses (again: next)"), Dim});
			Keys.Add({TEXT("Right-drag look    Wheel zoom    Z sights: ") + SightKeys + TEXT("    K lock on target    T body/head"), Dim});
			Keys.Add({TEXT("V reconstruction on/off    boxes above the timeline or Shift+1-5: each bullet    G all paths    L labels"), Dim});
			Keys.Add({TEXT("P shooter inset    I inspect the rifle    O places    Tab notes: the shots, then the timeline"), Dim});
		}
		else
		{
		Keys.Add({TEXT("Space play/pause    [ ] speed    R reverse    Left/Right one frame (Shift 1 s, Ctrl 5 s)"), Dim});
		Keys.Add({TEXT("J / Shift+J next/previous key moment    Home/End    click or drag anywhere on the timeline"), Dim});
		Keys.Add({TEXT("1 shooter's view   2 Zapruder   3 god's eye (on the car)   4 god's eye from here   5 witnesses"), Dim});
		Keys.Add({TEXT("Right-drag look    Wheel zoom    Z sights: iron / 4x scope    K lock on target    T back/head"), Dim});
		Keys.Add({TEXT("V official reconstruction    boxes above the timeline or Shift+1-4: each bullet    G all paths    L labels"), Dim});
		Keys.Add({TEXT("P shooter inset    I inspect the rifle    Y survey lines    Tab notes: the shots, then the timeline"), Dim});
		}
		if (PC->IsGod())
		{
			Keys.Add({TEXT("God's eye: hold the right mouse button + move to look;  W A S D fly, Q/E down/up, Shift faster"), Hi});
			Keys.Add({TEXT("Wheel in/out (right button held: speed)   Middle-drag pan   Alt+left-drag orbit   F frame him   O other spots"), Hi});
		}
		const float HW = 640.f * UI;
		float HY = 18.f * UI, HX = Canvas->ClipX - HW - 18.f * UI;
		Panel(HX - 8 * UI, HY - 6 * UI, HW + 8 * UI, (Keys.Num() * 22.f + 8.f) * UI);
		for (const auto& K2 : Keys) HY = Line(K2.Key, HX, HY, K2.Value, 0.95f);
	}
	if (PC->NotesPage) DrawNotes(PC, S);
	DrawPip(PC, S);
	DrawLockBox(PC, S);
	DrawBulletBoxes(PC, S);
	DrawTimeline(PC, S);
}

// ------------------------------------------------------------------------------------------------ console commands

static ASLPlayerController* SLPC(UWorld* W) { return W ? Cast<ASLPlayerController>(W->GetFirstPlayerController()) : nullptr; }
static ASLScene* SLS(UWorld* W) { ASLPlayerController* PC = SLPC(W); return PC ? PC->Scene() : nullptr; }

static FAutoConsoleCommandWithWorldAndArgs GSlAfter(TEXT("sl.After"), TEXT("sl.After <seconds> <command...>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (!W || Args.Num() < 2) return;
		const float Secs = FCString::Atof(*Args[0]);
		const FString Cmd = FString::Join(TArrayView<const FString>(Args).Slice(1, Args.Num() - 1), TEXT(" "));
		FTimerHandle H;
		TWeakObjectPtr<UWorld> WW = W;
		W->GetTimerManager().SetTimer(H, [WW, Cmd]() {
			if (!WW.IsValid()) return;
			if (APlayerController* PC = WW->GetFirstPlayerController()) PC->ConsoleCommand(Cmd, true);
		}, FMath::Max(0.01f, Secs), false);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlShot(TEXT("sl.Shot"), TEXT("sl.Shot <name>: screenshot with the HUD to Saved/Screenshots"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots") / ((Args.Num() ? Args[0] : TEXT("sl")) + TEXT(".png")), true, false);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlCapture(TEXT("sl.Capture"), TEXT("sl.Capture <name> [w h]: render the current camera offscreen to Saved/Screenshots/<name>.png (no HUD)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC || !PC->PlayerCameraManager || !PC->GetPawn()) return;
		const int32 Wd = Args.Num() > 2 ? FCString::Atoi(*Args[1]) : 1600, Ht = Args.Num() > 2 ? FCString::Atoi(*Args[2]) : 900;
		UTextureRenderTarget2D* RT = NewObject<UTextureRenderTarget2D>(PC);
		RT->RenderTargetFormat = ETextureRenderTargetFormat::RTF_RGBA8;
		RT->InitAutoFormat(Wd, Ht);
		RT->UpdateResourceImmediate(true);
		USceneCaptureComponent2D* Cap = NewObject<USceneCaptureComponent2D>(PC->GetPawn());
		Cap->SetUsingAbsoluteLocation(true);
		Cap->SetUsingAbsoluteRotation(true);
		Cap->bCaptureEveryFrame = false;
		Cap->bCaptureOnMovement = false;
		Cap->RegisterComponent();
		Cap->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
		Cap->TextureTarget = RT;
		Cap->FOVAngle = PC->PlayerCameraManager->GetFOVAngle();
		Cap->SetWorldLocationAndRotation(PC->PlayerCameraManager->GetCameraLocation(), PC->PlayerCameraManager->GetCameraRotation());
		FPostProcessSettings& P = Cap->PostProcessSettings;
		P.bOverride_AutoExposureMethod = true; P.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
		P.bOverride_AutoExposureApplyPhysicalCameraExposure = true; P.AutoExposureApplyPhysicalCameraExposure = false;
		P.bOverride_AutoExposureBias = true; P.AutoExposureBias = 0.f;
		if (const ASLViewer* VV = Cast<ASLViewer>(PC->GetPawn()))
		{
			const FPostProcessSettings& CP = VV->Camera->PostProcessSettings;
			P.bOverride_DepthOfFieldFocalDistance = CP.bOverride_DepthOfFieldFocalDistance; P.DepthOfFieldFocalDistance = CP.DepthOfFieldFocalDistance;
			P.bOverride_DepthOfFieldFstop = CP.bOverride_DepthOfFieldFstop; P.DepthOfFieldFstop = CP.DepthOfFieldFstop;
			P.bOverride_DepthOfFieldSensorWidth = CP.bOverride_DepthOfFieldSensorWidth; P.DepthOfFieldSensorWidth = CP.DepthOfFieldSensorWidth;
		}
		Cap->PostProcessBlendWeight = 1.f;
		Cap->CaptureScene();
		const FString Path = FPaths::ProjectSavedDir() / TEXT("Screenshots") / ((Args.Num() ? Args[0] : FString(TEXT("cap"))) + TEXT(".png"));
		TUniquePtr<FArchive> Ar(IFileManager::Get().CreateFileWriter(*Path));
		if (Ar) FImageUtils::ExportRenderTarget2DAsPNG(RT, *Ar);
		Cap->DestroyComponent();
		UE_LOG(LogSightlines, Display, TEXT("captured %s"), *Path);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlClock(TEXT("sl.Clock"), TEXT("sl.Clock <h:mm:ss[.s]> [am|pm]: jump to a local clock time (stage cases; pauses)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
	{
		ASLScene* S = SLS(W);
		if (!S || !A.Num() || !S->Case.bStage) return;
		TArray<FString> P;
		A[0].ParseIntoArray(P, TEXT(":"));
		double Sec = 0.0;
		for (const FString& X : P) Sec = Sec * 60.0 + FCString::Atod(*X);
		for (int32 k = P.Num(); k < 3; ++k) Sec *= 60.0;
		const bool bPm = A.Num() > 1 ? A[1].Equals(TEXT("pm"), ESearchCase::IgnoreCase) : (FMath::FloorToInt(Sec / 3600.0) < 8);   // a bare 6:11 means pm
		if (bPm && Sec < 12 * 3600.0) Sec += 12 * 3600.0;
		S->bPaused = true;
		S->SetTime(float(Sec - S->Case.Clock0));
	}));

static FAutoConsoleCommandWithWorldAndArgs GSlFrame(TEXT("sl.Frame"), TEXT("sl.Frame <z>: jump to a Zapruder frame (pauses)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) if (Args.Num()) { S->bPaused = true; S->SetTime(S->Case.TAtFrame(FCString::Atof(*Args[0]))); }
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlT(TEXT("sl.T"), TEXT("sl.T <seconds from Z133>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) if (Args.Num()) S->SetTime(FCString::Atof(*Args[0]));
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlPause(TEXT("sl.Pause"), TEXT("sl.Pause 0|1"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) S->bPaused = Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !S->bPaused;
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlRate(TEXT("sl.Rate"), TEXT("sl.Rate <x>: playback speed, negative plays backward"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) if (Args.Num()) { S->Rate = FMath::Clamp(FCString::Atof(*Args[0]), -2.f, 2.f); S->bPaused = false; }
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlCam(TEXT("sl.Cam"), TEXT("sl.Cam <1-5>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) if (Args.Num()) PC->SetCam(ESLCam(FMath::Clamp(FCString::Atoi(*Args[0]) - 1, 0, int32(ESLCam::Count) - 1)));
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlWitness(TEXT("sl.Witness"), TEXT("sl.Witness <index>: a witness viewpoint"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) if (Args.Num()) { PC->WitnessIdx = FCString::Atoi(*Args[0]); PC->SetCam(ESLCam::Witness); }
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlOrbit(TEXT("sl.Orbit"), TEXT("sl.Orbit <focus 0-4> <distance cm> <yaw> <pitch>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC) return;
		PC->SetCam(ESLCam::Orbit);
		PC->OrbitFocus = Args.Num() > 0 ? FMath::Clamp(FCString::Atoi(*Args[0]), 0, PC->NumFocus() - 1) : 0;
		const float Dist = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 2600.f;
		if (Args.Num() > 2) PC->FreeYaw = FCString::Atof(*Args[2]);
		if (Args.Num() > 3) PC->FreePitch = FCString::Atof(*Args[3]);
		PC->GodFrame(PC->OrbitFocusPoint(), Dist, PC->OrbitFocus == 0, true);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlLook(TEXT("sl.Look"), TEXT("sl.Look <yaw> <pitch>: manual shooter aim, or look offsets"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC || Args.Num() < 2) return;
		if (PC->Cam == ESLCam::Shooter) { PC->SetLock(false); PC->Yaw = FCString::Atof(*Args[0]); PC->Pitch = FCString::Atof(*Args[1]); }
		else if (!PC->bLock) { PC->FreeRot = FRotator(FCString::Atof(*Args[1]), FCString::Atof(*Args[0]), 0.f); PC->bFreeInit = true; }
		else { PC->LookYaw = FCString::Atof(*Args[0]); PC->LookPitch = FCString::Atof(*Args[1]); }
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlFree(TEXT("sl.Free"), TEXT("sl.Free <x> <y> <z> <yaw> <pitch>: free camera pose"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC || Args.Num() < 5) return;
		PC->SetCam(ESLCam::Free);
		PC->FreePos = FVector(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]), FCString::Atof(*Args[2]));
		PC->FreeYaw = FCString::Atof(*Args[3]); PC->FreePitch = FCString::Atof(*Args[4]);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlSight(TEXT("sl.Sight"), TEXT("sl.Sight 0|1|2: iron sights, 4x scope, naked eye"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) if (Args.Num())
		{
			const ESLSight Want = ESLSight(FMath::Clamp(FCString::Atoi(*Args[0]), 0, 2));
			if (PC->AvailableSights().Contains(Want)) PC->Sight = Want;   // only sights this weapon had
		}
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlTrack(TEXT("sl.Track"), TEXT("sl.Track 0|1|2: upper back, head, manual"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC || !Args.Num()) return;
		const int32 V = FMath::Clamp(FCString::Atoi(*Args[0]), 0, 2);
		if (V == 2) { PC->SetLock(false); return; }
		PC->LockPoint = V == 1 ? ESLTrack::Head : ESLTrack::Back;
		if (PC->bLock) PC->Track = PC->LockPoint; else PC->SetLock(true);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlLock(TEXT("sl.Lock"), TEXT("sl.Lock 0|1: lock the view on the President, or free look"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC) return;
		const bool bOn = Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !PC->IsLocked();
		if (PC->IsGod()) { PC->bGodFollow = bOn; PC->bGodCarValid = false; } else PC->SetLock(bOn);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlPip(TEXT("sl.Pip"), TEXT("sl.Pip 0|1: the shooter's scope as an inset"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) PC->SetPip(Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !PC->bPip);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlScenario(TEXT("sl.Scenario"), TEXT("sl.Scenario <index|-1>: which official reconstruction's shots to show"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) if (Args.Num()) S->Scenario = FMath::Clamp(FCString::Atoi(*Args[0]), -1, S->Case.Scenarios.Num() - 1);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlNotes(TEXT("sl.Notes"), TEXT("sl.Notes 0|1|2: off, the shots, the timeline"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) PC->NotesPage = Args.Num() ? FMath::Clamp(FCString::Atoi(*Args[0]), 0, 2) : (PC->NotesPage + 1) % 3;
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlBullet(TEXT("sl.Bullet"), TEXT("sl.Bullet <n from 1> [0|1]: show/hide one bullet's path"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		ASLScene* S = PC ? PC->Scene() : nullptr;
		if (!S || !Args.Num()) return;
		const TArray<int32> Ids = S->ActiveBullets();
		const int32 I = FCString::Atoi(*Args[0]) - 1;
		if (!Ids.IsValidIndex(I)) return;
		if (Args.Num() > 1) S->DocShots[Ids[I]].bShow = FCString::Atoi(*Args[1]) != 0;
		else PC->ToggleBullet(I);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlLabels(TEXT("sl.Labels"), TEXT("sl.Labels 0|1: words at the points of the bullet paths"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) S->bShowLabels = Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !S->bShowLabels;
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlPaths(TEXT("sl.Paths"), TEXT("sl.Paths 0|1: all bullet paths"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) S->bShowTrails = Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !S->bShowTrails;
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlHelp(TEXT("sl.Help"), TEXT("sl.Help 0|1"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) PC->bHelp = Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !PC->bHelp;
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlSurvey(TEXT("sl.Survey"), TEXT("sl.Survey 0|1: FBI survey points and sightlines"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) S->bShowSurvey = Args.Num() ? FCString::Atoi(*Args[0]) != 0 : !S->bShowSurvey;
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlRestart(TEXT("sl.Restart"), TEXT("sl.Restart [t]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLScene* S = SLS(W)) { S->Restart(Args.Num() ? FCString::Atof(*Args[0]) : S->StartT); S->Rate = FMath::Abs(S->Rate); S->bPaused = false; }
	}));
// --- verification helpers (not part of the controls) ---
static FAutoConsoleCommandWithWorldAndArgs GSlDims(TEXT("sl.Dims"), TEXT("sl.Dims: log viewport, canvas and mouse coordinate spaces (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		if (!PC || !GEngine || !GEngine->GameViewport) return;
		int32 VX, VY; PC->GetViewportSize(VX, VY);
		float MX = -1, MY = -1; PC->GetMousePosition(MX, MY);
		const FIntPoint Sz = GEngine->GameViewport->Viewport ? GEngine->GameViewport->Viewport->GetSizeXY() : FIntPoint(-1, -1);
		TSharedPtr<SViewport> VW = GEngine->GameViewport->GetGameViewportWidget();
		const FGeometry G = VW.IsValid() ? VW->GetCachedGeometry() : FGeometry();
		const ASLHUD* HUD = Cast<ASLHUD>(PC->GetHUD());
		UE_LOG(LogSightlines, Display, TEXT("DIMS GetViewportSize %d x %d | FViewport %d x %d | widget local %.0f x %.0f scale %.3f | canvas %.0f x %.0f | mouse %.0f %.0f | DPI %.3f"),
			VX, VY, Sz.X, Sz.Y, G.GetLocalSize().X, G.GetLocalSize().Y, G.Scale, HUD ? HUD->LastCanvas.X : -1.f, HUD ? HUD->LastCanvas.Y : -1.f, MX, MY,
			FPlatformApplicationMisc::GetDPIScaleFactorAtPoint(0, 0));
	}));
// Sends a mouse event through Slate as if from the mouse (0 move, 1 left down, 2 left up), at viewport pixel coordinates.
static void SLSendMouse(int32 Kind, FVector2D Px, FVector2D PrevPx, bool bLeftHeld)
{
	if (!GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport) return;
	TSharedPtr<SViewport> VW = GEngine->GameViewport->GetGameViewportWidget();
	if (!VW.IsValid()) return;
	const FGeometry G = VW->GetCachedGeometry();
	const FVector2D LS = G.GetLocalSize();
	const FIntPoint Sz = GEngine->GameViewport->Viewport->GetSizeXY();
	auto ToScreen = [&](const FVector2D& P) { return FVector2D(G.LocalToAbsolute(FVector2D(P.X * LS.X / FMath::Max(1, Sz.X), P.Y * LS.Y / FMath::Max(1, Sz.Y)))); };
	TSet<FKey> Pressed;
	if (bLeftHeld) Pressed.Add(EKeys::LeftMouseButton);
	FSlateApplication& App = FSlateApplication::Get();
	const FVector2D A = ToScreen(Px), B = ToScreen(PrevPx);
	if (Kind == 0) App.ProcessMouseMoveEvent(FPointerEvent(0, A, B, Pressed, EKeys::Invalid, 0.f, FModifierKeysState()));
	else if (Kind == 1) App.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, A, A, Pressed, EKeys::LeftMouseButton, 0.f, FModifierKeysState()));
	else App.ProcessMouseButtonUpEvent(FPointerEvent(0, A, A, TSet<FKey>(), EKeys::LeftMouseButton, 0.f, FModifierKeysState()));
}
static FAutoConsoleCommandWithWorldAndArgs GSlCamLog(TEXT("sl.CamLog"), TEXT("sl.CamLog: log the camera (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		ASLScene* S = SLS(W);
		if (!PC || !S || !PC->PlayerCameraManager) return;
		const FVector L = PC->PlayerCameraManager->GetCameraLocation(); const FRotator R = PC->PlayerCameraManager->GetCameraRotation();
		const FVector Car = S->TargetBackAt(S->T);
		UE_LOG(LogSightlines, Display, TEXT("CAM %s: cam %d at (%.0f, %.0f, %.0f) yaw %.1f pitch %.1f | follow %d speed %.0f | car (%.0f, %.0f, %.0f), %.1f m away, %.1f deg off centre | Z%.1f"),
			Args.Num() ? *Args[0] : TEXT(""), int32(PC->Cam), L.X, L.Y, L.Z, R.Yaw, R.Pitch, PC->bGodFollow ? 1 : 0, PC->FreeSpeed, Car.X, Car.Y, Car.Z,
			FVector::Distance(L, Car) / 100.f, FMath::RadiansToDegrees(FMath::Acos(FVector::DotProduct(R.Vector(), (Car - L).GetSafeNormal()))), S->Case.FrameAt(S->T));
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlTestKey(TEXT("sl.TestKey"), TEXT("sl.TestKey <key> <seconds>: hold a key through Slate (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (!W || Args.Num() < 1) return;
		const FKey Key(*Args[0]);
		const float Secs = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.1f;
		FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(Key, FModifierKeysState(), 0, false, 0, 0));
		FTimerHandle H;
		W->GetTimerManager().SetTimer(H, [Key]() { FSlateApplication::Get().ProcessKeyUpEvent(FKeyEvent(Key, FModifierKeysState(), 0, false, 0, 0)); }, FMath::Max(0.02f, Secs), false);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlTestWheel(TEXT("sl.TestWheel"), TEXT("sl.TestWheel <x> <y> <notches>: mouse wheel at a viewport pixel, through Slate (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (Args.Num() < 3 || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport) return;
		TSharedPtr<SViewport> VW = GEngine->GameViewport->GetGameViewportWidget();
		if (!VW.IsValid()) return;
		const FGeometry G = VW->GetCachedGeometry();
		const FVector2D LS = G.GetLocalSize();
		const FIntPoint Sz = GEngine->GameViewport->Viewport->GetSizeXY();
		const FVector2D P(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]));
		const FVector2D A = FVector2D(G.LocalToAbsolute(FVector2D(P.X * LS.X / FMath::Max(1, Sz.X), P.Y * LS.Y / FMath::Max(1, Sz.Y))));
		const int32 N = FCString::Atoi(*Args[2]);
		for (int32 i = 0; i < FMath::Abs(N); ++i)
		{
			FPointerEvent E(0, A, A, TSet<FKey>(), EKeys::Invalid, N > 0 ? 1.f : -1.f, FModifierKeysState());
			FSlateApplication::Get().ProcessMouseWheelOrGestureEvent(E, nullptr);
		}
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlTestDrag(TEXT("sl.TestDrag"), TEXT("sl.TestDrag x0 y0 x1 y1: a left-button drag between viewport pixels: moves the real cursor, presses through Slate, then puts the cursor back (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (!W || Args.Num() < 4 || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport) return;
		const FVector2D P0(FCString::Atof(*Args[0]), FCString::Atof(*Args[1])), P1(FCString::Atof(*Args[2]), FCString::Atof(*Args[3]));
		const FString Mode = Args.Num() > 4 ? Args[4] : FString();
		const bool bRight = Mode == TEXT("right") || Mode == TEXT("middle") || Mode == TEXT("left3d") || Mode == TEXT("altleft3d");
		const FKey Btn = Mode == TEXT("middle") ? EKeys::MiddleMouseButton : ((Mode == TEXT("left3d") || Mode == TEXT("altleft3d")) ? EKeys::LeftMouseButton : EKeys::RightMouseButton);
		const bool bAlt = Mode == TEXT("altleft3d");
		TWeakObjectPtr<UWorld> WW = W;
		const FVector2D Saved = FSlateApplication::Get().GetCursorPos();
		auto ToScreen = [](const FVector2D& P) {
			TSharedPtr<SViewport> VW = GEngine->GameViewport->GetGameViewportWidget();
			const FGeometry G = VW->GetCachedGeometry();
			const FVector2D LS = G.GetLocalSize();
			const FIntPoint Sz = GEngine->GameViewport->Viewport->GetSizeXY();
			return FVector2D(G.LocalToAbsolute(FVector2D(P.X * LS.X / FMath::Max(1, Sz.X), P.Y * LS.Y / FMath::Max(1, Sz.Y))));
		};
		auto Log = [WW](const TCHAR* What) {
			if (!WW.IsValid()) return;
			ASLScene* S = SLS(WW.Get());
			ASLPlayerController* PC = SLPC(WW.Get());
			float MX = -1, MY = -1;
			if (PC) PC->GetMousePosition(MX, MY);
			if (S && PC) UE_LOG(LogSightlines, Display, TEXT("TESTDRAG %s: t %+.2f (Z%.1f) paused %d, mouse %.0f %.0f, scrubbing %d, timeline %.1f..%.1f | lock %d aim %.1f %.1f free %.1f %.1f cam %d"), What, S->T, S->Case.FrameAt(S->T),
				S->bPaused ? 1 : 0, MX, MY, PC->bScrubbing ? 1 : 0, PC->TlV0, PC->TlV1, PC->bLock ? 1 : 0, PC->Yaw, PC->Pitch, PC->FreeRot.Yaw, PC->FreeRot.Pitch, int32(PC->Cam));
		};
		FSlateApplication::Get().SetCursorPos(ToScreen(P0));
		const int32 Steps = 10;
		for (int32 k = 0; k <= Steps + 3; ++k)
		{
			FTimerHandle H;
			W->GetTimerManager().SetTimer(H, [WW, k, P0, P1, Log, ToScreen, Saved, bRight, Steps, Btn, bAlt]() {
				if (!WW.IsValid()) return;
				FSlateApplication& App = FSlateApplication::Get();
				TSet<FKey> Left; Left.Add(EKeys::LeftMouseButton);
				if (bRight)
				{
					// a drag that captures the mouse: press through Slate, then mouse deltas (what a real drag sends)
					TSet<FKey> Down; Down.Add(Btn);
					const FVector2D A = ToScreen(FMath::Lerp(P0, P1, FMath::Clamp(float(k) / Steps, 0.f, 1.f)));
					const FVector2D A0 = ToScreen(FMath::Lerp(P0, P1, FMath::Clamp(float(k - 1) / Steps, 0.f, 1.f)));
					const FModifierKeysState Mods(false, false, false, false, bAlt, false, false, false, false);
					if (k == 0)
					{
						if (bAlt) App.ProcessKeyDownEvent(FKeyEvent(EKeys::LeftAlt, Mods, 0, false, 0, 0));
						App.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, A, A, Down, Btn, 0.f, Mods));
						Log(TEXT("drag pressed"));
					}
					else if (k <= Steps) App.ProcessMouseMoveEvent(FPointerEvent(0, A, A0, Down, EKeys::Invalid, 0.f, Mods));
					else if (k == Steps + 1) Log(TEXT("drag done, still held"));
					else if (k == Steps + 2)
					{
						App.ProcessMouseButtonUpEvent(FPointerEvent(0, A, A, TSet<FKey>(), Btn, 0.f, FModifierKeysState()));
						if (bAlt) App.ProcessKeyUpEvent(FKeyEvent(EKeys::LeftAlt, FModifierKeysState(), 0, false, 0, 0));
					}
					else { Log(TEXT("drag released")); App.SetCursorPos(Saved); }
					return;
				}
				if (k == 0)
				{
					const FVector2D A = ToScreen(P0);
					App.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, A, A, Left, EKeys::LeftMouseButton, 0.f, FModifierKeysState()));
					Log(TEXT("pressed"));
					return;
				}
				if (k <= Steps)
				{
					App.SetCursorPos(ToScreen(FMath::Lerp(P0, P1, float(k) / Steps)));
					if (k == Steps / 2) Log(TEXT("half way"));
					return;
				}
				if (k == Steps + 1) { Log(TEXT("at the end, still held")); return; }
				if (k == Steps + 2)
				{
					const FVector2D A = ToScreen(P1);
					App.ProcessMouseButtonUpEvent(FPointerEvent(0, A, A, TSet<FKey>(), EKeys::LeftMouseButton, 0.f, FModifierKeysState()));
					return;
				}
				Log(TEXT("released"));
				App.SetCursorPos(Saved);                                   // the user's cursor back where it was
			}, 0.15f + 0.1f * k, false);
		}
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlAim(TEXT("sl.AimAt"), TEXT("sl.AimAt <frame> [head]: manual aim with lead (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) if (Args.Num()) PC->AimAtFrame(FCString::Atof(*Args[0]), Args.Num() > 1 && Args[1] == TEXT("head"));
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlFireAt(TEXT("sl.FireAt"), TEXT("sl.FireAt <frame> [head]: test the geometry with a ballistic trace (testing)"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLPlayerController* PC = SLPC(W);
		ASLScene* S = PC ? PC->Scene() : nullptr;
		if (!S || !Args.Num()) return;
		const float F = FCString::Atof(*Args[0]);
		S->bPaused = false;
		S->Rate = FMath::Abs(S->Rate);
		S->SetTime(S->Case.TAtFrame(F));
		PC->SetCam(ESLCam::Shooter);
		PC->AimAtFrame(F, Args.Num() > 1 && Args[1] == TEXT("head"));
		PC->FireRifle();
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlInspect(TEXT("sl.Inspect"), TEXT("sl.Inspect 0|1|2: look at the rifle from its right, left or above"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		if (ASLPlayerController* PC = SLPC(W)) PC->InspectRifle(Args.Num() ? FCString::Atoi(*Args[0]) : 0);
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlCheck(TEXT("sl.Check"), TEXT("sl.Check: log the window's line of sight to the President at the key frames"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLScene* S = SLS(W);
		if (!S) return;
		for (int32 F : {150, 161, 166, 175, 185, 186, 187, 195, 207, 209, 210, 222, 255, 313})
		{
			FString What;
			const ESLView V = S->ViewFromMuzzle(S->Case.Muzzle, S->TargetBackAt(S->Case.TAtFrame(F)), &What);
			UE_LOG(LogSightlines, Display, TEXT("VIEW Z%d: %s"), F, V == ESLView::Clear ? TEXT("clear") : *What);
		}
	}));
static FAutoConsoleCommandWithWorldAndArgs GSlLog(TEXT("sl.Log"), TEXT("sl.Log: print test shots and documented shots to the log"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W) {
		ASLScene* S = SLS(W);
		if (!S) return;
		for (const FSLShot& Sh : S->Shots)
			UE_LOG(LogSightlines, Display, TEXT("SHOT %d Z%.1f t%+.2f range %.1f ft: %s"), Sh.Index, Sh.Frame, Sh.TFired, Sh.TargetRangeFt, *FString::Join(Sh.Log, TEXT(" | ")));
		for (const FSLDocShot& D : S->DocShots)
		{
			UE_LOG(LogSightlines, Display, TEXT("DOC [%d] %s (%s) fired Z%.1f hit Z%.1f view %s"), D.Scenario, *D.Label, *D.Tag,
				S->Case.FrameAt(D.TFire), D.bUndetermined ? -1.f : S->Case.FrameAt(D.TImpact), *D.ViewAtFire);
			for (int32 li = 0; li < D.Lines.Num(); ++li)
				for (int32 i = 0; i < D.Lines[li].P.Num(); ++i)
				{
					const FVector& Q = D.Lines[li].P[i];
					const float Seg = i ? FVector::Distance(D.Lines[li].P[i - 1], Q) : 0.f;
					UE_LOG(LogSightlines, Display, TEXT("    %s %d.%d  (%.0f, %.0f, %.0f)  +%.1f cm%s  %s"), li ? TEXT("frag") : TEXT("path"), li, i, Q.X, Q.Y, Q.Z, Seg,
						D.Lines[li].Dashed.IsValidIndex(i - 1) && D.Lines[li].Dashed[i - 1] ? TEXT(" dashed") : TEXT(""), *D.Lines[li].Note[i]);
				}
		}
	}));
