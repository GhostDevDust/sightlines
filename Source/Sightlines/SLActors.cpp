#include "SLActors.h"
#include "Sightlines.h"
#include "SLMesh.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	const TCHAR* MeshPath = TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple");
	const TCHAR* IdlePath = TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle");
	const TCHAR* WalkPath = TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd.MF_Unarmed_Walk_Fwd");
	const TCHAR* JogPath = TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd.MF_Unarmed_Jog_Fwd");
	const TCHAR* SolidPath = TEXT("/Game/Sightlines/Materials/M_Solid.M_Solid");
	constexpr float WalkNative = 295.f, JogNative = 590.f;   // ground speed (cm/s) the walk and jog clips were made at

	USkeletalMesh* MannequinMesh() { static TWeakObjectPtr<USkeletalMesh> M; if (!M.IsValid()) M = LoadObject<USkeletalMesh>(nullptr, MeshPath); return M.Get(); }
	UAnimSequence* IdleAnim() { static TWeakObjectPtr<UAnimSequence> A; if (!A.IsValid()) A = LoadObject<UAnimSequence>(nullptr, IdlePath); return A.Get(); }
	UAnimSequence* MoveAnim(bool bJog)
	{
		static TWeakObjectPtr<UAnimSequence> W, J;
		TWeakObjectPtr<UAnimSequence>& A = bJog ? J : W;
		if (!A.IsValid())
		{
			A = LoadObject<UAnimSequence>(nullptr, bJog ? JogPath : WalkPath);
			if (A.IsValid()) A->bForceRootLock = true;      // the clip walks its root forward: the track does the moving
		}
		return A.Get();
	}

	// Mesh (component) space of the mannequin: +Y forward, +X the figure's left, +Z up.
	const FVector Fwd(0, 1, 0), Up(0, 0, 1), LeftAx(1, 0, 0);

	void RotBone(UPoseableMeshComponent* P, FName Bone, const FVector& Axis, float Deg)
	{
		FTransform T = P->GetBoneTransformByName(Bone, EBoneSpaces::ComponentSpace);
		T.SetRotation(FQuat(Axis.GetSafeNormal(), FMath::DegreesToRadians(Deg)) * T.GetRotation());
		P->SetBoneTransformByName(Bone, T, EBoneSpaces::ComponentSpace);
	}
	/** Rotate Bone about Axis by +/-Deg, whichever moves Child further along Want. */
	void RotToward(UPoseableMeshComponent* P, FName Bone, FName Child, const FVector& Axis, float Deg, const FVector& Want)
	{
		const FVector C0 = P->GetBoneLocationByName(Child, EBoneSpaces::ComponentSpace);
		RotBone(P, Bone, Axis, Deg);
		const FVector C1 = P->GetBoneLocationByName(Child, EBoneSpaces::ComponentSpace);
		RotBone(P, Bone, Axis, -2.f * Deg);
		const FVector C2 = P->GetBoneLocationByName(Child, EBoneSpaces::ComponentSpace);
		if (FVector::DotProduct(C1 - C0, Want) > FVector::DotProduct(C2 - C0, Want)) RotBone(P, Bone, Axis, 2.f * Deg);
	}

	/** Turn Bone (in component space) so the direction to Child points along Want. */
	void AimBone(UPoseableMeshComponent* P, FName Bone, FName Child, const FVector& Want)
	{
		const FVector B = P->GetBoneLocationByName(Bone, EBoneSpaces::ComponentSpace);
		const FVector C = P->GetBoneLocationByName(Child, EBoneSpaces::ComponentSpace);
		const FVector Cur = (C - B).GetSafeNormal(), W = Want.GetSafeNormal();
		if (Cur.IsNearlyZero() || W.IsNearlyZero()) return;
		FTransform T = P->GetBoneTransformByName(Bone, EBoneSpaces::ComponentSpace);
		T.SetRotation(FQuat::FindBetweenNormals(Cur, W) * T.GetRotation());
		P->SetBoneTransformByName(Bone, T, EBoneSpaces::ComponentSpace);
	}

	struct FCapDef { const TCHAR* Part; const TCHAR* A; const TCHAR* B; float R; FVector BOff; bool bHead; };
	const FCapDef CapDefs[] = {
		{TEXT("head"), TEXT("head"), TEXT("head"), 10.5f, FVector(0, 3, 17), true},
		{TEXT("neck / upper back"), TEXT("neck_01"), TEXT("head"), 6.5f, FVector::ZeroVector, false},
		{TEXT("chest / upper back"), TEXT("spine_03"), TEXT("neck_01"), 15.f, FVector::ZeroVector, false},
		{TEXT("abdomen / lower back"), TEXT("pelvis"), TEXT("spine_03"), 14.f, FVector::ZeroVector, false},
		{TEXT("left upper arm"), TEXT("upperarm_l"), TEXT("lowerarm_l"), 5.5f, FVector::ZeroVector, false},
		{TEXT("right upper arm"), TEXT("upperarm_r"), TEXT("lowerarm_r"), 5.5f, FVector::ZeroVector, false},
		{TEXT("left forearm / wrist"), TEXT("lowerarm_l"), TEXT("hand_l"), 4.5f, FVector::ZeroVector, false},
		{TEXT("right forearm / wrist"), TEXT("lowerarm_r"), TEXT("hand_r"), 4.5f, FVector::ZeroVector, false},
		{TEXT("left thigh"), TEXT("thigh_l"), TEXT("calf_l"), 8.f, FVector::ZeroVector, false},
		{TEXT("right thigh"), TEXT("thigh_r"), TEXT("calf_r"), 8.f, FVector::ZeroVector, false},
		{TEXT("left leg"), TEXT("calf_l"), TEXT("foot_l"), 6.f, FVector::ZeroVector, false},
		{TEXT("right leg"), TEXT("calf_r"), TEXT("foot_r"), 6.f, FVector::ZeroVector, false},
	};
}

