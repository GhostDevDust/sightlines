// Small procedural-geometry builder: flat-shaded quads/boxes/prisms, ear-clipped polygons, spheres, cylinders,
// committed to a UProceduralMeshComponent section with vertex colours.
#pragma once
#include "CoreMinimal.h"

class UProceduralMeshComponent;
class UMaterialInterface;

struct FSLMesh
{
	TArray<FVector> V;
	TArray<int32> I;
	TArray<FVector> N;
	TArray<FLinearColor> C;
	TArray<FVector2D> UV;

	/** Set once from a winding test: true if Unreal's front faces need the opposite order to ours. */
	static bool bFlip;

	int32 Add(const FVector& P, const FVector& Nr, const FLinearColor& Col);
	/** Triangle facing the direction Want (winding fixed automatically). */
	void Tri(int32 A, int32 B, int32 Cc, const FVector& Want);
	/** Quad A-B-C-D (in order around the edge) facing Nrm. */
	void Quad(const FVector& A, const FVector& B, const FVector& Cc, const FVector& D, const FVector& Nrm, const FLinearColor& Col);
	/** Oriented box. */
	void Box(const FVector& Center, const FVector& Half, const FQuat& Rot, const FLinearColor& Col);
	/** Box spanning two points along its local X (for beams/rails), with half-sizes in Y and Z. */
	void Beam(const FVector& A, const FVector& B, float HalfY, float HalfZ, const FLinearColor& Col);
	/** Horizontal polygon at height Z (ear clipping, concave ok). */
	void Polygon(const TArray<FVector2D>& P, float Z, bool bUp, const FLinearColor& Col);
	/** Extruded footprint: walls Z0..Z1 facing out, optional top at ZTop. */
	void Prism(const TArray<FVector2D>& P, float Z0, float Z1, const FLinearColor& Wall, bool bTop, float ZTop, const FLinearColor& Top);
	/** Wall strip along a polyline (fences, rails): thickness T, from Z(base)+0 to +H. */
	void Fence(const TArray<FVector>& Pts, float H, float T, const FLinearColor& Col);
	void Sphere(const FVector& Center, float R, const FLinearColor& Col, int32 Detail = 1);
	void Cylinder(const FVector& A, const FVector& B, float R, const FLinearColor& Col, int32 Sides = 12, bool bCaps = true);

	void Commit(UProceduralMeshComponent* PMC, int32 Section, UMaterialInterface* Mat, bool bCollision);
	void Reset() { V.Reset(); I.Reset(); N.Reset(); C.Reset(); UV.Reset(); }
	bool IsEmpty() const { return I.Num() == 0; }

	static float SignedArea(const TArray<FVector2D>& P);
	static bool Triangulate(const TArray<FVector2D>& P, TArray<int32>& OutTris);
	static TArray<FVector2D> Clean(const TArray<FVector2D>& P);
};
