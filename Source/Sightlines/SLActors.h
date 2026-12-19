// People (stock mannequins, white; the target red) and motorcade vehicles (procedural, with seated occupants).
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SLCase.h"
#include "SLActors.generated.h"

class UPoseableMeshComponent;
class USkeletalMeshComponent;
class UProceduralMeshComponent;
class UMaterialInterface;

UENUM()
enum class ESLPose : uint8 { Stand, Sit, SitCar, Kneel, Rider, StandBoard, Prone, Crouch, Podium, HandEar, FistUp, None };

/** A body-part capsule used for bullet hits. */
struct FSLCapsule
{
	FName Part;
	FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
	float R = 10.f;
	bool bHead = false;
};

/** A box part of a vehicle (car-local frame): drawn and used as a bullet obstacle. */
struct FSLBoxPart
{
	FString Part;
	FVector Center = FVector::ZeroVector, Half = FVector(10.f);
	FRotator Rot = FRotator::ZeroRotator;
	FLinearColor Color = FLinearColor::Black;
	bool bSolid = true;     // stops bullets
	bool bCyl = false;      // draw as a wheel (cylinder along Y)
};

UCLASS()
class ASLPerson : public AActor
{
	GENERATED_BODY()
public:
	ASLPerson();
	void Setup(const FString& InWho, ESLPose InPose, bool bInTarget);
	/** Upper-back point at the T1 level (where the President's back wound was): the CE 884 "K" point. */
	FVector BackPointCS() const { return BackCS; }
	FVector HeadPointCS() const { return HeadCS; }
	/** A named point on the body in the mesh's component space (posed people): back, throat, head_entry, head_exit,
	 *  back_right, chest_right, thigh_left. */
	bool LandmarkCS(FName Mark, FVector& Out) const;
	/** Capsules in this actor's local frame (posed people) or world (standing, animated). */
	void GetCapsulesWorld(TArray<FSLCapsule>& Out) const;
	/** Capsules expressed relative to another transform (used to carry occupants with their car). */
	void GetCapsulesRelative(const FTransform& Frame, TArray<FSLCapsule>& Out) const;

	FString Who;
	ESLPose Pose = ESLPose::Stand;
	bool bTarget = false;

	// --- people who move on a documented track (stage cases) ---
	/** Both meshes, the landmarks of every pose the track uses, ready for UpdateAt. */
	void SetupTracked(const FSLPersonDef& InDef, const FSLCase* InCase);
	bool IsTracked() const { return bTracked; }
	/** Place, pose and animate for sim time T (walking legs follow the distance walked, so scrubbing works). */
	void UpdateAt(float T);
	/** Actor transform, pose, head turn and presence at time T, from the track. */
	FTransform TransformAt(float T) const;
	ESLPose PoseAt(float T, float* OutHeadYaw = nullptr) const;
	bool PresentAt(float T) const;
	/** A body landmark in the world at time T (tracked: from the track; others: now). */
	bool LandmarkWorldAt(float T, FName Mark, FVector& Out) const;
	FSLPersonDef Def;
	static ESLPose ParsePose(const FString& S);
	/** Hidden by the viewer (riding in this person's eyes), on top of the track's presence. */
	void SetViewerHidden(bool bHide);

	UPROPERTY(VisibleAnywhere) USceneComponent* Root = nullptr;
	UPROPERTY(VisibleAnywhere) UPoseableMeshComponent* PoseMesh = nullptr;
	UPROPERTY(VisibleAnywhere) USkeletalMeshComponent* AnimMesh = nullptr;

	static UMaterialInterface* SolidMaterial();
	static FLinearColor BodyColor(bool bTarget) { return bTarget ? FLinearColor(0.80f, 0.02f, 0.02f) : FLinearColor(0.86f, 0.86f, 0.84f); }

private:
	void ApplyPose();
	/** Re-pose the poseable mesh from the reference pose (head turned HeadYaw degrees to the right). */
	void SetPose(ESLPose NewPose, float HeadYaw);
	FVector BoneCS(FName Bone) const;
	FVector BackCS = FVector::ZeroVector, HeadCS = FVector::ZeroVector;
	bool bTracked = false, bUsingAnim = false, bViewerHidden = false, bPresent = true;
	const FSLCase* Case = nullptr;
	ESLPose CurPose = ESLPose::None;
	float CurHeadYaw = 0.f;
	TMap<int32, TMap<FName, FVector>> PoseMarks;     // (pose, head yaw) -> landmark -> actor-local
	TArray<float> TrackCum;                          // distance walked by each key (cm)
	UPROPERTY() class UAnimSequence* CurAnim = nullptr;
	UPROPERTY() class UMaterialInstanceDynamic* BodyMID = nullptr;
	int32 SegAt(float T) const;
	static int32 MarkKey(ESLPose P, float HeadYaw) { return int32(P) * 1000 + FMath::RoundToInt(HeadYaw) + 500; }
	FQuat HeadRefQ = FQuat::Identity;                // the head bone's rotation in the plain standing pose
	float Scale = 1.f;
};

UCLASS()
class ASLVehicle : public AActor
{
	GENERATED_BODY()
public:
	ASLVehicle();
	void Setup(const FSLVehicleDef& InDef, const FSLCase* InCase, float InKSeatX);
	/** Car transform at sim time T (seconds from Z133). */
	FTransform TransformAt(float T) const;
	void UpdateAt(float T);
	/** Occupant capsules in car-local space (captured once after posing). */
	const TArray<TPair<ASLPerson*, TArray<FSLCapsule>>>& LocalCapsules() const { return OccCaps; }
	const TArray<FSLBoxPart>& Parts() const { return BoxParts; }
	ASLPerson* Target() const { return TargetPerson; }
	/** The target's back (K) point and head point in car-local space. */
	FVector TargetBackLocal = FVector::ZeroVector, TargetHeadLocal = FVector::ZeroVector;
	float SpeedAt(float T) const;   // cm/s
	/** A body landmark of one of this car's occupants, in car-local space. */
	bool FindLandmark(const FString& Who, FName Mark, FVector& OutLocal) const;
	/** Car-local landmarks, captured once after the occupants are posed. */
	TMap<FString, TMap<FName, FVector>> Landmarks;

	FSLVehicleDef Def;
	UPROPERTY() TArray<ASLPerson*> Occupants;
	UPROPERTY(VisibleAnywhere) UProceduralMeshComponent* Body = nullptr;

private:
	void BuildModel();
	const FSLCase* Case = nullptr;
	float KSeatX = 0.f;            // limo only: the target's seat X, so the K point rides the survey
	TArray<FSLBoxPart> BoxParts;
	TArray<TPair<ASLPerson*, TArray<FSLCapsule>>> OccCaps;
	ASLPerson* TargetPerson = nullptr;
};
