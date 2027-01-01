#include "PryorsKoukiParts.h"
#include "PryorsWorkshopBuild.h"
#include "PryorsFleetMeshes.h"
#include "PryorsTyreMeshes.h"
#include "PryorsCar.h"
#include "Components/StaticMeshComponent.h"

namespace PryorsKoukiParts
{
    using PryorsFleetMeshes::FGeometry;
    using PryorsFleetMeshes::FPart;

    // FVC uses centimetres, +X towards the nose, +Y towards the passenger door.
    // The common parent is 14 cm above the floor. Its offset is undone only for wheels.
    static FTransform Ride(const FKoukiBuild& Build)
    {
        const double Front=Build.Front.Height*.1, Rear=Build.Rear.Height*.1;
        const FVector Centre(2.95,0.,17.6);
        const FQuat Tilt(FVector::RightVector,-FMath::Asin((Front-Rear)/252.5));
        return FTransform(Tilt,Centre-Tilt.RotateVector(Centre)+FVector(0,0,(Front+Rear)*.5));
    }

    void PoseBody(const FKoukiBuild& Build,FVector& Origin,FRotator& BodyAngle)
    {
        if (!Build.Front.Height && !Build.Rear.Height) return;
        const FTransform Local=Ride(Build);
        const FQuat Base=BodyAngle.Quaternion();
        Origin+=Base.RotateVector(Local.GetLocation());
        BodyAngle=(Base*Local.GetRotation()).Rotator();
    }

    void PoseWheel(UStaticMeshComponent& Wheel,const FKoukiBuild& Build,const FVector& Centre,
        double Pitch,double Yaw,bool Bare)
    {
        const FKoukiAxle& Axle=Centre.X>0 ? Build.Front : Build.Rear;
        const double Width=1.+Axle.Width/(Build.Tire ? 221. : 205.);
        const double Angle=FMath::DegreesToRadians(Axle.Camber*.1);
        const double Radius=Bare ? 21.4+Axle.Diameter*.127 : 31.6;
        const double HalfTread=Bare ? 9.75 : Build.Tire ? 8.58 : 7.6;
        const double Lift=HalfTread*Width*FMath::Abs(FMath::Sin(Angle))+Radius*FMath::Cos(Angle)-(Bare?21.4:31.6);
        const FQuat Steering(FRotator(0,Yaw,0));
        const FQuat Camber(FVector::ForwardVector,Centre.Y>0 ? -Angle : Angle);
        const FQuat Rolling(FRotator(Pitch,0,0));
        const FTransform Local=Ride(Build);
        Wheel.SetRelativeTransform(FTransform(Local.GetRotation().Inverse()*Steering*Camber*Rolling,
            Local.InverseTransformPosition(Centre+FVector(0,0,Lift)),FVector(1,Width,1)));
    }

    // Only the visual vertex streams are rebuilt. Shape, shot addresses, tyre wear
    // and dent contacts continue to use the original FVC stored by PrepareFleetPanels.
    struct FSurface
    {
        FGeometry& Out;
        FVector3f Offset;
        FVector2f UV{-1.f,-1.f};

        void Triangle(FVector3f A,FVector3f B,FVector3f C,const FVector3f& Outside)
        {
            FVector3f N=FVector3f::CrossProduct(C-A,B-A).GetSafeNormal();
            if (N.IsNearlyZero()) return;
            if (N.Dot(Outside)<0.f) { Swap(B,C); N=-N; }
            for (const FVector3f& P:{A,B,C})
            {
                Out.Points.Add(P-Offset);
                Out.Normals.Add(N);
                Out.UVs.Add(UV);
            }
            Out.PaneBits.Add(0);
        }

        void Quad(FVector3f A,FVector3f B,FVector3f C,FVector3f D,const FVector3f& Outside)
        {
            Triangle(A,B,C,Outside);
            Triangle(A,C,D,Outside);
        }

        // Two matching loops of a convex solid, with independently lit edge faces.
        void Solid(TConstArrayView<FVector3f> A,TConstArrayView<FVector3f> B)
        {
            FVector3f Centre=FVector3f::ZeroVector;
            for (int32 I=0;I<A.Num();++I) Centre+=A[I]+B[I];
            Centre/=float(A.Num()*2);
            for (int32 I=1;I+1<A.Num();++I)
            {
                Triangle(A[0],A[I],A[I+1],A[0]-Centre);
                Triangle(B[0],B[I],B[I+1],B[0]-Centre);
            }
            for (int32 I=0;I<A.Num();++I)
            {
                const int32 J=(I+1)%A.Num();
                Quad(A[I],A[J],B[J],B[I],(A[I]+A[J]+B[J]+B[I])*.25f-Centre);
            }
        }

