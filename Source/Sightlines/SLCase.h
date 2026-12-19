// Case data: everything about one reconstructed event, loaded from Content/Data/<case>/case.json
// (written by Tools/build_case_<case>.py). Units: Unreal cm, X = east, Y = south, Z = up.
#pragma once
#include "CoreMinimal.h"

struct FSLSeat
{
	FString Who;
	float X = 0.f, Y = 0.f;         // car frame, cm (X forward, Y right)
	bool bJump = false, bStand = false, bRider = false, bTarget = false;
};

struct FSLVehicleDef
{
	FString Id, Name, Model;
	float GapCm = 0.f, LatCm = 0.f, LenCm = 500.f, WidCm = 200.f, WheelbaseCm = 300.f;
	FLinearColor Color = FLinearColor::Black;
	TArray<FSLSeat> Seats;
};

struct FSLBuildingDef
{
	FString Key, Name, Mat, Note;
	TArray<FVector2D> Footprint;
	float BaseCm = 0.f, RoofCm = 0.f, ParapetCm = 0.f;
	/** Sloped roofs (fitted to lidar): the wall top at each footprint vertex, and the roof as 3-D polygons. Empty:
	 *  a flat roof at RoofCm with a parapet. */
	TArray<float> TopsCm;
	TArray<TArray<FVector>> RoofFaces;
	bool bWindows = true;               // rows of office windows (flat-roofed city buildings)
	bool bHasWallCol = false, bHasRoofCol = false;
	FLinearColor WallCol = FLinearColor::Gray, RoofCol = FLinearColor::Gray;
};

struct FSLStreetDef
{
	FString Name;
	TArray<FVector2D> Pts;
	float WidthCm = 1200.f, WalkLeftCm = 0.f, WalkRightCm = 0.f;
};

struct FSLPropDef
{
	FString Name, Kind, Mat;
	TArray<FVector2D> Footprint;
	TArray<FVector> Pts;
	FVector Pos = FVector::ZeroVector, Size = FVector::ZeroVector;
	float Yaw = 0.f, BaseCm = 0.f, TopCm = 0.f, HCm = 0.f, DeckTopCm = 0.f, DeckBottomCm = 0.f, RailTopCm = 0.f, WidthCm = 0.f;
	int32 Rows = 0;                     // bleachers: number of rows
	float RiseCm = 40.f, TreadCm = 60.f, RadiusCm = 0.f;
	bool bHasColor = false, bCollide = true;
	FLinearColor Color = FLinearColor::Gray;
};

/** A tree: leaf clusters (x, y, z, radius cm) that block sightlines, on a trunk. */
struct FSLTreeDef
{
	FString Name, Note;
	FVector Pos = FVector::ZeroVector;  // trunk base
	float TopCm = 0.f, RadiusCm = 300.f, TrunkCm = 30.f;
	TArray<FVector4> Leaves;
};

/** A crowd drawn as simple figures (positions illustrative: only the area is documented). */
struct FSLCrowdDef
{
	FString Name, Note;
	TArray<FVector2D> Area;
	float PerM2 = 1.f, HCm = 172.f, ZCm = -1.f;   // ZCm < 0: on the ground
	int32 Seed = 1;
	bool bSeated = false;
	float FaceYaw = 0.f, YawJitter = 30.f;
};

/** A key of a person's documented (or estimated) movement. */
struct FSLTrackKey
{
	float T = 0.f;                      // seconds from the case's zero time
	FVector Pos = FVector::ZeroVector;
	bool bGroundZ = true;               // no z given: on the ground
	float Yaw = 0.f;
	FString Pose;                       // stand | podium | hand_ear | fist_up | sit | kneel | crouch | prone (empty: as before)
	float HeadYaw = 0.f;                // head turned right (+) or left (-) of the body, degrees
	bool bHidden = false;               // not in the scene (or whereabouts unknown) until the next key
	bool bEst = false;                  // position estimated, not documented
	FString Note;
};

/** A named place the god's-eye camera can jump to (O). */
struct FSLSpot
{
	FString Name, Who;                  // Who: follow this person instead of a fixed point
	FVector Pos = FVector::ZeroVector;
	float DistCm = 2000.f;
};

/** A shaded stretch of the timeline (e.g. while the target was on stage). */
struct FSLSpan
{
	float T0 = 0.f, T1 = 0.f;
	FString Label;
	FLinearColor Color = FLinearColor(0.32f, 0.30f, 0.22f, 0.85f);
};

/** A documented distance the scene is checked against at load (logged). */
struct FSLCheck
{
	FString What, Src;
	FString FromWho, FromMark, ToWho, ToMark;   // who empty: the muzzle (from) / the target (to)
	FVector FromP = FVector::ZeroVector, ToP = FVector::ZeroVector;
	bool bFromP = false, bToP = false;
	float T = 0.f, DocFt = 0.f;
};

