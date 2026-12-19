// Game mode, the viewer pawn, the player controller (cameras, time controls, timeline) and the HUD.
// Sightlines is a replay tool: you watch the documented event from any position, at any speed, forward or back.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/HUD.h"
#include "SLGame.generated.h"

class ASLScene;
class UCameraComponent;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;

UENUM()
enum class ESLCam : uint8 { Shooter, Zapruder, Orbit, Free, Witness, Count };

UENUM()
enum class ESLTrack : uint8 { Back, Head, Manual };

/** Which sight the shooter's view uses. The rifle had both: a 4x scope on a left-side mount, and the fixed iron
 *  sights, which the House Committee's firearms panel said could be used under the scope. */
UENUM()
enum class ESLSight : uint8 { Iron, Scope, Eye, Dot };

UCLASS()
class ASLGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ASLGameMode();
	virtual void StartPlay() override;
	UPROPERTY() ASLScene* Scene = nullptr;
};

UCLASS()
class ASLViewer : public APawn
{
	GENERATED_BODY()
public:
	ASLViewer();
	UPROPERTY(VisibleAnywhere) UCameraComponent* Camera = nullptr;
	/** The shooter's scope, rendered into a corner inset while you watch from elsewhere. */
	UPROPERTY(VisibleAnywhere) USceneCaptureComponent2D* Pip = nullptr;
	/** Soft room light behind the shooter's head (the nest was lit by the other windows, not just this one). */
	UPROPERTY(VisibleAnywhere) class UPointLightComponent* HeadFill = nullptr;
};

UCLASS()
class ASLPlayerController : public APlayerController
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override;
	virtual void PlayerTick(float DeltaTime) override;
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;

	ASLScene* Scene() const;
	void SetCam(ESLCam NewCam);
	bool IsScoped() const { return Cam == ESLCam::Shooter && Sight == ESLSight::Scope; }
	bool IsIron() const { return Cam == ESLCam::Shooter && Sight == ESLSight::Iron; }
	/** A non-magnifying red-dot sight (stage cases): life-size like the iron sights, the dot drawn on the aim point. */
	bool IsDot() const { return Cam == ESLCam::Shooter && Sight == ESLSight::Dot; }
	/** The sight to use where one must be picked (the inset, the rifle placement): the chosen one, or the first real one. */
	ESLSight RealSight() const;
	FString SightName(ESLSight S) const;
	/** The sights this case's weapon really had (from the case data), then the naked eye. */
	TArray<ESLSight> AvailableSights() const;
	void NextSight();
	float ViewFov() const;
	FString ViewName() const;
	FString TrackName() const;
	/** The shooter's eye and aim at time T (tracking the President unless Track is Manual). */
	void ShooterPose(float AtT, ESLTrack Tr, float OYaw, float OPitch, ESLSight Sg, FVector& OutLoc, FRotator& OutRot, FTransform* OutRifle = nullptr) const;
	FVector EyeFor(const FRotator& Aim, ESLSight Sg) const;
	/** Where the rifle sits and where the eye/camera is when the sight line points along Aim. */
	void RigFor(const FQuat& Aim, ESLSight Sg, FQuat& OutRifleRot, FVector& OutOrigin, FVector& OutEye, FVector& OutCam) const;
	FVector OrbitFocusPoint() const;
	FString OrbitFocusName() const;
	/** How many places O cycles through, and how far from the current one the camera sits. */
	int32 NumFocus() const;
	float FocusDist() const;
	/** The case's target ("the President", "Donald Trump"). */
	FString Tgt() const;
	/** Documented moments (seconds) that J jumps between. */
	TArray<float> KeyTimes() const;
	static void TimelineRect(float W, float H, FVector2D& Min, FVector2D& Max);
	/** The show/hide box of bullet I (of N in the shown reconstruction), in the row above the timeline. */
	static bool BulletBoxRect(float W, float H, int32 I, int32 N, FVector2D& Min, FVector2D& Max);
	/** Show or hide the path of the I-th bullet of the shown reconstruction. */
	void ToggleBullet(int32 I);
	void StepTime(float Seconds, bool bPause);
	void SetPip(bool bOn);
	/** Free camera next to the rifle in the window: 0 right side, 1 left side, 2 from above. */
	void InspectRifle(int32 Which);
	int32 InspectIdx = -1;
	UTextureRenderTarget2D* GetPipRT() const { return PipRT; }

	// testing helpers (console only: Sightlines has no fire button)
	void FireRifle();
	void AimAtFrame(float Frame, bool bHead);

	ESLCam Cam = ESLCam::Shooter;
	ESLTrack Track = ESLTrack::Back;           // Manual while the lock is off
	/** Lock on target: the shooter's, Zapruder's and the witnesses' views follow the President. Off: free look
	 *  (hold the right mouse button and move the mouse). */
	bool bLock = true;
	ESLTrack LockPoint = ESLTrack::Back;       // what the lock follows: upper back or head
	FRotator FreeRot = FRotator::ZeroRotator;  // Zapruder / witness view direction while unlocked
	bool bFreeInit = false;                    // free-look direction still to be taken from the view
	void SetLock(bool bOn);
	bool LockApplies() const { return true; }
	/** God's eye (3 and 4): an editor-style camera. Right mouse + move looks; WASD/QE fly (Shift faster, wheel with
	 *  the right button held sets the speed); the wheel moves in and out; middle drag pans; Alt + left drag orbits the
	 *  point at the centre of the view; left drag on the scene moves and turns; F frames the President. With "lock on
	 *  target" the camera rides along with the car. */
	bool IsGod() const { return Cam == ESLCam::Orbit || Cam == ESLCam::Free; }
	bool bGodFollow = true;
	FVector GodCarPrev = FVector::ZeroVector;
	bool bGodCarValid = false;
	bool bGodDrag = false;                     // a left drag that started on the scene (not on the timeline or boxes)
	FVector GodPivot = FVector::ZeroVector;    // what Alt + left drag orbits around
	float GodPivotDist = 2000.f;
	/** The first thing the line through the centre of the view hits (buildings or ground), and its distance. */
	FVector ViewPivot(float& OutDist) const;
	/** Put the god's-eye camera Dist from Target, looking at it, at the current angle or the default one. */
	void GodFrame(const FVector& Target, float Dist, bool bFollow, bool bKeepAngle);
	bool OverHudControl(float MX, float MY) const;
	bool IsLocked() const { return IsGod() ? bGodFollow : bLock; }
	void ToggleLock();
	/** The "Lock on target" box, just above the bullet boxes. */
	static bool LockBoxRect(float W, float H, FVector2D& Min, FVector2D& Max);
	ESLSight Sight = ESLSight::Iron;
	float IronFov = 48.f;                      // life-size on a typical monitor; the wheel zooms in only to inspect
	bool bPip = false;
	float Yaw = 0.f, Pitch = -20.f;            // shooter's aim (manual)
	float OffYaw = 0.f, OffPitch = 0.f;        // nudges on top of tracking
	float LookYaw = 0.f, LookPitch = 0.f;      // Zapruder / witness look offsets
	float ZoomFov = 0.f;                       // 0 = the view's default
	FVector FreePos = FVector::ZeroVector;
	float FreeYaw = 0.f, FreePitch = -20.f, FreeSpeed = 1500.f;
	int32 OrbitFocus = 0;
	float OrbitDist = 3800.f, OrbitYaw = 205.f, OrbitPitch = -38.f;
	int32 WitnessIdx = 0;
	bool bHelp = true;
	int32 NotesPage = 0;                       // Tab: 0 off, 1 the shots, 2 timeline and rifle
	bool bScrubbing = false;
	bool bViewInit = false;
	float TlV0 = -15.f, TlV1 = 25.f;           // visible part of the timeline (seconds from Z133); wheel over it zooms