UMaterialInterface* ASLPerson::SolidMaterial()
{
	static TWeakObjectPtr<UMaterialInterface> M;
	if (!M.IsValid()) M = LoadObject<UMaterialInterface>(nullptr, SolidPath);
	return M.Get();
}

ASLPerson::ASLPerson()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	PoseMesh = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Pose"));
	PoseMesh->SetupAttachment(Root);
	PoseMesh->SetRelativeRotation(FRotator(0, -90, 0));
	PoseMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PoseMesh->SetVisibility(false);
	AnimMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Anim"));
	AnimMesh->SetupAttachment(Root);
	AnimMesh->SetRelativeRotation(FRotator(0, -90, 0));
	AnimMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AnimMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	AnimMesh->SetVisibility(false);
}

void ASLPerson::Setup(const FString& InWho, ESLPose InPose, bool bInTarget)
{
	Who = InWho; Pose = InPose; bTarget = bInTarget;
	USkeletalMesh* Mesh = MannequinMesh();
	if (!Mesh) { UE_LOG(LogSightlines, Error, TEXT("mannequin mesh missing")); return; }
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(SolidMaterial(), this);
	if (MID)
	{
		MID->SetVectorParameterValue(TEXT("Color"), BodyColor(bTarget));
		MID->SetScalarParameterValue(TEXT("Roughness"), 0.55f);
	}
	BodyMID = MID;
	if (Pose == ESLPose::Stand)
	{
		AnimMesh->SetSkeletalMeshAsset(Mesh);
		for (int32 i = 0; i < AnimMesh->GetNumMaterials(); ++i) AnimMesh->SetMaterial(i, MID);
		if (UAnimSequence* Idle = IdleAnim())
		{
			AnimMesh->PlayAnimation(Idle, true);
			AnimMesh->SetPosition(FMath::FRandRange(0.f, Idle->GetPlayLength()), false);
		}
		AnimMesh->SetVisibility(true);
		bUsingAnim = true;
		BackCS = FVector(-5, -10, 140);
		HeadCS = FVector(0, 3, 165);
		return;
	}
	PoseMesh->SetSkinnedAssetAndUpdate(Mesh, false);
	for (int32 i = 0; i < PoseMesh->GetNumMaterials(); ++i) PoseMesh->SetMaterial(i, MID);
	PoseMesh->SetVisibility(true);
	ApplyPose();
}

FVector ASLPerson::BoneCS(FName Bone) const
{
	return PoseMesh->GetBoneLocationByName(Bone, EBoneSpaces::ComponentSpace);
}