        void Plate(std::initializer_list<FVector2f> Profile,float Y,float Depth)
        {
            TArray<FVector3f,TInlineAllocator<8>> A,B;
            for (const auto& P:Profile)
            {
                A.Emplace(P.X,Y-Depth*.5f,P.Y);
                B.Emplace(P.X,Y+Depth*.5f,P.Y);
            }
            Solid(A,B);
        }

        void End(FName Slot)
        {
            const int32 Last=Out.Sections.IsEmpty()?0:Out.Sections.Last().End;
            if (Last<Out.Points.Num()) Out.Sections.Add({Slot,Out.Points.Num()});
        }
    };

    static void Wing(FSurface& S)
    {
        S.Plate({{-221.9f,124.9f},{-221.8f,126.1f},{-202.5f,123.4f},{-199.f,122.3f},
            {-201.8f,121.f},{-209.1f,121.5f}},0,161.2f);
        for (float Side:{-1.f,1.f})
        {
            S.Plate({{-224,120.7f},{-224,130.2f},{-218.4f,130.2f},{-198.6f,125.7f},
                {-197.2f,121},{-207.3f,117.7f}},80.6f*Side,1.5f);
            S.Plate({{-206.1f,88.7f},{-193.9f,89.5f},{-193.9f,92.5f},{-206.1f,91.7f}},40.8f*Side,6.7f);
            S.Plate({{-204.9f,91.2f},{-214.7f,122.9f},{-204.9f,122.3f},{-195.1f,91.5f}},40.8f*Side,2.4f);
        }
        S.End(TEXT("gasket"));
    }

    static void Extensions(FSurface& S,const FKoukiBuild& Build)
    {
        for (float Side:{-1.f,1.f})
        {
            if (Build.bSkirts)
            {
                S.Plate({{-86.3f,12.5f},{-83.8f,23.6f},{-76.5f,22},{-63.3f,19.5f},{-63.3f,12.5f}},80.8f*Side,12.8f);
                S.Plate({{-63.3f,12.5f},{-63.3f,19.5f},{70,19.5f},{70,12.5f}},80.8f*Side,12.8f);
                S.Plate({{70,12.5f},{70,19.5f},{87.8f,21.2f},{91,13}},80.8f*Side,12.8f);
                S.Plate({{-86.3f,12.1f},{-85.1f,14.4f},{90.5f,14.8f},{91.6f,12.5f}},84.6f*Side,10.7f);
            }
            if (Build.bLip)
            {
                // Outboard and inboard edges of the splitter in plan, from nose to arch.
                const FVector2f Outer[]={{232,0},{229.8f,31.7f},{223.8f,59.3f},{214,74.3f},{199.9f,82.9f},{172.3f,87},{166.8f,87}};
                const FVector2f Inner[]={{211.1f,0},{204.3f,29},{197.4f,49},{190.4f,60.1f},{184,66},{172.3f,70},{166.8f,70}};
                for (int32 Layer=0;Layer<2;++Layer)
                {
                    const float Bottom=Layer ? 16.3f : 12.7f, Top=Layer ? 20.8f : 16.8f;
                    auto Point=[&](FVector2f P,float Z){return FVector3f(P.X-(Layer?3.3f:0.f),P.Y*Side*(Layer?.997f:1.f),Z);};
                    for (int32 I=1;I<UE_ARRAY_COUNT(Outer);++I)
                    {
                        const FVector3f A[]={Point(Outer[I-1],Bottom),Point(Outer[I],Bottom),Point(Inner[I],Bottom),Point(Inner[I-1],Bottom)};
                        const FVector3f B[]={Point(Outer[I-1],Top),Point(Outer[I],Top),Point(Inner[I],Top),Point(Inner[I-1],Top)};
                        S.Solid(A,B);
                    }
                }
            }
        }
        S.End(TEXT("gasket"));
    }

