#include "SLMesh.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInterface.h"

bool FSLMesh::bFlip = false;

int32 FSLMesh::Add(const FVector& P, const FVector& Nr, const FLinearColor& Col)
{
	V.Add(P); N.Add(Nr); C.Add(Col); UV.Add(FVector2D(P.X + P.Z, P.Y + P.Z) * 0.01f);
	return V.Num() - 1;
}

void FSLMesh::Tri(int32 A, int32 B, int32 Cc, const FVector& Want)
{
	const FVector Cross = FVector::CrossProduct(V[B] - V[A], V[Cc] - V[A]);
	bool bSwap = FVector::DotProduct(Cross, Want) < 0.f;
	if (bFlip) bSwap = !bSwap;
	I.Add(A);
	if (bSwap) { I.Add(Cc); I.Add(B); }
	else { I.Add(B); I.Add(Cc); }
}

void FSLMesh::Quad(const FVector& A, const FVector& B, const FVector& Cc, const FVector& D, const FVector& Nrm, const FLinearColor& Col)
{
	const int32 a = Add(A, Nrm, Col), b = Add(B, Nrm, Col), c = Add(Cc, Nrm, Col), d = Add(D, Nrm, Col);
	Tri(a, b, c, Nrm);
	Tri(a, c, d, Nrm);
}

void FSLMesh::Box(const FVector& Center, const FVector& Half, const FQuat& Rot, const FLinearColor& Col)
{
	const FVector X = Rot.GetAxisX() * Half.X, Y = Rot.GetAxisY() * Half.Y, Z = Rot.GetAxisZ() * Half.Z;
	const FVector Ax = Rot.GetAxisX(), Ay = Rot.GetAxisY(), Az = Rot.GetAxisZ();
	auto P = [&](float sx, float sy, float sz) { return Center + X * sx + Y * sy + Z * sz; };
	Quad(P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), Ax, Col);
	Quad(P(-1, 1, -1), P(-1, -1, -1), P(-1, -1, 1), P(-1, 1, 1), -Ax, Col);
	Quad(P(1, 1, -1), P(-1, 1, -1), P(-1, 1, 1), P(1, 1, 1), Ay, Col);
	Quad(P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), -Ay, Col);
	Quad(P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), Az, Col);
	Quad(P(-1, 1, -1), P(1, 1, -1), P(1, -1, -1), P(-1, -1, -1), -Az, Col);
}

void FSLMesh::Beam(const FVector& A, const FVector& B, float HalfY, float HalfZ, const FLinearColor& Col)
{
	const FVector D = B - A;
	const float L = D.Size();
	if (L < 0.01f) return;
	const FRotator R = D.Rotation();
	Box((A + B) * 0.5f, FVector(L * 0.5f, HalfY, HalfZ), R.Quaternion(), Col);
}

float FSLMesh::SignedArea(const TArray<FVector2D>& P)
{
	double A = 0;
	for (int32 i = 0; i < P.Num(); ++i)
	{
		const FVector2D& p = P[i]; const FVector2D& q = P[(i + 1) % P.Num()];
		A += double(p.X) * q.Y - double(q.X) * p.Y;
	}
	return float(A * 0.5);
}

TArray<FVector2D> FSLMesh::Clean(const TArray<FVector2D>& In)
{
	TArray<FVector2D> P;
	for (const FVector2D& p : In)
		if (P.Num() == 0 || FVector2D::Distance(P.Last(), p) > 1.f) P.Add(p);
	if (P.Num() > 2 && FVector2D::Distance(P[0], P.Last()) < 1.f) P.Pop();
	return P;
}