struct FSLSignDef
{
	FString Name;
	FVector Pos = FVector::ZeroVector;
	float Yaw = 0.f, WCm = 100.f, HCm = 100.f, BottomCm = 180.f;
};

struct FSLPersonDef
{
	FString Who, Pose, Note, Label;
	FVector Pos = FVector::ZeroVector;
	float Yaw = 0.f;
	bool bTarget = false;
	float HeightCm = 0.f;               // > 0: scale the mannequin to this standing height
	TArray<FSLTrackKey> Track;          // empty: stands still at Pos for the whole replay
};

struct FSLEventDef
{
	int32 Frame = -1;      // Zapruder frame, or -1 when only a clock time is known
	float T = 0.f;         // seconds from Z133 (when Frame < 0)
	FString Clock, Text, Src, Kind;
};

struct FSLSurveyPt
{
	int32 Frame = 0;
	float StationFt = 0.f;
	FVector K = FVector::ZeroVector;   // the stand-in's back-wound point (CE 884 "K")
	float AngleDeg = 0.f, LosFt = 0.f;
};

struct FSLViewpoint
{
	FString Name, Note, Look;          // Look: "target", "window", "knoll", "muzzle", "point", "person"
	FVector Eye = FVector::ZeroVector;
	bool bEyeOnTarget = false;         // rides with the President (his seat)
	FString EyeWho;                    // the eye rides on this person's head
	FString LookWho;                   // Look "person": this person's head
	FVector LookAt = FVector::ZeroVector;
	float Fov = 55.f;
};

/** One point on a documented bullet path. */
struct FSLWaypoint
{
	FString At;                        // muzzle | knoll | person | car | world | lerp
	FString Who, Mark, Car, Note;
	FVector P = FVector::ZeroVector;   // car-local (car) or world (world) position, cm
	int32 A = -1, B = -1;              // lerp: between path points A and B
	float LerpT = 0.5f;
	bool bDashed = false;              // the segment leading here is possible, not established
};

struct FSLBranch
{
	int32 From = 0;                    // index of the main-path point the fragment leaves from
	TArray<FSLWaypoint> Path;
};

/** One bullet in an official reconstruction: its path through the documented wounds and marks. */
struct FSLBulletDef
{
	FString Id, Label, From;
	FString Tag;                       // short name for labels in the scene ("CE 399", "shot 2")
	float ImpactFrame = -1.f;          // < 0: time not determined
	float AppearFrame = -1.f;          // when an undetermined bullet is shown
	float Band0 = -1.f, Band1 = -1.f;
	float MuzzleVelFps = 0.f;          // > 0: this bullet's own muzzle velocity (another weapon)
	float DragPerCm = 0.f;             // > 0: that weapon's bullet drag (v = v0 exp(-c x))
	float FireT = -1e9f;               // stage cases: when it was fired (seconds); the impact follows by the flight time
	bool bTimed = false, bAppear = false, bBand = false;   // impact (or fire) time / appear time / band given
	TArray<FSLWaypoint> Path;
	TArray<FSLBranch> Branches;
	TArray<FString> Notes;
};

struct FSLScenario
{
	FString Name, Summary, Src;
	TArray<FSLBulletDef> Bullets;
};

struct FSLCase
{
	bool Load(const FString& Path, FString& OutError);

	FString Id, Title, Subtitle, Notes, ClockAtZ133, ClockNote;

	// terrain height grid (rows run north, i.e. toward -Y)
	FVector2D TerrOrigin = FVector2D::ZeroVector;
	float TerrCell = 200.f;
	int32 NX = 0, NY = 0;
	TArray<float> TerrZ;
	float GroundZ(float X, float Y) const;

	TArray<FSLStreetDef> Streets;
	TArray<TArray<FVector2D>> Grass;
	TArray<FSLBuildingDef> Buildings;
	TArray<FSLPropDef> Props;
	TArray<FSLSignDef> Signs;
	TArray<FSLPersonDef> People;
	TArray<FSLVehicleDef> Vehicles;
	TArray<FSLEventDef> Events;
	TArray<FSLSurveyPt> Survey;
	float SurveyFitRmsFt = 0.f;

	// Texas School Book Depository detail
	FVector2D TsSE = FVector2D::ZeroVector, TsU = FVector2D(1, 0), TsN = FVector2D(0, 1);
	TArray<float> TsFloors;
	float TsBay = 420.f, TsWinW = 94.f, TsMullion = 40.f, TsSill = 64.f, TsWinH = 207.f, TsSashOpen = 41.f, TsWall = 50.f, TsSniperAlong = 144.f;
	float TsSidewalkFt = 0.f, TsLenS = 0.f, TsLenE = 0.f;