    static void Spokes(FSurface& S,int32 Rim,float Side,float Scale,float DepthScale=1.f,FVector2f Alloy=FVector2f(.12084961f,.37475586f))
    {
        // Interior of a broad machined face, well inside the alloy mask in the Kouki atlas.
        S.UV=Alloy;
        const int32 Count=Rim==1?5:7;
        for (int32 I=0;I<Count;++I)
        {
            const float Angle=PI*.5f+2.f*PI*I/Count;
            const FVector3f Along(FMath::Cos(Angle),0,FMath::Sin(Angle)),Across(-Along.Z,0,Along.X);
            auto P=[&](float R,float L,float Y){return (Along*R+Across*L)*Scale+FVector3f(0,Y*Side*DepthScale,0);};
            for (float Branch:{-1.f,1.f})
            {
                const float Base=Rim==1?0.f:.8f*Branch;
                const float Tip=Rim==1?0.f:4.25f*Branch;
                const float A=Rim==1?3.f:1.f, B=Rim==1?2.45f:1.04f;
                const FVector3f Inner[]={P(5.5f,Base-A,4.2f),P(20.3f,Tip-B,6.6f),P(20.3f,Tip+B,6.6f),P(5.5f,Base+A,4.2f)};
                const FVector3f Outer[]={P(5.5f,Base-A+.3f,6.4f),P(20.3f,Tip-B+.3f,8.9f),P(20.3f,Tip+B-.3f,8.9f),P(5.5f,Base+A-.3f,6.4f)};
                S.Solid(Inner,Outer);
                if (Rim==1) break;
            }
        }
        S.UV=FVector2f(-1,-1);
    }

    static void SemiSlick(FSurface& S,int32 Level,float Side,float Bead,float Radius=31.6f,float DepthScale=1.f)
    {
        // Distances along the sidewall are fractions of the remaining profile.
        const int32 Steps=Level==0?48:Level==1?32:20;
        const float Height=Radius-Bead;
        auto P=[&](float T,float R,float Y){return FVector3f(FMath::Cos(T)*R,Y*Side*DepthScale,FMath::Sin(T)*R);};
        auto Strip=[&](FVector2f A,FVector2f B,float From,float Span,int32 Count)
        {
            for (int32 I=0;I<Count;++I)
            {
                const float T0=From+Span*I/Count,T1=From+Span*(I+1)/Count;
                S.Quad(P(T0,A.X,A.Y),P(T1,A.X,A.Y),P(T1,B.X,B.Y),P(T0,B.X,B.Y),
                    P((T0+T1)*.5f,B.Y-A.Y,A.X-B.X));
            }
        };
        const FVector2f Profile[]={{Bead-.25f,-8.9f},{Bead+Height*.54f,-11.05f},{Bead+Height*.89f,-10.3f},
            {Radius,-8.58f},{Radius,8.58f},{Bead+Height*.89f,10.3f},{Bead+Height*.57f,11.05f},
            {Bead+Height*.46f,11.05f},{Bead+Height*.18f,10.45f},{Bead-.25f,8.9f}};
        for (int32 I=1;I<UE_ARRAY_COUNT(Profile);++I)
        {
            if (I!=4 || Level>=2)
            {
                Strip(Profile[I-1],Profile[I],0,2.f*PI,Steps);
                continue;
            }
            FVector2f Start=Profile[I-1];
            for (float Y:{-5.6f,0.f,5.6f})
            {
                for (const FVector2f& End:{FVector2f(Radius,Y-.45f),FVector2f(Radius-.7f,Y-.29f),FVector2f(Radius-.7f,Y+.29f),FVector2f(Radius,Y+.45f)})
                {
                    Strip(Start,End,0,2.f*PI,Steps);
                    Start=End;
                }
            }
            Strip(Start,Profile[I],0,2.f*PI,Steps);
        }
        S.End(TEXT("rubber"));
        for (float T:{.47f,.47f+PI})
            Strip({Bead+Height*.57f,11.16f},{Bead+Height*.49f,11.16f},T,1.19f,Level?12:24);
        S.End(TEXT("liner"));
    }

    // Half-open face intervals of the welded islands on the four shipped Kouki
    // levels. Reduced levels have different spoke counts even across mirrored wheels.
    static bool ReplaceFace(int32 Total,int32 Face,bool Wheel)
    {
        struct FRange { int32 Count,First,End; };
        static constexpr FRange SpokeRanges[]={
            {1480,720,1120},{838,431,666},{842,434,665},{841,431,667},{837,430,665},
            {461,238,347},{467,240,353},{466,243,354},{465,242,353},
            {415,195,303},{427,207,315},{428,206,316},{422,200,310}};
        static constexpr FRange WingRanges[]={
            {1396,474,698},{1396,1172,1396},{699,254,414},{699,539,699},
            {248,39,125},{248,164,248},{174,24,89},{174,110,174}};
        const TConstArrayView<FRange> Ranges=Wheel?MakeArrayView(SpokeRanges):MakeArrayView(WingRanges);
        for (const FRange& R:Ranges)
            if (R.Count==Total && Face>=R.First && Face<R.End) return true;
        return false;
    }