void ASLPerson::ApplyPose()
{
	UPoseableMeshComponent* P = PoseMesh;
	const bool bSit = Pose == ESLPose::Sit || Pose == ESLPose::SitCar || Pose == ESLPose::Rider;
	// arms down from the reference A-pose, then a little forward
	for (const TCHAR* S : {TEXT("_l"), TEXT("_r")})
	{
		const FName UpperArm(*(FString(TEXT("upperarm")) + S)), LowerArm(*(FString(TEXT("lowerarm")) + S)), Hand(*(FString(TEXT("hand")) + S));
		RotToward(P, UpperArm, LowerArm, Fwd, 50.f, -Up);
		if (Pose == ESLPose::Rider)
		{
			RotToward(P, UpperArm, LowerArm, LeftAx, 45.f, Fwd);
			RotToward(P, LowerArm, Hand, LeftAx, 35.f, Fwd);
		}
		else if (bSit)
		{
			RotToward(P, UpperArm, LowerArm, LeftAx, 18.f, Fwd);
			RotToward(P, LowerArm, Hand, LeftAx, 65.f, Fwd);
		}
		else if (Pose == ESLPose::StandBoard)
		{
			RotToward(P, LowerArm, Hand, LeftAx, 40.f, Fwd);
		}
	}
	if (Pose == ESLPose::Podium)
		for (const TCHAR* S : {TEXT("_l"), TEXT("_r")})
		{
			// hands forward on the lectern
			const FName UpperArm(*(FString(TEXT("upperarm")) + S)), LowerArm(*(FString(TEXT("lowerarm")) + S)), Hand(*(FString(TEXT("hand")) + S));
			RotToward(P, UpperArm, LowerArm, LeftAx, 22.f, Fwd);
			RotToward(P, LowerArm, Hand, LeftAx, 72.f, Fwd);
		}
	else if (Pose == ESLPose::HandEar)
	{
		// right hand up to the right ear
		AimBone(P, TEXT("upperarm_r"), TEXT("lowerarm_r"), FVector(-0.55f, 0.55f, 0.05f));
		const FVector Ear = BoneCS(TEXT("head")) + FVector(-9.f, 2.f, 11.f);
		AimBone(P, TEXT("lowerarm_r"), TEXT("hand_r"), Ear - BoneCS(TEXT("lowerarm_r")));
		RotToward(P, TEXT("lowerarm_l"), TEXT("hand_l"), LeftAx, 40.f, Fwd);
	}
	else if (Pose == ESLPose::FistUp)
	{
		// right fist raised
		AimBone(P, TEXT("upperarm_r"), TEXT("lowerarm_r"), FVector(-0.38f, 0.22f, 0.90f));
		AimBone(P, TEXT("lowerarm_r"), TEXT("hand_r"), FVector(-0.06f, 0.18f, 1.f));
	}
	if (bSit)
	{
		for (const TCHAR* S : {TEXT("_l"), TEXT("_r")})
		{
			const FName Thigh(*(FString(TEXT("thigh")) + S)), Calf(*(FString(TEXT("calf")) + S)), Foot(*(FString(TEXT("foot")) + S));
			RotToward(P, Thigh, Calf, LeftAx, 88.f, Fwd);    // knees forward
			RotToward(P, Calf, Foot, LeftAx, 85.f, -Up);     // shins down
		}
	}
	else if (Pose == ESLPose::Crouch)
	{
		for (const TCHAR* S : {TEXT("_l"), TEXT("_r")})
		{
			const FName Thigh(*(FString(TEXT("thigh")) + S)), Calf(*(FString(TEXT("calf")) + S)), Foot(*(FString(TEXT("foot")) + S));
			RotToward(P, Thigh, Calf, LeftAx, 100.f, Fwd);   // knees up and forward
			RotToward(P, Calf, Foot, LeftAx, 125.f, -Fwd);   // shins back down to the floor
		}
		RotToward(P, TEXT("spine_01"), TEXT("neck_01"), LeftAx, 28.f, Fwd);    // bent over
		RotBone(P, TEXT("head"), LeftAx, 22.f);                                // eyes up
		const float FootZ = FMath::Min(BoneCS(TEXT("foot_l")).Z, BoneCS(TEXT("foot_r")).Z);
		P->SetRelativeLocation(FVector(0, 0, -FootZ + 9.f));
	}
	else if (Pose == ESLPose::Prone)
	{
		// Lying on the stomach, aiming. Posed in the standing frame - where the head points (+Z) becomes forward and
		// the way the face looks (+Y) becomes down - then the whole body is laid forward onto the ground.
		for (int32 s = 0; s < 2; ++s)
		{
			const float L = s == 0 ? 1.f : -1.f;      // +X is the figure's left
			const FString Sx = s == 0 ? TEXT("_l") : TEXT("_r");
			auto Nm = [&](const TCHAR* B) { return FName(*(FString(B) + Sx)); };
			AimBone(P, Nm(TEXT("upperarm")), Nm(TEXT("lowerarm")), FVector(0.40f * L, 0.55f, 0.73f));   // elbows on the ground ahead of the shoulders
			AimBone(P, Nm(TEXT("lowerarm")), Nm(TEXT("hand")), s == 0 ? FVector(-0.55f, -0.40f, 0.73f) : FVector(0.72f, -0.50f, 0.48f));
			AimBone(P, Nm(TEXT("thigh")), Nm(TEXT("calf")), FVector(0.16f * L, 0.f, -1.f));
		}
		RotToward(P, TEXT("spine_03"), TEXT("neck_01"), LeftAx, 10.f, -Fwd);   // chest up on the elbows
		RotToward(P, TEXT("neck_01"), TEXT("head"), LeftAx, 25.f, -Fwd);
		RotBone(P, TEXT("head"), LeftAx, 30.f);                                // looking ahead along the ground
	}
	else if (Pose == ESLPose::Kneel)
	{
		for (const TCHAR* S : {TEXT("_l"), TEXT("_r")})
		{
			const FName Thigh(*(FString(TEXT("thigh")) + S)), Calf(*(FString(TEXT("calf")) + S)), Foot(*(FString(TEXT("foot")) + S));
			RotToward(P, Thigh, Calf, LeftAx, 15.f, Fwd);
			RotToward(P, Calf, Foot, LeftAx, 95.f, -Fwd);    // shins back along the floor
		}
		// drop the body so the knees touch the floor
		const float KneeZ = FMath::Min(BoneCS(TEXT("calf_l")).Z, BoneCS(TEXT("calf_r")).Z);
		P->SetRelativeLocation(FVector(0, 0, -KneeZ + 6.f));
	}
	BackCS = BoneCS(TEXT("neck_01")) + FVector(-5.f, -10.f, -6.f);
	HeadCS = BoneCS(TEXT("head")) + FVector(0.f, 3.f, 9.f);
	if (Pose == ESLPose::Sit)
	{
		// sitting on a wall/ledge: pelvis bottom at the actor origin
		const float PelvisZ = BoneCS(TEXT("pelvis")).Z;
		P->SetRelativeLocation(FVector(0, 0, -PelvisZ + 8.f));
	}
	if (Pose == ESLPose::Prone)
	{
		// lay the figure face down along the actor's forward axis; the actor's origin sits under the head
		const FQuat Q = FQuat(FRotator(-90.f, 0.f, 0.f)) * FQuat(FRotator(0.f, -90.f, 0.f));
		P->SetRelativeRotation(Q);
		const FVector H = Q.RotateVector(BoneCS(TEXT("head")));
		P->SetRelativeLocation(FVector(-H.X, -H.Y, 13.f));
	}
}

ESLPose ASLPerson::ParsePose(const FString& S)
{
	if (S == TEXT("sit")) return ESLPose::Sit;
	if (S == TEXT("sit_car")) return ESLPose::SitCar;
	if (S == TEXT("kneel")) return ESLPose::Kneel;
	if (S == TEXT("crouch")) return ESLPose::Crouch;
	if (S == TEXT("prone")) return ESLPose::Prone;
	if (S == TEXT("podium")) return ESLPose::Podium;
	if (S == TEXT("hand_ear")) return ESLPose::HandEar;
	if (S == TEXT("fist_up")) return ESLPose::FistUp;
	if (S == TEXT("rider")) return ESLPose::Rider;
	if (S == TEXT("board")) return ESLPose::StandBoard;
	return ESLPose::Stand;
}