	// shooter and rifle
	FVector Muzzle = FVector::ZeroVector;
	float MuzzleFtAsl = 0.f, MuzzleAboveSidewalkFt = 0.f;
	float AimYaw = 0.f, EyeBack = 78.f, EyeUp = 6.f;
	FString RifleName, ScopeName, SightsNote;
	TArray<FString> Sights;           // the sights this case's weapon actually had: "iron", "scope"
	FString RifleModel;               // Content/Data/Models/<RifleModel>.bin/.json
	float DragPerCm = 2.344e-5f;      // v(x) = v0 exp(-c x): c per cm of flight
	float MuzzleVelFps = 2165.f, MinShotInterval = 2.3f, ScopeMag = 4.f, ScopeTrueFov = 3.437f, ScopeFovFt = 18.f;
	int32 Rounds = 4;

	// motorcade path and motion
	TArray<FVector> Path;
	TArray<float> PathCum;            // 2D arc length, cm
	float StationCDcm = 0.f;
	float MotionDt = 0.05f, MotionT0 = -42.f;
	TArray<float> LimoD;              // path distance (cm) of the President's back-wound point
	float Fps = 18.3f;
	int32 Frame0 = 133;
	float LaneOffsetCm = 0.f, KAboveRoadCm = 112.6f, KRightCm = 95.f;

	float SunElevation = 37.f, SunAzimuth = 185.f;

	FVector ZapruderCam = FVector::ZeroVector;
	FVector KnollPoint = FVector::ZeroVector;
	TArray<FSLViewpoint> Viewpoints;
	TArray<FSLScenario> Scenarios;
	FVector OakPos = FVector::ZeroVector;
	float OakTopCm = 0.f, OakRadiusCm = 300.f;
	TArray<FVector4> OakLeaves;       // x, y, z, radius (cm)
	TArray<FSLTreeDef> Trees;         // every tree that can block a sightline (JFK: the oak)
	TArray<FSLCrowdDef> Crowds;

	// --- "stage" cases (an event at one place over a span of clock time, people moving on documented tracks).
	// JFK is a "motorcade" case: time comes from the car's motion and Zapruder frames.
	bool bStage = false;
	double Clock0 = 0.0;              // local clock at T = 0, seconds after midnight
	FString ClockZone, ClockRef;      // "EDT"; what T = 0 is ("the first shot")
	float TimeStart = 0.f, TimeEnd = 0.f, TimeStartAt = 0.f;
	float StepS = 0.f;                // Left/Right step (0: one film frame)
	TArray<float> Rates;              // playback speeds for [ and ]
	FString TargetWho, TargetLabel = TEXT("the President"), ShooterWho, ShooterPlace;
	FString ShooterRig;               // "window" (JFK) | "prone"
	FVector ShooterEye = FVector::ZeroVector;
	float AimYawLimit = 80.f, PitchMin = -75.f, PitchMax = 30.f;
	float RifleShowT0 = -1e9f, RifleShowT1 = 1e9f;
	FString ShooterHudNote;
	FString FilmName, FilmNote, FilmLookWho;
	FVector FilmCam = FVector::ZeroVector;
	float FilmFov = 26.f;
	bool bHasFilm = false;
	TArray<FSLSpot> Spots;
	TArray<FSLSpan> Spans;
	TArray<FVector> SunTrack;         // (t, elevation, azimuth)
	TArray<FSLCheck> Checks;

	FVector PathPoint(float D, FVector* OutDir = nullptr) const;
	float LimoDAt(float T) const;
	float TStart() const { return bStage ? TimeStart : MotionT0; }
	float TEnd() const { return bStage ? TimeEnd : MotionT0 + MotionDt * FMath::Max(0, LimoD.Num() - 1); }
	float FrameAt(float T) const { return Frame0 + T * Fps; }
	float TAtFrame(float F) const { return (F - Frame0) / Fps; }
	/** When an event happened (seconds from T = 0), and whether it sits on the replay timeline at all. */
	float EventT(const FSLEventDef& E) const { return E.Frame >= 0 ? TAtFrame(E.Frame) : E.T; }
	bool EventTimed(const FSLEventDef& E) const { return E.Frame >= 0 || (bStage && E.Kind != TEXT("day") && E.T >= TStart() && E.T <= TEnd()); }
	/** Local clock at time T, e.g. "6:11:33.4 pm". */
	FString ClockAt(float T, int32 Decimals = 0) const;
	/** Seconds a Left/Right press steps. */
	float Step() const { return StepS > 0.f ? StepS : 1.f / Fps; }
	/** Sun elevation and azimuth at time T (from the sun track, or the fixed values). */
	void SunAt(float T, float& OutElev, float& OutAz) const;
};