    static TSharedPtr<FGeometry> Draw(const FPart& Part,const FGeometry& Source,const FKoukiBuild& Build,
        const FKoukiAxle* Axle,int32 Level,bool Bare=false)
    {
        auto Result=MakeShared<FGeometry>();
        FGeometry& Out=*Result;
        Out.Paint=Source.Paint;
        Out.Atlas=Source.Atlas;
        Out.BodyModel=Source.BodyModel;
        Out.Points.Reserve(Source.Points.Num());
        Out.UVs.Reserve(Source.Points.Num());
        Out.Normals.Reserve(Source.Points.Num());
        FSurface S{Out,Axle ? FVector3f::ZeroVector : FVector3f(Part.Offset)};
        const bool Lid=Part.Name==TEXT("Boot");
        const float Side=Part.Offset.Y>0 ? 1.f : -1.f;
        const float Bead=21.4f+(Axle ? Axle->Diameter*.127f : 0.f);
        int32 First=0;
        for (const auto& Section:Source.Sections)
        {
            const bool Metal=Section.Slot==TEXT("paint");
            const bool Tread=Section.Slot==TEXT("rubber");
            const bool Replace=Metal && (Lid || (Axle && Build.Rim));
            for (int32 I=First;I<Section.End;I+=3)
            {
                if (Axle && (Bare || Build.Tire) && Tread) continue;
                if (Replace && ReplaceFace((Section.End-First)/3,(I-First)/3,Axle!=nullptr)) continue;
                Out.PaneBits.Add(Source.Pane(I/3));
                for (int32 J=I;J<I+3;++J)
                {
                    FVector3f P=Source.Points[J];
                    if (Axle && Axle->Diameter)
                    {
                        const float Radius=FMath::Sqrt(P.X*P.X+P.Z*P.Z);
                        const float Scale=Tread && Radius>21.4f ?
                            1.f+(Bead-21.4f)*FMath::Max(0.f,31.6f-Radius)/(10.2f*Radius) : Bead/21.4f;
                        P.X*=Scale;
                        P.Z*=Scale;
                    }
                    Out.Points.Add(P);
                    Out.Normals.Add(Source.Normals[J]);
                    Out.UVs.Add(Source.UVs[J]);
                }
            }
            if (Metal && Axle && Build.Rim) Spokes(S,Build.Rim,Side,Bead/21.4f);
            S.End(Section.Slot);
            First=Section.End;
        }
        if (Lid) Wing(S);
        else if (!Axle) Extensions(S,Build);
        else if (Build.Tire && !Bare) SemiSlick(S,Level,Side,Bead);
        for (const auto& Lower:Source.LowerLODs)
            Out.LowerLODs.Add(Draw(Part,*Lower,Build,Axle,Out.LowerLODs.Num()+1,Bare));
        return Result;
    }

    UStaticMesh* BareWheel(const FGeometry& Source,const FKoukiBuild& Build,const FVector& Hub)
    {
        const auto& Axle=Hub.X>0 ? Build.Front : Build.Rear;
        if (!Build.Rim && !Axle.Diameter) return nullptr;
        FPart Part;
        Part.Offset=Hub;
        const auto Bare=Draw(Part,Source,Build,&Axle,0,true);
        return PryorsFleetMeshes::Build(*Bare,Bare->Points);
    }

    TSharedPtr<FGeometry> Customize(const FPart& Part,const FKoukiBuild& Build)
    {
        const FKoukiAxle* Axle=nullptr;
        if (Part.Name==TEXT("Body"))
        {
            if (!Build.bSkirts && !Build.bLip) return nullptr;
        }
        else if (Part.Name==TEXT("Boot"))
        {
            if (!Build.bSpoiler) return nullptr;
        }
        else if (Part.Name.ToString().StartsWith(TEXT("Roda_")))
        {
            Axle=Part.Offset.X>0 ? &Build.Front : &Build.Rear;
            if (!Build.Rim && !Build.Tire && !Axle->Diameter) return nullptr;
        }
        else return nullptr;
        return Draw(Part,*Part.Geometry,Build,Axle,0);
    }