namespace
{
	/** Landmarks that ride on a bone and turn with it: offset in the plain standing pose's component space. */
	struct FMarkDef { const TCHAR* Mark; const TCHAR* Bone; const TCHAR* Bone2; FVector Off; };
	const FMarkDef MarkDefs[] = {
		{TEXT("head"), TEXT("head"), nullptr, FVector(0.f, 3.f, 9.f)},
		{TEXT("eyes"), TEXT("head"), nullptr, FVector(0.f, 9.f, 10.f)},
		{TEXT("face"), TEXT("head"), nullptr, FVector(0.f, 11.f, 7.f)},
		{TEXT("head_top"), TEXT("head"), nullptr, FVector(0.f, 2.f, 21.f)},
		{TEXT("ear_right"), TEXT("head"), nullptr, FVector(-8.5f, 0.5f, 11.f)},
		{TEXT("ear_left"), TEXT("head"), nullptr, FVector(8.5f, 0.5f, 11.f)},
		{TEXT("chest"), TEXT("spine_05"), nullptr, FVector(0.f, 13.f, -6.f)},
		{TEXT("chest_left_front"), TEXT("spine_05"), nullptr, FVector(9.f, 12.f, -8.f)},
		{TEXT("chest_right_front"), TEXT("spine_05"), nullptr, FVector(-9.f, 12.f, -8.f)},
		{TEXT("abdomen"), TEXT("spine_02"), nullptr, FVector(0.f, 13.f, 0.f)},
		{TEXT("upper_back"), TEXT("spine_05"), nullptr, FVector(0.f, -12.f, -4.f)},
		{TEXT("arm_right"), TEXT("upperarm_r"), TEXT("lowerarm_r"), FVector::ZeroVector},
		{TEXT("arm_left"), TEXT("upperarm_l"), TEXT("lowerarm_l"), FVector::ZeroVector},
		{TEXT("forearm_right"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector::ZeroVector},
		{TEXT("forearm_left"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector::ZeroVector},
		{TEXT("hand_right"), TEXT("hand_r"), nullptr, FVector::ZeroVector},
		{TEXT("hand_left"), TEXT("hand_l"), nullptr, FVector::ZeroVector},
		{TEXT("pelvis"), TEXT("pelvis"), nullptr, FVector::ZeroVector},
	};
}

void ASLPerson::SetPose(ESLPose NewPose, float HeadYaw)
{
	if (NewPose == CurPose && FMath::IsNearlyEqual(HeadYaw, CurHeadYaw)) return;
	USkinnedAsset* SA = PoseMesh->GetSkinnedAsset();
	if (!SA) return;
	const FReferenceSkeleton& R = SA->GetRefSkeleton();
	for (int32 b = 0; b < R.GetNum(); ++b) PoseMesh->ResetBoneTransformByName(R.GetBoneName(b));
	PoseMesh->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator(0.f, -90.f, 0.f));
	Pose = NewPose;
	ApplyPose();
	if (!FMath::IsNearlyZero(HeadYaw) && NewPose != ESLPose::Prone)
	{
		// + turns the head to the figure's right (the face, +Y, toward -X)
		RotBone(PoseMesh, TEXT("neck_02"), Up, HeadYaw * 0.4f);
		RotBone(PoseMesh, TEXT("head"), Up, HeadYaw * 0.6f);
		HeadCS = BoneCS(TEXT("head")) + (PoseMesh->GetBoneTransformByName(TEXT("head"), EBoneSpaces::ComponentSpace).GetRotation() * HeadRefQ.Inverse()).RotateVector(FVector(0.f, 3.f, 9.f));
	}
	CurPose = NewPose; CurHeadYaw = HeadYaw;
}

void ASLPerson::SetupTracked(const FSLPersonDef& InDef, const FSLCase* InCase)
{
	Def = InDef; Case = InCase; Who = Def.Who; bTarget = Def.bTarget; bTracked = true;
	USkeletalMesh* Mesh = MannequinMesh();
	if (!Mesh) { UE_LOG(LogSightlines, Error, TEXT("mannequin mesh missing")); return; }
	BodyMID = UMaterialInstanceDynamic::Create(SolidMaterial(), this);
	if (BodyMID)
	{
		BodyMID->SetVectorParameterValue(TEXT("Color"), BodyColor(bTarget));
		BodyMID->SetScalarParameterValue(TEXT("Roughness"), 0.55f);
	}
	AnimMesh->SetSkeletalMeshAsset(Mesh);
	for (int32 i = 0; i < AnimMesh->GetNumMaterials(); ++i) AnimMesh->SetMaterial(i, BodyMID);
	PoseMesh->SetSkinnedAssetAndUpdate(Mesh, false);
	for (int32 i = 0; i < PoseMesh->GetNumMaterials(); ++i) PoseMesh->SetMaterial(i, BodyMID);
	Scale = Def.HeightCm > 0.f ? Def.HeightCm / 178.f : 1.f;     // the mannequin stands about 178 cm
	SetActorScale3D(FVector(Scale));

	// the plain standing pose: the bones' reference turn for landmarks that ride on them
	SetPose(ESLPose::Stand, 0.f);
	HeadRefQ = PoseMesh->GetBoneTransformByName(TEXT("head"), EBoneSpaces::ComponentSpace).GetRotation();
	TMap<FName, FQuat> RefQ;
	for (const FMarkDef& M : MarkDefs) RefQ.Add(FName(M.Bone), PoseMesh->GetBoneTransformByName(FName(M.Bone), EBoneSpaces::ComponentSpace).GetRotation());

	// every pose (and head turn) the track uses: landmarks captured once, in the actor's frame
	TArray<TPair<ESLPose, float>> Used;
	Used.Add(TPair<ESLPose, float>(ESLPose::Stand, 0.f));
	for (const FSLTrackKey& K : Def.Track)
	{
		const ESLPose P = ParsePose(K.Pose);
		bool bHave = false;
		for (const auto& U : Used) if (U.Key == P && FMath::IsNearlyEqual(U.Value, K.HeadYaw)) bHave = true;
		if (!bHave) Used.Add(TPair<ESLPose, float>(P, K.HeadYaw));
	}
	for (const auto& U : Used)
	{
		CurPose = ESLPose::None;
		SetPose(U.Key, U.Value);
		TMap<FName, FVector>& Out = PoseMarks.FindOrAdd(MarkKey(U.Key, U.Value));
		const FTransform Rel = PoseMesh->GetRelativeTransform();
		for (const FMarkDef& M : MarkDefs)
		{
			const FTransform BT = PoseMesh->GetBoneTransformByName(FName(M.Bone), EBoneSpaces::ComponentSpace);
			FVector CS = BT.GetLocation() + (BT.GetRotation() * RefQ[FName(M.Bone)].Inverse()).RotateVector(M.Off);
			if (M.Bone2) CS = (CS + PoseMesh->GetBoneLocationByName(FName(M.Bone2), EBoneSpaces::ComponentSpace)) * 0.5f;
			Out.Add(FName(M.Mark), Rel.TransformPosition(CS));
		}
		Out.Add(TEXT("back"), Rel.TransformPosition(BackCS));
		for (const TCHAR* Legacy : {TEXT("throat"), TEXT("back_right"), TEXT("chest_right")})
		{
			FVector CS;
			if (LandmarkCS(FName(Legacy), CS)) Out.Add(FName(Legacy), Rel.TransformPosition(CS));
		}
	}

	// distance walked by each key (drives the walking legs)
	TrackCum.SetNum(Def.Track.Num());
	float Acc = 0.f;
	for (int32 i = 0; i < Def.Track.Num(); ++i)
	{
		if (i > 0 && !Def.Track[i - 1].bHidden) Acc += FVector::Dist2D(Def.Track[i].Pos, Def.Track[i - 1].Pos);
		TrackCum[i] = Acc;
	}
	CurPose = ESLPose::None;
	UpdateAt(Case ? Case->TStart() : 0.f);
}

int32 ASLPerson::SegAt(float T) const
{
	const TArray<FSLTrackKey>& K = Def.Track;
	if (K.Num() == 0 || T < K[0].T) return -1;
	int32 Lo = 0, Hi = K.Num() - 1;
	if (T >= K[Hi].T) return Hi;
	while (Hi - Lo > 1) { const int32 Mid = (Lo + Hi) / 2; if (K[Mid].T <= T) Lo = Mid; else Hi = Mid; }
	return Lo;
}

bool ASLPerson::PresentAt(float T) const
{
	if (!bTracked) return true;
	const int32 i = SegAt(T);
	return i >= 0 && !Def.Track[i].bHidden;
}

ESLPose ASLPerson::PoseAt(float T, float* OutHeadYaw) const
{
	if (!bTracked || Def.Track.Num() == 0) { if (OutHeadYaw) *OutHeadYaw = 0.f; return Pose; }
	const FSLTrackKey& K = Def.Track[FMath::Max(SegAt(T), 0)];
	if (OutHeadYaw) *OutHeadYaw = K.HeadYaw;
	return ParsePose(K.Pose);
}

FTransform ASLPerson::TransformAt(float T) const
{
	if (!bTracked || Def.Track.Num() == 0) return GetActorTransform();
	const TArray<FSLTrackKey>& K = Def.Track;
	const int32 i = FMath::Max(SegAt(T), 0);
	const FSLTrackKey& A = K[i];
	auto KeyZ = [&](const FSLTrackKey& Q) { return Q.bGroundZ ? (Case ? Case->GroundZ(Q.Pos.X, Q.Pos.Y) : 0.f) : float(Q.Pos.Z); };
	FVector P(A.Pos.X, A.Pos.Y, KeyZ(A));
	float Yaw = A.Yaw;
	if (i + 1 < K.Num() && T > A.T && !A.bHidden)
	{
		const FSLTrackKey& B = K[i + 1];
		const float Al = FMath::Clamp((T - A.T) / FMath::Max(B.T - A.T, 1e-3f), 0.f, 1.f);
		const FVector2D XY = FMath::Lerp(FVector2D(A.Pos), FVector2D(B.Pos), Al);
		const float Z = (A.bGroundZ && B.bGroundZ && Case) ? Case->GroundZ(XY.X, XY.Y) : FMath::Lerp(KeyZ(A), KeyZ(B), Al);
		P = FVector(XY.X, XY.Y, Z);
		const FVector2D D = FVector2D(B.Pos) - FVector2D(A.Pos);
		const ESLPose AP = ParsePose(A.Pose);
		if (D.Size() > 60.f && (AP == ESLPose::Stand || AP == ESLPose::Crouch))
			Yaw = FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X));             // walking: facing the way they go
		else
			Yaw = A.Yaw + FMath::FindDeltaAngleDegrees(A.Yaw, B.Yaw) * Al;
	}
	return FTransform(FRotator(0.f, Yaw, 0.f), P, FVector(Scale));
}