bool FSLMesh::Triangulate(const TArray<FVector2D>& In, TArray<int32>& OutTris)
{
	OutTris.Reset();
	const int32 NumPts = In.Num();
	if (NumPts < 3) return false;
	TArray<int32> Idx;
	for (int32 i = 0; i < NumPts; ++i) Idx.Add(i);
	const bool bCCW = SignedArea(In) > 0.f;
	auto Cross = [](const FVector2D& a, const FVector2D& b, const FVector2D& c) { return (b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X); };
	auto Inside = [&](const FVector2D& p, const FVector2D& a, const FVector2D& b, const FVector2D& c)
	{
		const float d1 = Cross(a, b, p), d2 = Cross(b, c, p), d3 = Cross(c, a, p);
		const bool hasNeg = (d1 < 0) || (d2 < 0) || (d3 < 0), hasPos = (d1 > 0) || (d2 > 0) || (d3 > 0);
		return !(hasNeg && hasPos);
	};
	int32 Guard = 0;
	while (Idx.Num() > 3 && Guard++ < 10000)
	{
		bool bFound = false;
		for (int32 k = 0; k < Idx.Num(); ++k)
		{
			const int32 i0 = Idx[(k + Idx.Num() - 1) % Idx.Num()], i1 = Idx[k], i2 = Idx[(k + 1) % Idx.Num()];
			const float cr = Cross(In[i0], In[i1], In[i2]);
			if (bCCW ? cr <= 0 : cr >= 0) continue;   // reflex
			bool bEar = true;
			for (int32 m : Idx)
			{
				if (m == i0 || m == i1 || m == i2) continue;
				if (Inside(In[m], In[i0], In[i1], In[i2])) { bEar = false; break; }
			}
			if (!bEar) continue;
			OutTris.Add(i0); OutTris.Add(i1); OutTris.Add(i2);
			Idx.RemoveAt(k);
			bFound = true;
			break;
		}
		if (!bFound) break;
	}
	if (Idx.Num() == 3) { OutTris.Add(Idx[0]); OutTris.Add(Idx[1]); OutTris.Add(Idx[2]); }
	return OutTris.Num() > 0;
}

void FSLMesh::Polygon(const TArray<FVector2D>& In, float Z, bool bUp, const FLinearColor& Col)
{
	const TArray<FVector2D> P = Clean(In);
	TArray<int32> T;
	if (!Triangulate(P, T)) return;
	const FVector Nr = bUp ? FVector::UpVector : FVector::DownVector;
	const int32 Base = V.Num();
	for (const FVector2D& p : P) Add(FVector(p.X, p.Y, Z), Nr, Col);
	for (int32 k = 0; k + 2 < T.Num(); k += 3) Tri(Base + T[k], Base + T[k + 1], Base + T[k + 2], Nr);
}

void FSLMesh::Prism(const TArray<FVector2D>& In, float Z0, float Z1, const FLinearColor& Wall, bool bTop, float ZTop, const FLinearColor& Top)
{
	const TArray<FVector2D> P = Clean(In);
	const int32 NumPts = P.Num();
	if (NumPts < 3) return;
	const float Sgn = SignedArea(P) > 0.f ? 1.f : -1.f;
	for (int32 i = 0; i < NumPts; ++i)
	{
		const FVector2D a = P[i], b = P[(i + 1) % NumPts];
		const FVector2D d = (b - a).GetSafeNormal();
		// outward normal: for a CCW polygon (in X/Y) the outside is to the right of each edge
		const FVector Out = FVector(d.Y, -d.X, 0) * Sgn;
		Quad(FVector(a.X, a.Y, Z0), FVector(b.X, b.Y, Z0), FVector(b.X, b.Y, Z1), FVector(a.X, a.Y, Z1), Out, Wall);
	}
	if (bTop) Polygon(P, ZTop, true, Top);
}

void FSLMesh::Fence(const TArray<FVector>& Pts, float H, float T, const FLinearColor& Col)
{
	for (int32 i = 0; i + 1 < Pts.Num(); ++i)
	{
		const FVector a = Pts[i], b = Pts[i + 1];
		FVector d = b - a; d.Z = 0;
		const float L = d.Size();
		if (L < 1.f) continue;
		const int32 Steps = FMath::Max(1, FMath::CeilToInt(L / 200.f));
		for (int32 s = 0; s < Steps; ++s)
		{
			const FVector p0 = FMath::Lerp(a, b, float(s) / Steps), p1 = FMath::Lerp(a, b, float(s + 1) / Steps);
			const FVector c = (p0 + p1) * 0.5f + FVector(0, 0, H * 0.5f);
			Box(c, FVector((p1 - p0).Size2D() * 0.5f, T * 0.5f, H * 0.5f), FRotator(0, d.Rotation().Yaw, 0).Quaternion(), Col);
		}
	}
}

