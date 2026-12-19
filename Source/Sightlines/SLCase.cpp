#include "SLCase.h"
#include "Sightlines.h"
#include "Misc/FileHelper.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	using FObj = TSharedPtr<FJsonObject>;
	using FArr = TArray<TSharedPtr<FJsonValue>>;

	float Num(const FObj& O, const TCHAR* K, float Def = 0.f)
	{
		double V = Def;
		return (O.IsValid() && O->TryGetNumberField(K, V)) ? float(V) : Def;
	}
	FString Str(const FObj& O, const TCHAR* K)
	{
		FString S;
		if (O.IsValid()) O->TryGetStringField(K, S);
		return S;
	}
	bool Bool(const FObj& O, const TCHAR* K)
	{
		bool B = false;
		if (O.IsValid()) O->TryGetBoolField(K, B);
		return B;
	}
	const FArr* Arr(const FObj& O, const TCHAR* K)
	{
		const FArr* A = nullptr;
		if (O.IsValid()) O->TryGetArrayField(K, A);
		return A;
	}
	FObj Obj(const FObj& O, const TCHAR* K)
	{
		const FObj* P = nullptr;
		if (O.IsValid() && O->TryGetObjectField(K, P)) return *P;
		return nullptr;
	}
	FVector Vec3(const TSharedPtr<FJsonValue>& V)
	{
		const FArr& A = V->AsArray();
		return FVector(A.Num() > 0 ? A[0]->AsNumber() : 0, A.Num() > 1 ? A[1]->AsNumber() : 0, A.Num() > 2 ? A[2]->AsNumber() : 0);
	}
	FVector2D Vec2(const TSharedPtr<FJsonValue>& V)
	{
		const FArr& A = V->AsArray();
		return FVector2D(A.Num() > 0 ? A[0]->AsNumber() : 0, A.Num() > 1 ? A[1]->AsNumber() : 0);
	}
	FVector Vec3F(const FObj& O, const TCHAR* K)
	{
		const FArr* A = Arr(O, K);
		if (!A || A->Num() < 3) return FVector::ZeroVector;
		return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	}
	TArray<FVector2D> Poly2(const FArr* A)
	{
		TArray<FVector2D> P;
		if (A) for (const auto& V : *A) P.Add(Vec2(V));
		return P;
	}
	TArray<FVector> Poly3(const FArr* A)
	{
		TArray<FVector> P;
		if (A) for (const auto& V : *A) P.Add(Vec3(V));
		return P;
	}
	FLinearColor Col(const FObj& O, const TCHAR* K, FLinearColor Def)
	{
		const FArr* A = Arr(O, K);
		if (!A || A->Num() < 3) return Def;
		return FLinearColor((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	}
	/** An sRGB 0-255 colour [r, g, b(, a 0-1)]. */
	bool SCol(const FObj& O, const TCHAR* K, FLinearColor& Out)
	{
		const FArr* A = Arr(O, K);
		if (!A || A->Num() < 3) return false;
		Out = FLinearColor::FromSRGBColor(FColor(uint8((*A)[0]->AsNumber()), uint8((*A)[1]->AsNumber()), uint8((*A)[2]->AsNumber())));
		if (A->Num() > 3) Out.A = (*A)[3]->AsNumber();
		return true;
	}
	bool Has(const FObj& O, const TCHAR* K) { return O.IsValid() && O->HasField(K); }
	TArray<FVector4> Leaves(const FArr* L)
	{
		TArray<FVector4> Out;
		if (L)
			for (const auto& V : *L)
			{
				const FArr& Q = V->AsArray();
				if (Q.Num() >= 4) Out.Add(FVector4(Q[0]->AsNumber(), Q[1]->AsNumber(), Q[2]->AsNumber(), Q[3]->AsNumber()));
			}
		return Out;
	}
}

FString FSLCase::ClockAt(float T, int32 Decimals) const
{
	if (!bStage)
	{
		const int32 Sec = FMath::FloorToInt(30.f * 60.f + T);       // JFK: ~12:30:00 at Z133
		return FString::Printf(TEXT("~12:%02d:%02d pm"), Sec / 60, Sec % 60);
	}
	double S = Clock0 + T;
	S = FMath::Fmod(S + 86400.0 * 4, 86400.0);
	const double Scale = FMath::Pow(10.0, Decimals);
	S = FMath::FloorToDouble(S * Scale + 1e-6) / Scale;
	const int32 Whole = FMath::FloorToInt(S);
	const int32 H24 = Whole / 3600, M = (Whole / 60) % 60, Sc = Whole % 60;
	const int32 H12 = H24 % 12 == 0 ? 12 : H24 % 12;
	FString Out = FString::Printf(TEXT("%d:%02d:%02d"), H12, M, Sc);
	const int32 Frac = FMath::FloorToInt((S - Whole) * Scale + 1e-6);
	if (Decimals == 1) Out += FString::Printf(TEXT(".%d"), Frac);
	else if (Decimals >= 2) Out += FString::Printf(TEXT(".%02d"), Frac);
	return Out + (H24 < 12 ? TEXT(" am") : TEXT(" pm"));
}

void FSLCase::SunAt(float T, float& OutElev, float& OutAz) const
{
	OutElev = SunElevation; OutAz = SunAzimuth;
	if (SunTrack.Num() == 0) return;
	if (T <= SunTrack[0].X) { OutElev = SunTrack[0].Y; OutAz = SunTrack[0].Z; return; }
	for (int32 i = 0; i + 1 < SunTrack.Num(); ++i)
		if (T <= SunTrack[i + 1].X)
		{
			const float A = (T - SunTrack[i].X) / FMath::Max(SunTrack[i + 1].X - SunTrack[i].X, 1e-3f);
			OutElev = FMath::Lerp(SunTrack[i].Y, SunTrack[i + 1].Y, A);
			OutAz = FMath::Lerp(SunTrack[i].Z, SunTrack[i + 1].Z, A);
			return;
		}
	OutElev = SunTrack.Last().Y; OutAz = SunTrack.Last().Z;
}

bool FSLCase::Load(const FString& FilePath, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *FilePath)) { OutError = TEXT("cannot read ") + FilePath; return false; }
	FObj Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid()) { OutError = TEXT("bad JSON in ") + FilePath; return false; }

	Id = Str(Root, TEXT("id")); Title = Str(Root, TEXT("title")); Subtitle = Str(Root, TEXT("subtitle"));
	Notes = Str(Root, TEXT("notes")); ClockAtZ133 = Str(Root, TEXT("clock_at_z133")); ClockNote = Str(Root, TEXT("clock_note"));

	if (FObj St = Obj(Root, TEXT("stage")))
	{
		bStage = true;
		Fps = 1.f; Frame0 = 0;           // no film: "frames" are seconds
		double C0 = 0.0;
		St->TryGetNumberField(TEXT("clock0_s"), C0);
		Clock0 = C0;
		ClockZone = Str(St, TEXT("zone")); ClockRef = Str(St, TEXT("ref"));
		TimeStart = Num(St, TEXT("t_start"), -600.f); TimeEnd = Num(St, TEXT("t_end"), 300.f);
		TimeStartAt = Num(St, TEXT("t_start_at"), TimeStart);
		StepS = Num(St, TEXT("step_s"), 0.1f);
		if (const FArr* R = Arr(St, TEXT("rates"))) for (const auto& V : *R) Rates.Add(float(V->AsNumber()));
		TargetWho = Str(St, TEXT("target")); ShooterWho = Str(St, TEXT("shooter"));
		if (Has(St, TEXT("target_label"))) TargetLabel = Str(St, TEXT("target_label"));
		ShooterPlace = Str(St, TEXT("shooter_place"));
		if (const FArr* A = Arr(St, TEXT("spans")))
			for (const auto& V : *A)
			{
				FObj O = V->AsObject(); FSLSpan Sp;
				Sp.T0 = Num(O, TEXT("t0")); Sp.T1 = Num(O, TEXT("t1")); Sp.Label = Str(O, TEXT("label"));
				SCol(O, TEXT("color"), Sp.Color);
				Spans.Add(Sp);
			}
		if (const FArr* A = Arr(St, TEXT("spots")))
			for (const auto& V : *A)
			{
				FObj O = V->AsObject(); FSLSpot Sp;
				Sp.Name = Str(O, TEXT("name")); Sp.Who = Str(O, TEXT("who")); Sp.Pos = Vec3F(O, TEXT("pos")); Sp.DistCm = Num(O, TEXT("dist_cm"), 2000.f);
				Spots.Add(Sp);
			}
		if (const FArr* A = Arr(St, TEXT("sun_track")))
			for (const auto& V : *A) SunTrack.Add(Vec3(V));
		if (const FArr* A = Arr(St, TEXT("checks")))
			for (const auto& V : *A)
			{
				FObj O = V->AsObject(); FSLCheck Ck;
				Ck.What = Str(O, TEXT("what")); Ck.Src = Str(O, TEXT("src")); Ck.T = Num(O, TEXT("t")); Ck.DocFt = Num(O, TEXT("doc_ft"));
				Ck.FromWho = Str(O, TEXT("from_who")); Ck.FromMark = Str(O, TEXT("from_mark")); Ck.ToWho = Str(O, TEXT("to_who")); Ck.ToMark = Str(O, TEXT("to_mark"));
				Ck.bFromP = Has(O, TEXT("from_p")); Ck.FromP = Vec3F(O, TEXT("from_p"));
				Ck.bToP = Has(O, TEXT("to_p")); Ck.ToP = Vec3F(O, TEXT("to_p"));
				Checks.Add(Ck);
			}
		if (FObj F = Obj(St, TEXT("film")))
		{
			bHasFilm = true;
			FilmName = Str(F, TEXT("name")); FilmNote = Str(F, TEXT("note")); FilmLookWho = Str(F, TEXT("look_who"));
			FilmCam = Vec3F(F, TEXT("pos")); FilmFov = Num(F, TEXT("fov"), 26.f);
		}
	}

	if (FObj T = Obj(Root, TEXT("terrain")))
	{
		const FArr* O = Arr(T, TEXT("origin"));
		if (O && O->Num() >= 2) TerrOrigin = FVector2D((*O)[0]->AsNumber(), (*O)[1]->AsNumber());
		TerrCell = Num(T, TEXT("cell_cm"), 200.f);
		NX = int32(Num(T, TEXT("nx"))); NY = int32(Num(T, TEXT("ny")));
		if (const FArr* Z = Arr(T, TEXT("z_cm")))
		{
			TerrZ.Reserve(Z->Num());
			for (const auto& V : *Z) TerrZ.Add(float(V->AsNumber()));
		}
	}
	if (const FArr* A = Arr(Root, TEXT("streets")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLStreetDef S;
			S.Name = Str(O, TEXT("name")); S.Pts = Poly2(Arr(O, TEXT("pts")));
			S.WidthCm = Num(O, TEXT("width_cm"), 1200); S.WalkLeftCm = Num(O, TEXT("walk_left_cm")); S.WalkRightCm = Num(O, TEXT("walk_right_cm"));
			Streets.Add(S);
		}
	if (const FArr* A = Arr(Root, TEXT("grass")))
		for (const auto& V : *A) Grass.Add(Poly2(&V->AsArray()));
	if (const FArr* A = Arr(Root, TEXT("buildings")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLBuildingDef B;
			B.Key = Str(O, TEXT("key")); B.Name = Str(O, TEXT("name")); B.Mat = Str(O, TEXT("mat"));
			B.Footprint = Poly2(Arr(O, TEXT("footprint")));
			B.BaseCm = Num(O, TEXT("base_cm")); B.RoofCm = Num(O, TEXT("roof_cm")); B.ParapetCm = Num(O, TEXT("parapet_cm"));
			B.Note = Str(O, TEXT("note"));
			if (const FArr* Tp = Arr(O, TEXT("tops_cm"))) for (const auto& TV : *Tp) B.TopsCm.Add(float(TV->AsNumber()));
			if (const FArr* Rf = Arr(O, TEXT("roof_faces"))) for (const auto& FV : *Rf) B.RoofFaces.Add(Poly3(&FV->AsArray()));
			if (Has(O, TEXT("windows"))) B.bWindows = Bool(O, TEXT("windows"));
			B.bHasWallCol = SCol(O, TEXT("wall_color"), B.WallCol);
			B.bHasRoofCol = SCol(O, TEXT("roof_color"), B.RoofCol);
			Buildings.Add(B);
		}
	if (const FArr* A = Arr(Root, TEXT("props")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLPropDef P;
			P.Name = Str(O, TEXT("name")); P.Kind = Str(O, TEXT("kind")); P.Mat = Str(O, TEXT("mat"));
			P.Footprint = Poly2(Arr(O, TEXT("footprint"))); P.Pts = Poly3(Arr(O, TEXT("pts")));
			P.Pos = Vec3F(O, TEXT("pos")); P.Size = Vec3F(O, TEXT("size_cm"));
			P.Yaw = Num(O, TEXT("yaw")); P.BaseCm = Num(O, TEXT("base_cm")); P.TopCm = Num(O, TEXT("top_cm")); P.HCm = Num(O, TEXT("h_cm"));
			P.DeckTopCm = Num(O, TEXT("deck_top_cm")); P.DeckBottomCm = Num(O, TEXT("deck_bottom_cm"));
			P.RailTopCm = Num(O, TEXT("rail_top_cm")); P.WidthCm = Num(O, TEXT("width_cm"));
			P.Rows = int32(Num(O, TEXT("rows"))); P.RiseCm = Num(O, TEXT("rise_cm"), 40.f); P.TreadCm = Num(O, TEXT("tread_cm"), 60.f);
			P.RadiusCm = Num(O, TEXT("radius_cm"));
			P.bHasColor = SCol(O, TEXT("color"), P.Color);
			if (Has(O, TEXT("collide"))) P.bCollide = Bool(O, TEXT("collide"));
			Props.Add(P);
		}
	if (const FArr* A = Arr(Root, TEXT("signs")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLSignDef S;
			S.Name = Str(O, TEXT("name")); S.Pos = Vec3F(O, TEXT("pos")); S.Yaw = Num(O, TEXT("yaw"));
			S.WCm = Num(O, TEXT("w_cm"), 100); S.HCm = Num(O, TEXT("h_cm"), 100); S.BottomCm = Num(O, TEXT("bottom_cm"), 180);
			Signs.Add(S);
		}
	if (const FArr* A = Arr(Root, TEXT("people")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLPersonDef P;
			P.Who = Str(O, TEXT("who")); P.Pose = Str(O, TEXT("pose")); P.Note = Str(O, TEXT("note"));
			P.Pos = Vec3F(O, TEXT("pos")); P.Yaw = Num(O, TEXT("yaw"));
			P.Label = Str(O, TEXT("label")); P.bTarget = Bool(O, TEXT("target")); P.HeightCm = Num(O, TEXT("height_cm"));
			if (const FArr* Tr = Arr(O, TEXT("track")))
			{
				FString LastPose = P.Pose.IsEmpty() ? FString(TEXT("stand")) : P.Pose;
				for (const auto& KV : *Tr)
				{
					FObj KO = KV->AsObject(); FSLTrackKey K;
					K.T = Num(KO, TEXT("t"));
					const FArr* Pa = Arr(KO, TEXT("pos"));
					if (Pa && Pa->Num() >= 2)
					{
						K.Pos = FVector((*Pa)[0]->AsNumber(), (*Pa)[1]->AsNumber(), Pa->Num() > 2 ? (*Pa)[2]->AsNumber() : 0.0);
						K.bGroundZ = Pa->Num() < 3;
					}
					else if (P.Track.Num()) { K.Pos = P.Track.Last().Pos; K.bGroundZ = P.Track.Last().bGroundZ; }
					K.Yaw = Has(KO, TEXT("yaw")) ? Num(KO, TEXT("yaw")) : (P.Track.Num() ? P.Track.Last().Yaw : P.Yaw);
					K.Pose = Str(KO, TEXT("pose"));
					if (K.Pose.IsEmpty()) K.Pose = LastPose;
					LastPose = K.Pose;
					K.bHidden = Bool(KO, TEXT("hidden")); K.bEst = Bool(KO, TEXT("est")); K.Note = Str(KO, TEXT("note"));
					K.HeadYaw = Num(KO, TEXT("head_yaw"));
					P.Track.Add(K);
				}
				P.Track.StableSort([](const FSLTrackKey& A, const FSLTrackKey& B) { return A.T < B.T; });
				if (P.Track.Num()) { P.Pos = P.Track[0].Pos; P.Yaw = P.Track[0].Yaw; }
			}
			People.Add(P);
		}
	if (const FArr* A = Arr(Root, TEXT("vehicles")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLVehicleDef D;
			D.Id = Str(O, TEXT("id")); D.Name = Str(O, TEXT("name")); D.Model = Str(O, TEXT("model"));
			D.GapCm = Num(O, TEXT("gap_cm")); D.LatCm = Num(O, TEXT("lat_cm")); D.LenCm = Num(O, TEXT("len_cm"), 500);
			D.WidCm = Num(O, TEXT("wid_cm"), 200); D.WheelbaseCm = Num(O, TEXT("wheelbase_cm"), D.LenCm * 0.6f);
			D.Color = Col(O, TEXT("color"), FLinearColor::Black);
			if (const FArr* S = Arr(O, TEXT("seats")))
				for (const auto& SV : *S)
				{
					FObj SO = SV->AsObject(); FSLSeat Seat;
					Seat.Who = Str(SO, TEXT("who")); Seat.X = Num(SO, TEXT("x")); Seat.Y = Num(SO, TEXT("y"));
					Seat.bJump = Bool(SO, TEXT("jump")); Seat.bStand = Bool(SO, TEXT("stand"));
					Seat.bRider = Bool(SO, TEXT("rider")); Seat.bTarget = Bool(SO, TEXT("target"));
					D.Seats.Add(Seat);
				}
			Vehicles.Add(D);
		}
	if (const FArr* A = Arr(Root, TEXT("events")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLEventDef E;
			double F = -1;
			if (O->TryGetNumberField(TEXT("frame"), F)) E.Frame = int32(F);
			E.T = Num(O, TEXT("t")); E.Clock = Str(O, TEXT("clock")); E.Text = Str(O, TEXT("text"));
			E.Src = Str(O, TEXT("src")); E.Kind = Str(O, TEXT("kind"));
			Events.Add(E);
		}
	if (const FArr* A = Arr(Root, TEXT("survey")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLSurveyPt S;
			S.Frame = int32(Num(O, TEXT("frame"))); S.StationFt = Num(O, TEXT("station_ft"));
			S.K = Vec3F(O, TEXT("k")); S.AngleDeg = Num(O, TEXT("angle_deg")); S.LosFt = Num(O, TEXT("los_ft"));
			Survey.Add(S);
		}
	SurveyFitRmsFt = Num(Root, TEXT("survey_fit_rms_ft"));
	KAboveRoadCm = Num(Root, TEXT("k_above_road_cm"), 112.6f);
	KRightCm = Num(Root, TEXT("k_right_cm"), 95.f);
	LaneOffsetCm = Num(Root, TEXT("lane_offset_cm"), 0.f);

	if (FObj T = Obj(Root, TEXT("tsbd")))
	{
		TsSE = FVector2D(Vec3F(T, TEXT("se_corner")));
		if (const FArr* U = Arr(T, TEXT("u_face_south"))) TsU = Vec2(MakeShared<FJsonValueArray>(*U));
		if (const FArr* N = Arr(T, TEXT("n_out_south"))) TsN = Vec2(MakeShared<FJsonValueArray>(*N));
		if (const FArr* Fl = Arr(T, TEXT("floors_cm"))) for (const auto& V : *Fl) TsFloors.Add(float(V->AsNumber()));
		TsBay = Num(T, TEXT("bay_cm"), 420); TsWinW = Num(T, TEXT("win_w_cm"), 94); TsMullion = Num(T, TEXT("mullion_cm"), 40);
		TsSill = Num(T, TEXT("sill_above_floor_cm"), 64); TsWinH = Num(T, TEXT("win_h_cm"), 207);
		TsSashOpen = Num(T, TEXT("sash_open_cm"), 41); TsWall = Num(T, TEXT("wall_cm"), 50);
		TsSniperAlong = Num(T, TEXT("sniper_window_along_cm"), 144); TsSidewalkFt = Num(T, TEXT("sidewalk_ft_asl"));
		TsLenS = Num(T, TEXT("len_s_cm")); TsLenE = Num(T, TEXT("len_e_cm"));
		const FArr* SE = Arr(T, TEXT("se_corner"));
		if (SE && SE->Num() >= 2) TsSE = FVector2D((*SE)[0]->AsNumber(), (*SE)[1]->AsNumber());
	}
	if (FObj S = Obj(Root, TEXT("shooter")))
	{
		Muzzle = Vec3F(S, TEXT("muzzle")); MuzzleFtAsl = Num(S, TEXT("muzzle_ft_asl"));
		MuzzleAboveSidewalkFt = Num(S, TEXT("muzzle_above_sidewalk_ft"));
		AimYaw = Num(S, TEXT("aim_yaw")); EyeBack = Num(S, TEXT("eye_back_cm"), 78); EyeUp = Num(S, TEXT("eye_up_cm"), 6);
		ShooterRig = Str(S, TEXT("rig"));
		if (ShooterRig.IsEmpty()) ShooterRig = TEXT("window");
		ShooterEye = Vec3F(S, TEXT("eye"));
		AimYawLimit = Num(S, TEXT("aim_yaw_limit"), 80.f); PitchMin = Num(S, TEXT("pitch_min"), -75.f); PitchMax = Num(S, TEXT("pitch_max"), 30.f);
		if (const FArr* Rs = Arr(S, TEXT("rifle_show")); Rs && Rs->Num() >= 2) { RifleShowT0 = (*Rs)[0]->AsNumber(); RifleShowT1 = (*Rs)[1]->AsNumber(); }
		ShooterHudNote = Str(S, TEXT("hud_note"));
		if (FObj R = Obj(S, TEXT("rifle")))
		{
			RifleName = Str(R, TEXT("name")); SightsNote = Str(R, TEXT("sights_note")); MuzzleVelFps = Num(R, TEXT("muzzle_velocity_fps"), 2165);
			if (const FArr* Sg = Arr(R, TEXT("sights"))) for (const auto& V : *Sg) Sights.Add(V->AsString());
			RifleModel = Str(R, TEXT("model"));
			MinShotInterval = Num(R, TEXT("min_shot_interval_s"), 2.3f); Rounds = int32(Num(R, TEXT("rounds"), 4));
			DragPerCm = Num(R, TEXT("drag_per_cm"), 2.344e-5f);
			if (FObj Sc = Obj(R, TEXT("scope")))
			{
				ScopeName = Str(Sc, TEXT("name")); ScopeMag = Num(Sc, TEXT("magnification"), 4);
				ScopeTrueFov = Num(Sc, TEXT("true_fov_deg"), 3.437f); ScopeFovFt = Num(Sc, TEXT("fov_ft_at_100yd"), 18);
			}
		}
	}
	if (FObj P = Obj(Root, TEXT("path")))
	{
		Path = Poly3(Arr(P, TEXT("pts")));
		StationCDcm = Num(P, TEXT("station_c_d_cm"));
		PathCum.SetNum(Path.Num());
		float Acc = 0.f;
		for (int32 i = 0; i < Path.Num(); ++i)
		{
			if (i > 0) Acc += FVector2D::Distance(FVector2D(Path[i]), FVector2D(Path[i - 1]));
			PathCum[i] = Acc;
		}
	}
	if (FObj M = Obj(Root, TEXT("timeline_motion")))
	{
		MotionDt = Num(M, TEXT("dt"), 0.05f); MotionT0 = Num(M, TEXT("t0"), -42.f);
		Fps = Num(M, TEXT("fps"), 18.3f); Frame0 = int32(Num(M, TEXT("frame0"), 133));
		if (const FArr* D = Arr(M, TEXT("limo_d_cm"))) for (const auto& V : *D) LimoD.Add(float(V->AsNumber()));
	}
	if (FObj S = Obj(Root, TEXT("sun")))
	{
		SunElevation = Num(S, TEXT("elevation"), 37); SunAzimuth = Num(S, TEXT("azimuth"), 185);
	}
	if (FObj Z = Obj(Root, TEXT("zapruder"))) ZapruderCam = Vec3F(Z, TEXT("pos"));
	KnollPoint = Vec3F(Root, TEXT("knoll_point"));
	if (const FArr* A = Arr(Root, TEXT("viewpoints")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLViewpoint P;
			P.Name = Str(O, TEXT("name")); P.Note = Str(O, TEXT("note")); P.Look = Str(O, TEXT("look")); P.Fov = Num(O, TEXT("fov"), 55);
			FString EyeS;
			if (O->TryGetStringField(TEXT("eye"), EyeS))
			{
				if (EyeS.StartsWith(TEXT("person:"))) P.EyeWho = EyeS.Mid(7);
				else P.bEyeOnTarget = true;
			}
			else P.Eye = Vec3F(O, TEXT("eye"));
			if (P.Look.StartsWith(TEXT("person:"))) { P.LookWho = P.Look.Mid(7); P.Look = TEXT("person"); }
			if (Has(O, TEXT("look_at"))) { P.LookAt = Vec3F(O, TEXT("look_at")); if (P.Look.IsEmpty()) P.Look = TEXT("point"); }
			Viewpoints.Add(P);
		}
	if (const FArr* A = Arr(Root, TEXT("scenarios")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLScenario Sc;
			Sc.Name = Str(O, TEXT("name")); Sc.Summary = Str(O, TEXT("summary")); Sc.Src = Str(O, TEXT("src"));
			auto ReadWp = [&](const FObj& WO)
			{
				FSLWaypoint Wp;
				Wp.At = Str(WO, TEXT("at")); Wp.Who = Str(WO, TEXT("who")); Wp.Mark = Str(WO, TEXT("mark"));
				Wp.Car = Str(WO, TEXT("car")); Wp.Note = Str(WO, TEXT("note")); Wp.P = Vec3F(WO, TEXT("p"));
				Wp.A = int32(Num(WO, TEXT("a"), -1)); Wp.B = int32(Num(WO, TEXT("b"), -1)); Wp.LerpT = Num(WO, TEXT("t"), 0.5f);
				Wp.bDashed = Bool(WO, TEXT("dashed"));
				return Wp;
			};
			if (const FArr* Bl = Arr(O, TEXT("bullets")))
				for (const auto& BV : *Bl)
				{
					FObj BO = BV->AsObject(); FSLBulletDef X;
					X.Id = Str(BO, TEXT("id")); X.Label = Str(BO, TEXT("label")); X.From = Str(BO, TEXT("from")); X.Tag = Str(BO, TEXT("tag"));
					double F = -1;
					if (BO->TryGetNumberField(TEXT("impact_frame"), F)) { X.ImpactFrame = float(F); X.bTimed = true; }
					if (BO->TryGetNumberField(TEXT("appear_frame"), F)) { X.AppearFrame = float(F); X.bAppear = true; }
					if (const FArr* Bd = Arr(BO, TEXT("band")); Bd && Bd->Num() >= 2) { X.Band0 = (*Bd)[0]->AsNumber(); X.Band1 = (*Bd)[1]->AsNumber(); X.bBand = true; }
					// stage cases give times in seconds; stored as "frames" of the case's clock (FrameAt)
					if (BO->TryGetNumberField(TEXT("impact_t"), F)) { X.ImpactFrame = FrameAt(float(F)); X.bTimed = true; }
					if (BO->TryGetNumberField(TEXT("appear_t"), F)) { X.AppearFrame = FrameAt(float(F)); X.bAppear = true; }
					if (const FArr* Bd = Arr(BO, TEXT("band_t")); Bd && Bd->Num() >= 2) { X.Band0 = FrameAt((*Bd)[0]->AsNumber()); X.Band1 = FrameAt((*Bd)[1]->AsNumber()); X.bBand = true; }
					X.MuzzleVelFps = Num(BO, TEXT("mv_fps")); X.DragPerCm = Num(BO, TEXT("drag_per_cm"));
					if (BO->TryGetNumberField(TEXT("fire_t"), F)) { X.FireT = float(F); X.bTimed = true; if (!Has(BO, TEXT("impact_t"))) X.ImpactFrame = FrameAt(float(F)); }
					if (const FArr* Pt = Arr(BO, TEXT("path"))) for (const auto& WV : *Pt) X.Path.Add(ReadWp(WV->AsObject()));
					if (const FArr* Br = Arr(BO, TEXT("branches")))
						for (const auto& RV : *Br)
						{
							FObj RO = RV->AsObject(); FSLBranch Bn;
							Bn.From = int32(Num(RO, TEXT("from")));
							if (const FArr* Pt = Arr(RO, TEXT("path"))) for (const auto& WV : *Pt) Bn.Path.Add(ReadWp(WV->AsObject()));
							X.Branches.Add(Bn);
						}
					if (const FArr* Nt = Arr(BO, TEXT("notes"))) for (const auto& NV : *Nt) X.Notes.Add(NV->AsString());
					Sc.Bullets.Add(X);
				}
			Scenarios.Add(Sc);
		}
	if (FObj O = Obj(Root, TEXT("oak")))
	{
		OakPos = Vec3F(O, TEXT("pos")); OakTopCm = Num(O, TEXT("top_cm")); OakRadiusCm = Num(O, TEXT("radius_cm"), 300);
		OakLeaves = Leaves(Arr(O, TEXT("leaves")));
		if (OakLeaves.Num())
		{
			FSLTreeDef Oak;
			Oak.Name = TEXT("oak tree"); Oak.Pos = OakPos; Oak.TopCm = OakTopCm; Oak.RadiusCm = OakRadiusCm; Oak.TrunkCm = 32.f;
			Oak.Leaves = OakLeaves;
			Trees.Add(Oak);
		}
	}
	if (const FArr* A = Arr(Root, TEXT("trees")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLTreeDef Tr;
			Tr.Name = Str(O, TEXT("name")); Tr.Note = Str(O, TEXT("note"));
			Tr.Pos = Vec3F(O, TEXT("pos")); Tr.TopCm = Num(O, TEXT("top_cm")); Tr.RadiusCm = Num(O, TEXT("radius_cm"), 300.f);
			Tr.TrunkCm = Num(O, TEXT("trunk_cm"), 25.f);
			Tr.Leaves = Leaves(Arr(O, TEXT("leaves")));
			if (Tr.Name.IsEmpty()) Tr.Name = TEXT("tree");
			if (Tr.Leaves.Num()) Trees.Add(Tr);
		}
	if (const FArr* A = Arr(Root, TEXT("crowds")))
		for (const auto& V : *A)
		{
			FObj O = V->AsObject(); FSLCrowdDef Cr;
			Cr.Name = Str(O, TEXT("name")); Cr.Note = Str(O, TEXT("note")); Cr.Area = Poly2(Arr(O, TEXT("area")));
			Cr.PerM2 = Num(O, TEXT("per_m2"), 1.f); Cr.HCm = Num(O, TEXT("h_cm"), 172.f); Cr.ZCm = Num(O, TEXT("z_cm"), -1.f);
			Cr.Seed = int32(Num(O, TEXT("seed"), 1)); Cr.bSeated = Bool(O, TEXT("seated"));
			Cr.FaceYaw = Num(O, TEXT("face_yaw")); Cr.YawJitter = Num(O, TEXT("yaw_jitter"), 30.f);
			if (Cr.Area.Num() >= 3) Crowds.Add(Cr);
		}
	if (!bStage && Rates.Num() == 0) Rates = {0.1f, 0.25f, 0.5f, 1.f, 2.f};
	if (Rates.Num() == 0) Rates = {0.1f, 0.25f, 0.5f, 1.f, 2.f, 5.f, 10.f, 30.f, 60.f, 300.f};
	if (!bHasFilm && !ZapruderCam.IsZero())
	{
		bHasFilm = true;
		FilmName = TEXT("Abraham Zapruder's position on the pedestal"); FilmCam = ZapruderCam; FilmFov = 26.f;
	}
	UE_LOG(LogSightlines, Log, TEXT("case %s (%s): %d people, %d vehicles, %d buildings, %d trees, %d crowds, path %d pts, terrain %dx%d"),
		*Id, bStage ? TEXT("stage") : TEXT("motorcade"), People.Num(), Vehicles.Num(), Buildings.Num(), Trees.Num(), Crowds.Num(), Path.Num(), NX, NY);
	if (bStage) return NX > 1 && NY > 1 && TimeEnd > TimeStart;
	return NX > 1 && NY > 1 && Path.Num() > 1 && LimoD.Num() > 1;
}

float FSLCase::GroundZ(float X, float Y) const
{
	if (NX < 2 || NY < 2) return 0.f;
	const float FI = (X - TerrOrigin.X) / TerrCell;
	const float FJ = (TerrOrigin.Y - Y) / TerrCell;
	const int32 I0 = FMath::Clamp(FMath::FloorToInt(FI), 0, NX - 2);
	const int32 J0 = FMath::Clamp(FMath::FloorToInt(FJ), 0, NY - 2);
	const float TX = FMath::Clamp(FI - I0, 0.f, 1.f), TY = FMath::Clamp(FJ - J0, 0.f, 1.f);
	const float A = FMath::Lerp(TerrZ[J0 * NX + I0], TerrZ[J0 * NX + I0 + 1], TX);
	const float B = FMath::Lerp(TerrZ[(J0 + 1) * NX + I0], TerrZ[(J0 + 1) * NX + I0 + 1], TX);
	return FMath::Lerp(A, B, TY);
}

FVector FSLCase::PathPoint(float D, FVector* OutDir) const
{
	const int32 N = Path.Num();
	if (N < 2) return FVector::ZeroVector;
	int32 I = 0;
	if (D <= 0.f) I = 0;
	else if (D >= PathCum[N - 1]) I = N - 2;
	else
	{
		int32 Lo = 0, Hi = N - 1;
		while (Hi - Lo > 1) { const int32 Mid = (Lo + Hi) / 2; if (PathCum[Mid] <= D) Lo = Mid; else Hi = Mid; }
		I = Lo;
	}
	const float SegLen = FMath::Max(PathCum[I + 1] - PathCum[I], 1e-3f);
	const float T = (D - PathCum[I]) / SegLen;
	const FVector A = Path[I], B = Path[I + 1];
	FVector Dir = (B - A); Dir.Z = 0; Dir.Normalize();
	if (OutDir)
	{
		// heading over a 3 m chord so the cars don't snap at polyline vertices
		const FVector P0 = PathPoint(D - 150.f), P1 = PathPoint(D + 150.f);
		FVector S = P1 - P0; S.Z = 0;
		*OutDir = S.IsNearlyZero() ? Dir : S.GetSafeNormal();
	}
	FVector P = A + (B - A) * T;
	if (D < 0.f) P = A + Dir * D;
	if (D > PathCum[N - 1]) P = B + Dir * (D - PathCum[N - 1]);
	P.Z = GroundZ(P.X, P.Y);
	return P;
}

float FSLCase::LimoDAt(float T) const
{
	if (LimoD.Num() < 2) return 0.f;
	const float F = (T - MotionT0) / MotionDt;
	const int32 I = FMath::Clamp(FMath::FloorToInt(F), 0, LimoD.Num() - 2);
	const float A = FMath::Clamp(F - I, 0.f, 1.f);
	return FMath::Lerp(LimoD[I], LimoD[I + 1], A);
}