void ASLPerson::UpdateAt(float T)
{
	if (!bTracked) return;
	bPresent = PresentAt(T);
	SetActorHiddenInGame(!bPresent || bViewerHidden);
	if (!bPresent) return;
	SetActorTransform(TransformAt(T));
	float HY = 0.f;
	const ESLPose P = PoseAt(T, &HY);
	// walking (or running) between two keys: the legs follow the distance covered, so scrubbing back plays backward
	const int32 i = SegAt(T);
	float Speed = 0.f, Walked = 0.f;
	if (i >= 0 && i + 1 < Def.Track.Num() && !Def.Track[i].bHidden)
	{
		const FSLTrackKey& A = Def.Track[i];
		const FSLTrackKey& B = Def.Track[i + 1];
		const float D = FVector::Dist2D(A.Pos, B.Pos), Dt = FMath::Max(B.T - A.T, 1e-3f);
		Speed = D / Dt;
		Walked = TrackCum[i] + D * FMath::Clamp((T - A.T) / Dt, 0.f, 1.f);
	}
	if (P == ESLPose::Stand && Speed > 25.f)
	{
		const bool bJog = Speed > 330.f;
		if (UAnimSequence* A = MoveAnim(bJog))
		{
			if (CurAnim != A) { AnimMesh->PlayAnimation(A, true); AnimMesh->SetPlayRate(0.f); CurAnim = A; }
			AnimMesh->SetPosition(FMath::Fmod(Walked / ((bJog ? JogNative : WalkNative) * Scale), A->GetPlayLength()), false);
			AnimMesh->SetVisibility(true);
			PoseMesh->SetVisibility(false);
			bUsingAnim = true;
			return;
		}
	}
	if (CurAnim) { AnimMesh->Stop(); CurAnim = nullptr; }
	AnimMesh->SetVisibility(false);
	SetPose(P, HY);
	PoseMesh->SetVisibility(true);
	bUsingAnim = false;
}