private:
	void HandlePress(const FKey& Key);
	bool Shift() const { return Held.Contains(EKeys::LeftShift) || Held.Contains(EKeys::RightShift); }
	bool Ctrl() const { return Held.Contains(EKeys::LeftControl) || Held.Contains(EKeys::RightControl); }
	float MouseDX = 0.f, MouseDY = 0.f;
	TSet<FKey> Held;
	UPROPERTY() UTextureRenderTarget2D* PipRT = nullptr;
};

UCLASS()
class ASLHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
private:
	void Panel(float X, float Y, float W, float H, float Alpha = 0.55f);
	void Rect(float X, float Y, float W, float H, const FLinearColor& C);
	float Line(const FString& S, float X, float Y, const FLinearColor& C, float Scale = 1.f, bool bBig = false);
	void ScopeMask(const FVector2D& Center, float R, const FVector2D& BoxMin, const FVector2D& BoxMax);
	void DrawTimeline(class ASLPlayerController* PC, ASLScene* S);
	void DrawPip(class ASLPlayerController* PC, ASLScene* S);
	void DrawNotes(class ASLPlayerController* PC, ASLScene* S);
	/** The row of bullet show/hide boxes above the timeline. */
	void DrawBulletBoxes(class ASLPlayerController* PC, ASLScene* S);
	void DrawLockBox(class ASLPlayerController* PC, ASLScene* S);
	/** What happened at each point of a shown bullet's path, written next to it in the scene. */
	void DrawBulletLabels(class ASLPlayerController* PC, ASLScene* S);
	/** S shortened with "..." to fit MaxW pixels at the given text scale. */
	FString Fit(const FString& S, float MaxW, float Scale);
	float UI = 1.f;
public:
	FVector2D LastCanvas = FVector2D::ZeroVector;     // canvas size at the last draw (the space the HUD lays out in)
};