    struct FFitting
    {
        float Back,Front,HalfWidth,Sill,Nose,Chin,Roof,DeckX,DeckZ,Span;
    };

#include "Workshop/PryorsWorkshop7.inl"
#include "Workshop/PryorsWorkshop10.inl"
#include "Workshop/PryorsWorkshop12.inl"
#include "Workshop/PryorsWorkshop13.inl"
#include "Workshop/PryorsWorkshop15.inl"
#include "Workshop/PryorsWorkshop16.inl"
#include "Workshop/PryorsWorkshop17.inl"
#include "Workshop/PryorsWorkshop18.inl"
#include "Workshop/PryorsWorkshop19.inl"
#include "Workshop/PryorsWorkshop20.inl"
#include "Workshop/PryorsWorkshop21.inl"

    static FFitting Fitting(int32 Model)
    {
        // Sill ends between tyre envelopes, bumper and lid stations in FVC cm.
        switch(Model)
        {
        case 17:return WorkFit17;
        case 18:return WorkFit18;
        case 11:return {-94,87,86,22,214,21,135,-158,136,124};
        default:return {};
        }
    }

    static bool SecondaryPanel(int32 Model,FName Name,FVector3f P)
    {
        return Model==11 && Name=="Body" && P.Z>=Fitting(Model).Roof;
    }

    static void FitExtensions(FSurface& S,const FPart& Part,int32 Model,const FKoukiBuild& Build)
    {
        switch (Model)
        {
        case 7: Workshop7::Parts(S,Part,Build); return;
        case 10: Workshop10::Parts(S,Part,Build); return;
        case 12: Workshop12::Parts(S,Part,Build); return;
        case 13: Workshop13::Parts(S,Part,Build); return;
        case 15: Workshop15::Parts(S,Part,Build); return;
        case 16: Workshop16::Parts(S,Part,Build); return;
        case 17: if (Part.Name=="Body") WorkParts17(S,Build); return;
        case 18: if (Part.Name=="Body") WorkParts18(S,Build); return;
        case 19: PoliceParts19(S,Part,Build); return;
        case 20: PoliceParts20(S,Part,Build); return;
        case 21: PoliceParts21(S,Part,Build); return;
        }
        const auto D=Fitting(Model);
        if (!D.Nose) return;
        if (Part.Name=="Boot" && Build.bSpoiler)
        {
            const float X=D.DeckX,Z=D.DeckZ;
            const float H=5.f;
            for (float Side:{-1.f,1.f})
                S.Plate({{X-5,Z-3},{X+5,Z-3},{X+1,Z+H},{X-9,Z+H}},Side*D.Span*.27f,4.f);
            S.Plate({{X-19,Z+H+3},{X-19,Z+H+1},{X,Z+H-1},{X+3,Z+H}},0,D.Span);
            S.End(TEXT("gasket"));
        }
        if (Part.Name!="Body") return;
        for (float Side:{-1.f,1.f})
        {
            if (Build.bSkirts)
            {
                const float A=D.Back,B=D.Front,Z=D.Sill;
                S.Plate({{A,Z+5},{A+12,Z+2},{A+12,Z-3},{A+2,Z-3}},Side*(D.HalfWidth-3),11);
                S.Plate({{A+12,Z+2},{B-12,Z+2},{B-12,Z-3},{A+12,Z-3}},Side*(D.HalfWidth-3),11);
                S.Plate({{B-12,Z+2},{B,Z+5},{B-2,Z-3},{B-12,Z-3}},Side*(D.HalfWidth-3),11);
                S.Plate({{A,Z-2},{B,Z-2},{B-2,Z-4},{A+2,Z-4}},Side*D.HalfWidth,9);
            }
            if (!Build.bLip) continue;
            // Tartan lower bumper at the 20.4 cm seam, with a folded trailing edge.
            constexpr float Edge[]={212.6f,212.5f,212.3f,212.1f,211.9f,211.7f,211.5f,211.3f,
                211.f,210.7f,210.2f,209.6f,208.3f,206.f,203.f,199.5f,195.8f,192.7f,190.f,186.5f};
            float Last=0,Previous=0;
            for (int32 I=0;I<int32(UE_ARRAY_COUNT(Edge));++I)
            {
                const float Y=4.f*I,X=Edge[I];
                if (I)
                {
                    const FVector3f Bottom[]={{Last+3,Previous,18.3f},{X+3,Y*Side,18.3f},{X-8,Y*Side,18.3f},{Last-8,Previous,18.3f}};
                    const FVector3f Top[]={{Last+2,Previous,20.9f},{X+2,Y*Side,20.9f},{X-8,Y*Side,20.9f},{Last-8,Previous,20.9f}};
                    S.Solid(Bottom,Top);
                }
                Last=X;
                Previous=Y*Side;
            }
        }
        S.End(TEXT("gasket"));
    }