bool ASLPerson::LandmarkWorldAt(float T, FName Mark, FVector& Out) const
{
	if (!bTracked)
	{
		FVector CS;
		if (!LandmarkCS(Mark, CS)) return false;
		Out = PoseMesh->GetComponentTransform().TransformPosition(CS);
		return true;
	}
	float HY = 0.f;
	const ESLPose P = PoseAt(T, &HY);
	const TMap<FName, FVector>* M = PoseMarks.Find(MarkKey(P, HY));
	const FVector* L = M ? M->Find(Mark) : nullptr;
	if (!L) return false;
	Out = TransformAt(T).TransformPosition(*L);
	return true;
}

void ASLPerson::SetViewerHidden(bool bHide)
{
	bViewerHidden = bHide;
	SetActorHiddenInGame(!bPresent || bViewerHidden);
}

bool ASLPerson::LandmarkCS(FName Mark, FVector& Out) const
{
	if ((Pose == ESLPose::Stand && !bTracked) || !PoseMesh || !PoseMesh->GetSkinnedAsset()) return false;
	UPoseableMeshComponent* P = PoseMesh;
	auto B = [&](const TCHAR* Bone) { return P->GetBoneLocationByName(FName(Bone), EBoneSpaces::ComponentSpace); };
	// mesh space: +Y forward, +X the figure's left, +Z up (offsets in cm)
	if (Mark == TEXT("back")) { Out = BackCS; return true; }
	if (Mark == TEXT("throat")) { Out = B(TEXT("neck_01")) + FVector(0.f, 7.f, 3.f); return true; }
	if (Mark == TEXT("head_entry")) { Out = B(TEXT("head")) + FVector(-2.5f, -9.5f, 3.f); return true; }   // back of the skull, a little right
	if (Mark == TEXT("head_exit")) { Out = B(TEXT("head")) + FVector(-7.5f, 2.f, 9.f); return true; }     // upper right
	if (Mark == TEXT("back_right")) { Out = B(TEXT("spine_05")) + FVector(-13.f, -8.f, -4.f); return true; } // behind the right armpit
	if (Mark == TEXT("chest_right")) { Out = B(TEXT("spine_03")) + FVector(-7.f, 12.f, -2.f); return true; } // below the right nipple
	if (Mark == TEXT("thigh_left"))
	{
		const FVector Knee = B(TEXT("calf_l")), Hip = B(TEXT("thigh_l"));
		Out = Knee + (Hip - Knee).GetSafeNormal() * 14.f + FVector(0.f, 0.f, 7.f);                       // 5-6 in above the knee, on top
		return true;
	}
	return false;
}

void ASLPerson::GetCapsulesWorld(TArray<FSLCapsule>& Out) const
{
	const bool bAnim = bUsingAnim;
	const USkinnedMeshComponent* M = bAnim ? static_cast<const USkinnedMeshComponent*>(AnimMesh) : static_cast<const USkinnedMeshComponent*>(PoseMesh);
	if (!M || !M->GetSkinnedAsset()) return;
	const FTransform& X = M->GetComponentTransform();
	auto Loc = [&](const TCHAR* Bone) -> FVector
	{
		if (bAnim) return M->GetBoneLocation(FName(Bone), EBoneSpaces::WorldSpace);
		return X.TransformPosition(const_cast<UPoseableMeshComponent*>(PoseMesh)->GetBoneLocationByName(FName(Bone), EBoneSpaces::ComponentSpace));
	};
	for (const FCapDef& D : CapDefs)
	{
		FSLCapsule C;
		C.Part = D.Part; C.R = D.R; C.bHead = D.bHead;
		C.A = Loc(D.A);
		C.B = D.BOff.IsZero() ? Loc(D.B) : C.A + X.TransformVector(D.BOff);
		Out.Add(C);
	}
}

void ASLPerson::GetCapsulesRelative(const FTransform& Frame, TArray<FSLCapsule>& Out) const
{
	TArray<FSLCapsule> W;
	GetCapsulesWorld(W);
	for (FSLCapsule& C : W)
	{
		C.A = Frame.InverseTransformPosition(C.A);
		C.B = Frame.InverseTransformPosition(C.B);
		Out.Add(C);
	}
}

// -------------------------------------------------------------------------------------------------------------------

ASLVehicle::ASLVehicle()
{
	PrimaryActorTick.bCanEverTick = false;
	Body = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Body"));
	RootComponent = Body;
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->bUseAsyncCooking = true;
}