void FSLMesh::Sphere(const FVector& Center, float R, const FLinearColor& Col, int32 Detail)
{
	// icosphere
	const float t = (1.f + FMath::Sqrt(5.f)) / 2.f;
	TArray<FVector> P = { {-1, t, 0}, {1, t, 0}, {-1, -t, 0}, {1, -t, 0}, {0, -1, t}, {0, 1, t}, {0, -1, -t}, {0, 1, -t},
		{t, 0, -1}, {t, 0, 1}, {-t, 0, -1}, {-t, 0, 1} };
	for (FVector& p : P) p.Normalize();
	TArray<FIntVector> F = { {0, 11, 5}, {0, 5, 1}, {0, 1, 7}, {0, 7, 10}, {0, 10, 11}, {1, 5, 9}, {5, 11, 4}, {11, 10, 2}, {10, 7, 6}, {7, 1, 8},
		{3, 9, 4}, {3, 4, 2}, {3, 2, 6}, {3, 6, 8}, {3, 8, 9}, {4, 9, 5}, {2, 4, 11}, {6, 2, 10}, {8, 6, 7}, {9, 8, 1} };
	for (int32 d = 0; d < Detail; ++d)
	{
		TArray<FIntVector> F2;
		TMap<uint64, int32> Mid;
		auto M = [&](int32 a, int32 b)
		{
			const uint64 Key = (uint64(FMath::Min(a, b)) << 32) | uint64(FMath::Max(a, b));
			if (int32* Found = Mid.Find(Key)) return *Found;
			const int32 Id = P.Add((P[a] + P[b]).GetSafeNormal());
			Mid.Add(Key, Id);
			return Id;
		};
		for (const FIntVector& f : F)
		{
			const int32 a = M(f.X, f.Y), b = M(f.Y, f.Z), c = M(f.Z, f.X);
			F2.Add({f.X, a, c}); F2.Add({f.Y, b, a}); F2.Add({f.Z, c, b}); F2.Add({a, b, c});
		}
		F = F2;
	}
	const int32 Base = V.Num();
	for (const FVector& p : P) Add(Center + p * R, p, Col);
	for (const FIntVector& f : F)
	{
		const FVector Want = (P[f.X] + P[f.Y] + P[f.Z]);
		Tri(Base + f.X, Base + f.Y, Base + f.Z, Want);
	}
}

void FSLMesh::Cylinder(const FVector& A, const FVector& B, float R, const FLinearColor& Col, int32 Sides, bool bCaps)
{
	const FVector Ax = (B - A).GetSafeNormal();
	if (Ax.IsNearlyZero()) return;
	FVector U = FVector::CrossProduct(Ax, FMath::Abs(Ax.Z) < 0.9f ? FVector::UpVector : FVector::ForwardVector).GetSafeNormal();
	FVector W = FVector::CrossProduct(Ax, U);
	const int32 Base = V.Num();
	for (int32 s = 0; s <= Sides; ++s)
	{
		const float Th = 2.f * PI * s / Sides;
		const FVector Rd = U * FMath::Cos(Th) + W * FMath::Sin(Th);
		Add(A + Rd * R, Rd, Col);
		Add(B + Rd * R, Rd, Col);
	}
	for (int32 s = 0; s < Sides; ++s)
	{
		const int32 a = Base + s * 2, b = a + 1, c = a + 2, d = a + 3;
		const FVector Want = (V[a] + V[c]) * 0.5f - (A + Ax * FVector::DotProduct((V[a] + V[c]) * 0.5f - A, Ax));
		Tri(a, c, d, Want);
		Tri(a, d, b, Want);
	}
	if (bCaps)
	{
		for (int32 e = 0; e < 2; ++e)
		{
			const FVector Ctr = e ? B : A;
			const FVector Nr = e ? Ax : -Ax;
			const int32 c0 = Add(Ctr, Nr, Col);
			const int32 First = V.Num();
			for (int32 s = 0; s <= Sides; ++s)
			{
				const float Th = 2.f * PI * s / Sides;
				Add(Ctr + (U * FMath::Cos(Th) + W * FMath::Sin(Th)) * R, Nr, Col);
			}
			for (int32 s = 0; s < Sides; ++s) Tri(c0, First + s, First + s + 1, Nr);
		}
	}
}

void FSLMesh::Commit(UProceduralMeshComponent* PMC, int32 Section, UMaterialInterface* Mat, bool bCollision)
{
	if (!PMC || I.Num() == 0) return;
	TArray<FProcMeshTangent> Tangents;
	PMC->CreateMeshSection_LinearColor(Section, V, I, N, UV, C, Tangents, bCollision);
	if (Mat) PMC->SetMaterial(Section, Mat);
}
