// The reconstructed scene: static geometry from the case data, the motorcade on its documented timeline,
// bystanders, the shooter's rifle and the bullet simulation.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SLCase.h"
#include "SLActors.h"
#include "SLScene.generated.h"

class UProceduralMeshComponent;
class UMaterialInstanceDynamic;
class ADirectionalLight;

struct FSLShot
{
	int32 Index = 0;
	float TFired = 0.f;          // sim seconds from Z133
	float Frame = 0.f;           // Zapruder frame at the trigger pull
	float Rate = 1.f;            // playback speed when fired (slow motion makes it easier)
	FVector Origin = FVector::ZeroVector, Dir = FVector::ForwardVector;
	TArray<FString> Log;         // what the bullet did, in order
	bool bDone = false, bHitTarget = false, bHeadHit = false;
	float TargetRangeFt = 0.f;   // muzzle -> President's back point when fired
	FVector Impact = FVector::ZeroVector;
	TArray<FVector> Trail;
	TArray<float> TrailT;        // sim time at each trail point (lets the path replay forward and backward)
};

/** One drawn line of a bullet (its path, or a fragment), fixed in the world where it happened. */
struct FSLDocLine
{
	TArray<FVector> P;
	TArray<float> T;            // sim time the bullet reaches each point
	TArray<FString> Note;       // what happened at each point
	TArray<bool> Dashed;        // segment i -> i+1 is possible, not established
};

/** A bullet from an official reconstruction, resolved once into static lines. */
struct FSLDocShot
{
	int32 Scenario = 0, Index = 0;
	FString Id, Label, Tag, From, Result, ViewAtFire;
	float Band0 = -1.f, Band1 = -1.f;
	bool bBand = false;
	float TImpact = -1000.f, TFire = -1000.f;   // an undetermined bullet: TImpact -1000, TFire = when it is shown
	bool bUndetermined = false;
	bool bShow = true;
	int32 GhostCar = -1;        // the car the bullet hit: outlined where it was at that moment
	float TRef = 0.f;           // the moment the path is resolved at
	TArray<FSLDocLine> Lines;
	TArray<FString> Notes;
};

struct FSLBullet
{
	FVector P = FVector::ZeroVector, Vel = FVector::ZeroVector;
	float T = 0.f;               // sim time of the bullet's current position
	float Flown = 0.f;
	int32 Shot = 0;
	int32 Bodies = 0;
	bool bAlive = true, bFoliage = false;
	TSet<const ASLPerson*> AlreadyHit;
};

UENUM()
enum class ESLView : uint8 { Clear, Foliage, Structure, OutOfWindow };

/** The 3-D weapon model and where its sights are (rifle frame: X along the bore, origin at the muzzle, cm). */
struct FSLRifleModel
{
	bool bLoaded = false;
	FVector EyeIron = FVector(-77, 0, 2.3), EyeScope = FVector(-83.5, -2.2, 4.4), ScopeCam = FVector(-47.5, -2.2, 4.4);
	FVector FrontTip = FVector(-2.1, 0, 2.15), RearNotch = FVector(-47, 0, 2.25);
	FVector EyeDot = FVector(-71.5, 0, 5.2), DotCenter = FVector(-49, 0, 5.2);
};

UCLASS()
class ASLScene : public AActor
{
	GENERATED_BODY()
public:
	ASLScene();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	bool LoadCase(const FString& CaseId);

	FSLCase Case;
	bool bLoaded = false;
	FString LoadError;

	// --- sim time ---
	float T = 0.f;
	float Rate = 1.f;
	bool bPaused = false;
	void SetTime(float NewT);
	void Restart(float StartT);
	float StartT = -12.f;

	// --- shooting ---
	TArray<FSLShot> Shots;
	TArray<FSLBullet> Bullets;
	float LastShotT = -1000.f;
	int32 RoundsLeft = 4;
	bool CanFire() const;
	float BoltRemaining() const;
	void Fire(const FVector& Muzzle, const FVector& Dir);