void ASLVehicle::BuildModel()
{
	const float L = Def.LenCm, W = Def.WidCm, HL = L * 0.5f, HW = W * 0.5f;
	const FLinearColor Paint = Def.Color, Chrome(0.55f, 0.56f, 0.58f), Tire(0.02f, 0.02f, 0.02f), Seat(0.05f, 0.06f, 0.1f), Glass(0.35f, 0.42f, 0.48f);
	auto Add = [&](const TCHAR* Part, FVector C, FVector H, FLinearColor Col, bool bSolid = true, FRotator R = FRotator::ZeroRotator, bool bCyl = false)
	{
		FSLBoxPart B; B.Part = Part; B.Center = C; B.Half = H; B.Color = Col; B.bSolid = bSolid; B.Rot = R; B.bCyl = bCyl;
		BoxParts.Add(B);
	};
	if (Def.Model == TEXT("moto"))
	{
		Add(TEXT("motorcycle"), FVector(0, 0, 62), FVector(85, 18, 22), Paint);
		Add(TEXT("motorcycle windshield"), FVector(60, 0, 105), FVector(2, 30, 22), Glass, true, FRotator(-15, 0, 0));
		for (float X : {-70.f, 72.f}) Add(TEXT("motorcycle wheel"), FVector(X, 0, 34), FVector(34, 7, 34), Tire, true, FRotator::ZeroRotator, true);
		Add(TEXT("saddlebag"), FVector(-60, 24, 55), FVector(20, 8, 14), Paint);
		Add(TEXT("saddlebag"), FVector(-60, -24, 55), FVector(20, 8, 14), Paint);
		return;
	}
	const float FrontAxle = HL - 90.f, RearAxle = FrontAxle - Def.WheelbaseCm;
	const float WheelR = 38.f;
	for (float X : {FrontAxle, RearAxle})
		for (float S : {-1.f, 1.f})
			Add(TEXT("wheel"), FVector(X, S * (HW - 16.f), WheelR), FVector(WheelR, 11.f, WheelR), Tire, true, FRotator::ZeroRotator, true);
	const bool bLimo = Def.Model == TEXT("limo");
	const float Belt = bLimo ? 92.f : 90.f;
	const float WindX = bLimo ? 130.f : (HL - 190.f);
	const float TrunkX = bLimo ? -165.f : (-HL + 120.f);
	// hollow body: sides, hood, trunk, floor
	for (float S : {-1.f, 1.f})
		Add(TEXT("side of the car"), FVector(0, S * (HW - 6.f), (Belt + 28.f) * 0.5f), FVector(HL - 4.f, 6.f, (Belt - 28.f) * 0.5f), Paint);
	Add(TEXT("hood"), FVector((WindX + HL) * 0.5f, 0, (Belt - 4.f + 30.f) * 0.5f), FVector((HL - WindX) * 0.5f, HW - 12.f, (Belt - 4.f - 30.f) * 0.5f), Paint);
	Add(TEXT("trunk"), FVector((TrunkX - HL) * 0.5f, 0, (Belt - 2.f + 30.f) * 0.5f), FVector((TrunkX + HL) * 0.5f, HW - 12.f, (Belt - 2.f - 30.f) * 0.5f), Paint);
	Add(TEXT("floor"), FVector((WindX + TrunkX) * 0.5f, 0, 33.f), FVector((WindX - TrunkX) * 0.5f, HW - 12.f, 5.f), Seat);
	Add(TEXT("front bumper"), FVector(HL + 4.f, 0, 42.f), FVector(5.f, HW - 4.f, 7.f), Chrome);
	Add(TEXT("rear bumper"), FVector(-HL - 4.f, 0, 42.f), FVector(5.f, HW - 4.f, 7.f), Chrome);
	// windshield (raked) and its chrome header
	Add(TEXT("windshield"), FVector(WindX - 8.f, 0, Belt + 21.f), FVector(1.5f, HW - 14.f, 21.f), Glass, true, FRotator(-28.f, 0, 0));
	Add(TEXT("windshield chrome"), FVector(WindX - 19.f, 0, Belt + 41.f), FVector(2.5f, HW - 12.f, 1.8f), Chrome);
	if (Def.Model == TEXT("sedan"))
	{
		// closed car: roof and windows
		Add(TEXT("roof"), FVector(-25.f, 0, 142.f), FVector(110.f, HW - 10.f, 4.f), Paint);
		Add(TEXT("windows"), FVector(-25.f, 0, 116.f), FVector(108.f, HW - 9.f, 22.f), Glass);
	}
	// seats (cushion tops at 57 rear, 50 jump, 52 front)
	auto SeatAt = [&](const TCHAR* Part, float BackFaceX, float Depth, float Top, float YC, float HalfW)
	{
		Add(Part, FVector(BackFaceX + Depth * 0.5f, YC, (Top + 38.f) * 0.5f), FVector(Depth * 0.5f, HalfW, (Top - 38.f) * 0.5f), Seat, false);
		Add(Part, FVector(BackFaceX - 7.f, YC, Top + 22.f), FVector(7.f, HalfW, 24.f), Seat, false);
	};
	if (bLimo)
	{
		SeatAt(TEXT("rear seat"), -128.f, 55.f, 57.f, 0.f, HW - 14.f);
		SeatAt(TEXT("jump seat"), -48.f, 38.f, 50.f, -48.f, 26.f);
		SeatAt(TEXT("jump seat"), -48.f, 38.f, 50.f, 45.f, 26.f);
		SeatAt(TEXT("front seat"), 38.f, 50.f, 52.f, 0.f, HW - 14.f);
		// the stainless grab bar over the jump seats
		Add(TEXT("grab bar"), FVector(-8.f, 0, 128.f), FVector(2.5f, HW - 8.f, 2.5f), Chrome);
		for (float S : {-1.f, 1.f}) Add(TEXT("grab bar"), FVector(-8.f, S * (HW - 8.f), 110.f), FVector(2.5f, 2.5f, 18.f), Chrome);
		// fender flags (US and presidential)
		for (float S : {-1.f, 1.f})
		{
			Add(TEXT("flag staff"), FVector(HL - 40.f, S * (HW - 18.f), Belt + 20.f), FVector(0.8f, 0.8f, 20.f), Chrome, false);
			Add(TEXT("flag"), FVector(HL - 55.f, S * (HW - 18.f), Belt + 33.f), FVector(15.f, 0.5f, 9.f),
				S < 0 ? FLinearColor(0.6f, 0.05f, 0.05f) : FLinearColor(0.05f, 0.08f, 0.3f), false);
		}
	}
	else
	{
		const float Front = Def.LenCm * 0.5f - 230.f;
		SeatAt(TEXT("front seat"), Front - 10.f, 50.f, 52.f, 0.f, HW - 14.f);
		SeatAt(TEXT("rear seat"), Front - 120.f, 52.f, 55.f, 0.f, HW - 14.f);
		if (Def.Model == TEXT("cadillac"))
		{
			SeatAt(TEXT("jump seat"), -8.f, 36.f, 50.f, -45.f, 24.f);
			SeatAt(TEXT("jump seat"), -8.f, 36.f, 50.f, 45.f, 24.f);
			for (float S : {-1.f, 1.f})
				Add(TEXT("running board"), FVector(-10.f, S * (HW + 13.f), 34.f), FVector(150.f, 14.f, 2.5f), Chrome);
		}
	}
}