    // The full-size hoop shares a bead with both tyre profiles. Its face sits
    // inside the measured sidewall, even on staggered front and rear wheels.
    static void AlloyWheel(FSurface& S,int32 Choice,float Side,float Bead,float Half,int32 Level,FVector2f UV,bool Police)
    {
        const int32 Steps=Level==0 ? 48 : Level==1 ? 32 : 20;
        const float Depth=Half*.82f;
        S.UV=UV;
        auto Ring=[&](float R0,float Y0,float R1,float Y1)
        {
            auto P=[Side](float T,float R,float Y){return FVector3f(FMath::Cos(T)*R,Y*Side,FMath::Sin(T)*R);};
            for (int32 I=0;I<Steps;++I)
            {
                const float A=2.f*PI*I/Steps,B=2.f*PI*(I+1)/Steps;
                S.Quad(P(A,R0,Y0),P(B,R0,Y0),P(B,R1,Y1),P(A,R1,Y1),P((A+B)*.5f,Y1-Y0,R0-R1));
            }
        };
        Ring(Bead,-Depth,Bead,Depth);
        Ring(Bead,Depth,Bead*.94f,Depth);
        Ring(Bead*.94f,Depth,Bead*.91f,Depth*.8f);
        Ring(Bead*.91f,Depth*.8f,Bead*.91f,-Depth);
        Ring(Bead*.91f,-Depth,Bead,-Depth);
        Ring(Bead*.29f,-Depth*.35f,Bead*.29f,Depth*.69f);
        Ring(Bead*.29f,Depth*.69f,Bead*.24f,Depth*.77f);
        Ring(Bead*.24f,Depth*.77f,0.f,Depth*.77f);
        Spokes(S,Choice,Side,Bead/21.4f,Depth/9.3f,UV);
        S.End(Police ? TEXT("gasket") : TEXT("paint"));
    }