	// --- queries ---
	ASLVehicle* Limo() const { return LimoActor; }
	FVector TargetBackAt(float AtT) const;
	FVector TargetHeadAt(float AtT) const;
	float LimoMphAt(float AtT) const;
	ESLView ViewFromMuzzle(const FVector& From, const FVector& To, FString* OutWhat = nullptr) const;
	/** Whether leaves block the segment A-B (and which tree). */
	bool FoliageBlocks(const FVector& A, const FVector& B, FString* OutTree = nullptr) const;
	/** A person by name (bystanders and tracked people; not car occupants). */
	ASLPerson* FindPerson(const FString& Who) const;
	/** Where the shooter's sightline starts: the muzzle. */
	FVector MuzzleAt() const { return Case.Muzzle; }
	/** Show the rifle only while the shooter had it out (stage cases). */
	bool RifleShownAt(float AtT) const { return AtT >= Case.RifleShowT0 && AtT <= Case.RifleShowT1; }
	/** Direction to aim from Muzzle so a bullet meets the President's back (or head) point, leading the car. */
	FVector LeadAim(const FVector& Muzzle, float FireT, bool bHead) const;
	/** Nearest person or car part along a ray at the current time (for ranging the crosshair). */
	float RayToMotorcadeOrPeople(const FVector& Start, const FVector& Dir, float MaxD) const;
	/** Street/surface name under a point (for impact reports). */
	FString SurfaceAt(const FVector& P) const;

	bool bShowSurvey = false;
	bool bShowTrails = true;

	// --- documented shots (official reconstructions) ---
	TArray<FSLDocShot> DocShots;
	bool bDocShotsReady = false;
	int32 Scenario = 0;              // index into Case.Scenarios, -1 = none
	bool bShowLabels = true;         // what happened at each point of a bullet's path
	void ComputeDocShots();
	FVector ResolveWaypoint(const FSLWaypoint& W, float AtT, bool& bOk, int32* OutCar = nullptr) const;
	/** DocShots indices of the bullets in the selected reconstruction, in order. */
	TArray<int32> ActiveBullets() const;

	FSLRifleModel Rifle;
	UPROPERTY() UProceduralMeshComponent* RifleMesh = nullptr;
	bool LoadRifle(const FString& ModelId);
	void SetRifleTransform(const FTransform& X);

	UPROPERTY() TArray<ASLVehicle*> Vehicles;
	UPROPERTY() TArray<ASLPerson*> Bystanders;
	UPROPERTY() ASLVehicle* LimoActor = nullptr;
	UPROPERTY() ASLPerson* TargetPerson = nullptr;     // stage cases: the person the shots were aimed at
	UPROPERTY() ASLPerson* ShooterPerson = nullptr;
	UPROPERTY() ADirectionalLight* Sun = nullptr;

private:
	void BuildTerrain();
	void BuildStreets();
	void BuildBuildings();
	void BuildDepository(const FSLBuildingDef& B);
	void BuildProps();
	void BuildTrees();
	void BuildCrowds();
	void BuildSky();
	/** Tracked people, the rifle's presence and the sun, for the current time. */
	void UpdateWorldAt(float AtT);
	void RunChecks();
	float LastSunT = -1e9f;
	void SpawnMotorcade();
	void SpawnPeople();
	void StepBullets(float SimDt);
	bool StepBullet(FSLBullet& B, FSLShot& Shot, float H);
	void DrawDebug();
	UProceduralMeshComponent* NewMesh(const FString& Name, bool bCollision);
	UMaterialInstanceDynamic* VCMat(float Roughness);

	UPROPERTY() TArray<UProceduralMeshComponent*> Meshes;
	TMap<FString, UMaterialInstanceDynamic*> MatCache;
};

/** Squared distance between segments P0-P1 and Q0-Q1; returns parameter on P. */
float SLSegSegDistSq(const FVector& P0, const FVector& P1, const FVector& Q0, const FVector& Q1, float& OutS);