void ASLVehicle::Setup(const FSLVehicleDef& InDef, const FSLCase* InCase, float InKSeatX)
{
	Def = InDef; Case = InCase; KSeatX = InKSeatX;
	BuildModel();
	FSLMesh M;
	for (const FSLBoxPart& B : BoxParts)
	{
		if (B.bCyl)
		{
			const FVector Ax = B.Rot.Quaternion().GetAxisY();
			M.Cylinder(B.Center - Ax * B.Half.Y, B.Center + Ax * B.Half.Y, B.Half.X, B.Color, 14, true);
		}
		else M.Box(B.Center, B.Half, B.Rot.Quaternion(), B.Color);
	}
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sightlines/Materials/M_VertexColor.M_VertexColor")), this);
	if (MID) MID->SetScalarParameterValue(TEXT("Roughness"), 0.35f);
	M.Commit(Body, 0, MID, false);

	// occupants: place each so the upper-back (K) point sits at the seat target
	const bool bLimo = Def.Model == TEXT("limo");
	for (const FSLSeat& S : Def.Seats)
	{
		ESLPose P = S.bRider ? ESLPose::Rider : (S.bStand ? ESLPose::StandBoard : ESLPose::SitCar);
		ASLPerson* Who = GetWorld()->SpawnActor<ASLPerson>(ASLPerson::StaticClass(), GetActorTransform());
		if (!Who) continue;
		Who->AttachToActor(this, FAttachmentTransformRules::KeepRelativeTransform);
		Who->Setup(S.Who, P, S.bTarget);
		FVector Rel;
		if (P == ESLPose::StandBoard)
		{
			Rel = FVector(S.X, S.Y, 36.f);
		}
		else
		{
			float BackZ = 108.f;
			if (bLimo) BackZ = S.bJump ? Case->KAboveRoadCm - 8.f : (S.X < 0.f ? Case->KAboveRoadCm : 110.f);
			if (P == ESLPose::Rider) BackZ = 128.f;
			const FVector BackActor = FRotator(0, -90, 0).RotateVector(Who->BackPointCS());
			Rel = FVector(S.X, S.Y, BackZ) - BackActor;
		}
		Who->SetActorRelativeLocation(Rel);
		Who->SetActorRelativeRotation(FRotator::ZeroRotator);
		Occupants.Add(Who);
		if (S.bTarget) TargetPerson = Who;
	}
	// capture occupant capsules in car-local space (poses are static)
	const FTransform Me = GetActorTransform();
	for (ASLPerson* Who : Occupants)
	{
		TArray<FSLCapsule> Local;
		Who->GetCapsulesRelative(Me, Local);
		OccCaps.Add(TPair<ASLPerson*, TArray<FSLCapsule>>(Who, Local));
	}
	for (ASLPerson* Who : Occupants)
	{
		const FTransform PX = Who->PoseMesh->GetComponentTransform();
		TMap<FName, FVector>& Marks = Landmarks.FindOrAdd(Who->Who);
		for (const TCHAR* Mark : {TEXT("back"), TEXT("throat"), TEXT("head_entry"), TEXT("head_exit"), TEXT("back_right"), TEXT("chest_right"), TEXT("thigh_left")})
		{
			FVector CS;
			if (Who->LandmarkCS(FName(Mark), CS)) Marks.Add(FName(Mark), Me.InverseTransformPosition(PX.TransformPosition(CS)));
		}
	}
	if (TargetPerson)
	{
		const FTransform PX = TargetPerson->PoseMesh->GetComponentTransform();
		TargetBackLocal = Me.InverseTransformPosition(PX.TransformPosition(TargetPerson->BackPointCS()));
		TargetHeadLocal = Me.InverseTransformPosition(PX.TransformPosition(TargetPerson->HeadPointCS()));
		UE_LOG(LogSightlines, Log, TEXT("target back point in car frame: %s (wanted x %.1f, z %.1f)"), *TargetBackLocal.ToString(), KSeatX, Case->KAboveRoadCm);
	}
}

FTransform ASLVehicle::TransformAt(float T) const
{
	if (!Case) return FTransform::Identity;
	const float D = Case->LimoDAt(T) - KSeatX + Def.GapCm;
	FVector Dir;
	FVector P = Case->PathPoint(D, &Dir);
	const FVector Right(-Dir.Y, Dir.X, 0.f);
	P += Right * Def.LatCm;
	const float HalfWB = FMath::Max(Def.WheelbaseCm * 0.5f, 60.f);
	const FVector F = P + Dir * HalfWB, B = P - Dir * HalfWB;
	const float ZF = Case->GroundZ(F.X, F.Y), ZB = Case->GroundZ(B.X, B.Y);
	P.Z = (ZF + ZB) * 0.5f;
	const float Pitch = FMath::RadiansToDegrees(FMath::Atan2(ZF - ZB, 2.f * HalfWB));
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X));
	return FTransform(FRotator(Pitch, Yaw, 0.f), P);
}

void ASLVehicle::UpdateAt(float T)
{
	SetActorTransform(TransformAt(T));
}

bool ASLVehicle::FindLandmark(const FString& Who, FName Mark, FVector& OutLocal) const
{
	if (const TMap<FName, FVector>* M = Landmarks.Find(Who))
		if (const FVector* P = M->Find(Mark)) { OutLocal = *P; return true; }
	return false;
}

float ASLVehicle::SpeedAt(float T) const
{
	if (!Case) return 0.f;
	return (Case->LimoDAt(T + 0.05f) - Case->LimoDAt(T - 0.05f)) / 0.1f;
}