    static TSharedPtr<FGeometry> FitLevel(const FPart& Part,const FGeometry& Source,const FKoukiBuild& Build,
        int32 Model,int32 Level,bool Bay,bool Bare)
    {
        const auto* Shape=Part.Geometry->Tyre.Get();
        const auto& Axle=Part.Offset.X>0 ? Build.Front : Build.Rear;
        const float Side=Part.Offset.Y>0 ? 1.f : -1.f;
        const float Bead=Shape ? Shape->Rim+Axle.Diameter*.127f : 0.f;
        const float Half=Shape ? (Shape->Outer-Shape->Inner)*.5f : 0.f;
        auto Result=MakeShared<FGeometry>();
        FGeometry& Out=*Result;
        Out.Paint=Source.Paint;
        Out.Atlas=Source.Atlas;
        Out.BodyModel=Source.BodyModel;
        FSurface S{Out,Shape ? FVector3f::ZeroVector : FVector3f(Part.Offset)};
        const bool Mapped=Source.SkinUVs.Num()==Source.Points.Num();
        constexpr float RoofHeight[]={0,0,0,0,0,0,0,111,0,0,155.6f,135,137,122,0,116,119.9f,185,193};
        const float Roof=Model>=7 && Model<=18 ? RoofHeight[Model] : 0.f;
        FVector2f AlloyUV(-1,-1),DrawingUV(-4,0);
        float Largest=0;
        int32 First=0;
        for (const auto& Section:Source.Sections)
        {
            const bool Rubber=Section.Slot==TEXT("rubber");
            const bool Painted=Section.Slot==TEXT("paint");
            for (int32 I=First;I<Section.End;I+=3)
            {
                const FVector2f Mark=Mapped ? Source.SkinUVs[I] : FVector2f(-4.f,0.f);
                const FVector3f Local=(Source.Points[I]+Source.Points[I+1]+Source.Points[I+2])/3.f;
                const FVector3f At=Local+FVector3f(Part.Offset);
                uint8 Zone=0;
                if (Painted && !Source.Pane(I/3))
                {
                    if (Shape && Mark.X>=-.51f) Zone=4;
                    else if (!Shape && Mark.X==-2.f) Zone=3;
                    else if (!Shape && Mark.X==-3.f) Zone=5;
                    else if (!Shape && (Bay || Mark.X>=-.51f))
                        Zone=SecondaryPanel(Model,Part.Name,At) ? 2 : 1;
                }
                const int32 Face=I/3;
                const auto* V=Source.Points.GetData()+I;
                bool Replace=Zone==4;
                bool RemoveTyre=Rubber || Section.Slot=="gasket";
                if (!Bay || (Model==7 && Part.Name=="Boot"))
                {
                    switch (Model)
                    {
                    case 11:
                        // Keep the 7.4 to 16.4 cm brake disc inside the alloy.
                        // The factory cap and spoke backs are outside the colour mask.
                        if (Shape && Painted)
                        {
                            const auto Disc=[Side](const FVector3f& P)
                            {
                                const float R2=P.X*P.X+P.Z*P.Z;
                                return P.Y*Side>=-1.05f && P.Y*Side<=.45f && R2>53.f && R2<273.f;
                            };
                            Replace=!(Disc(V[0]) && Disc(V[1]) && Disc(V[2]));
                        }
                        break;
                    case 7:
                        if (Build.bSpoiler && Workshop7::Wing(Part.Name,Level,Face)) continue;
                        Replace=Workshop7::Rim(Part.Name,Level,Face);
                        RemoveTyre=Workshop7::Tyre(Part.Name,Level,Face);
                        if (!Bay && Painted && !Source.Pane(Face)) Zone=Workshop7::Zone(Part.Name,Level,Face);
                        break;
                    case 10:
                        if (Build.bSpoiler && Workshop10::Wing(Part.Name,Level,Face)) continue;
                        Replace=Workshop10::Rim(Part.Name,Level,Face);
                        RemoveTyre=Workshop10::Tyre(Part.Name,Level,Face);
                        if (Painted && !Source.Pane(Face)) Zone=Workshop10::Zone(Part.Name,Level,Face);
                        break;
                    case 12:
                        if (Build.bSpoiler && Workshop12::Wing(Part.Name,Level,Face)) continue;
                        Replace=Workshop12::Rim(Part.Name,Level,Face);
                        RemoveTyre=Workshop12::Tyre(Part.Name,Level,Face);
                        if (Painted && !Source.Pane(Face)) Zone=Workshop12::Zone(Part.Name,Level,Face);
                        break;
                    case 13:
                        if (Build.bSpoiler && Workshop13::Wing(Part.Name,Level,Face)) continue;
                        Replace=Workshop13::Rim(Part.Name,Level,Face);
                        RemoveTyre=Workshop13::Tyre(Part.Name,Level,Face);
                        if (Painted && !Source.Pane(Face)) Zone=Workshop13::Zone(Part.Name,Level,Face);
                        break;
                    case 15:
                        if (Build.bSpoiler && Workshop15::Wing(Part.Name,Level,Face)) continue;
                        Replace=Workshop15::Rim(Part.Name,Level,Face);
                        RemoveTyre=Workshop15::Tyre(Part.Name,Level,Face);
                        if (Painted && !Source.Pane(Face)) Zone=Workshop15::Zone(Part.Name,Level,Face);
                        break;
                    case 16:
                        if (Build.bSpoiler && Workshop16::Wing(Part.Name,Level,Face)) continue;
                        Replace=Workshop16::Rim(Part.Name,Level,Face);
                        RemoveTyre=Workshop16::Tyre(Part.Name,Level,Face);
                        if (Painted && !Source.Pane(Face)) Zone=Workshop16::Zone(Part.Name,Level,Face);
                        break;
                    case 17:
                        if (Painted && !Source.Pane(Face)) Zone=WorkZone17(Part.Name,Level,Face);
                        Replace=Shape && Painted && WorkRim17(V[0],V[1],V[2],Side);
                        break;
                    case 18:
                        if (Painted && !Source.Pane(Face)) Zone=WorkZone18(Part.Name,Level,Face);
                        Replace=Shape && Painted && WorkRim18(V[0],V[1],V[2],Side);
                        break;
                    case 19: case 20: case 21:
                        Replace=Shape && Painted && PoliceRim(Model,V[0],V[1],V[2],Side);
                        Zone=0;
                        break;
                    }
                    if (!Shape && !Zone && Painted && !Source.Pane(Face) && Mark.X>=-.51f && Model<19) Zone=1;
                }
                if (Shape)
                {
                    if ((Build.Tire || Bare) && RemoveTyre) continue;
                    if (Replace && Build.Rim)
                    {
                        const float Area=FVector3f::CrossProduct(Source.Points[I+1]-Local,Source.Points[I+2]-Local).SizeSquared();
                        if ((Zone==4 || Model>=19) && Area>Largest)
                        {
                            Largest=Area;
                            AlloyUV=(Source.UVs[I]+Source.UVs[I+1]+Source.UVs[I+2])/3.f;
                            DrawingUV=Mark;
                        }
                        continue;
                    }
                }
                Out.PaneBits.Add(Source.Pane(I/3));
                // The material switches from main to secondary paint at 1.5.
                for (int32 J=I;J<I+3;++J)
                {
                    FVector3f P=Source.Points[J];
                    Out.WorkshopZones.Add(Roof>0 && !Shape && (Zone==1 || Zone==2)
                        ? FMath::Clamp(1.5f+(P.Z+float(Part.Offset.Z)-Roof)/256.f,.51f,2.49f) : float(Zone));
                    if (Shape && Axle.Diameter)
                    {
                        const float R=FMath::Sqrt(P.X*P.X+P.Z*P.Z);
                        const float Scale=R<=Shape->Rim ? Bead/Shape->Rim :
                            1.f+(Bead-Shape->Rim)*FMath::Max(0.f,Shape->Radius-R)/((Shape->Radius-Shape->Rim)*R);
                        P.X*=Scale;
                        P.Z*=Scale;
                    }
                    Out.Points.Add(P);
                    Out.Normals.Add(Source.Normals[J]);
                    Out.UVs.Add(Source.UVs[J]);
                    if (Mapped) Out.SkinUVs.Add(Source.SkinUVs[J]);
                }
            }
            // The original Sopra wing hides two triangular sockets in the near lid meshes.
            // Close them with the adjacent paint vertices only when replacing the wing.
            if (Model==15 && !Bay && Build.bSpoiler && Part.Name=="Boot" && First==0 && Painted && Level<2)
            {
                static constexpr int32 SocketCorners[2][6]={{133,132,137,3478,3474,3476},
                    {499,498,503,1867,1863,1865}};
                if (Section.End>SocketCorners[Level][3])
                {
                    for (int32 Corner:SocketCorners[Level])
                    {
                        Out.Points.Add(Source.Points[Corner]);
                        Out.Normals.Add(Source.Normals[Corner]);
                        Out.UVs.Add(Source.UVs[Corner]);
                        Out.WorkshopZones.Add(1.f);
                        if (Mapped) Out.SkinUVs.Add(Source.SkinUVs[Corner]);
                    }
                    Out.PaneBits.Add(0);
                    Out.PaneBits.Add(0);
                }
            }
            S.End(Section.Slot);
            First=Section.End;
        }
        auto Complete=[&](uint8 Zone,FVector2f Mark)
        {
            while (Out.WorkshopZones.Num()<Out.Points.Num()) Out.WorkshopZones.Add(Zone);
            if (Mapped) while (Out.SkinUVs.Num()<Out.Points.Num()) Out.SkinUVs.Add(Mark);
        };
        if (Shape && Build.Rim && Largest>0)
        {
            AlloyWheel(S,Build.Rim,Side,Bead,Half,Level,Model>=19 ? FVector2f(-1,-1) : AlloyUV,Model>=19);
            Complete(Model>=19 ? 0 : 4,DrawingUV);
        }
        if (Shape && Build.Tire && !Bare) SemiSlick(S,Level,Side,Bead,Shape->Radius,Half/11.05f);
        if (!Shape && (!Bay || (Model==7 && Part.Name=="Boot"))) FitExtensions(S,Part,Model,Build);
        Complete(0,FVector2f(-4.f,0.f));
        for (const auto& Lower:Source.LowerLODs)
            Out.LowerLODs.Add(FitLevel(Part,*Lower,Build,Model,Out.LowerLODs.Num()+1,Bay,Bare));
        return Result;
    }

    TSharedPtr<FGeometry> Fit(const FPart& Part,const FKoukiBuild& Build,int32 Model,bool Bay,bool Bare)
    {
        return FitLevel(Part,*Part.Geometry,Build,Model,0,Bay,Bare);
    }
}
