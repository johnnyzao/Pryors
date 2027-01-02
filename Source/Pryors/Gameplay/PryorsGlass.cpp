#include "PryorsGlass.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"

namespace PryorsGlass
{
    const FPane* Find(int32 Model)
    {
        static const TArray<FPane> Panes={
            {11,25.6,FVector(25.6,0,73),{-51,51},{14,132},1.9,49,false,{{14,67},{70,132}}},
            {12,30,FVector(0,0,0),{-72.8,72.8},{62,93},1,56,false,{{61.5,93}},FBox(FVector(-30,-74,61.95),FVector(30,74,94)),7},
            {17,15.5,FVector(15.5,23.6,84),{4.35,42.7},{9.5,160.5},1,27,true,{{37.4,68},{69.4,100},{101.4,132},{133.4,160}}}};
        return Panes.FindByPredicate([Model](const FPane& Each) { return Each.Model==Model; });
    }

    FIntPoint Strike(const FPane& Pane,const FVector& At,bool bLow,double Side)
    {
        // The height of the blow in each posture, moved only as far as the boards ask for.
        const double Wanted=bLow ? 82. : 111.;
        double Z=0,Away=UE_BIG_NUMBER;
        for (const FBoard& Board:Pane.Open)
        {
            const double Edge=FMath::Min(12.,(Board.To-Board.From)*.38),Here=FMath::Clamp(Wanted,Board.From+Edge,Board.To-Edge);
            if (FMath::Abs(Here-Wanted)>=Away) continue;
            Away=FMath::Abs(Here-Wanted);
            Z=Here;
        }
        double Y=At.Y+Side;
        const double Edge=FMath::Min(10.,(Pane.Left[1]-Pane.Left[0])*.3);
        if (Pane.bTwin)
        {
            const double Door=Y<0. ? -1. : 1.;
            Y=Door*FMath::Clamp(Y*Door,Pane.Left[0]+Edge,Pane.Left[1]-Edge);
        }
        else Y=FMath::Clamp(Y,Pane.Left[0]+Edge,Pane.Left[1]-Edge);
        if (Pane.Over>0. && !bLow) Z=Pane.X+Pane.Front-Pane.Over;
        return FIntPoint(FMath::RoundToInt32(Y),FMath::RoundToInt32(Z));
    }
    bool OnTop(const FPane& Pane,const FIntPoint& Struck) { return Pane.Over>0. && Struck.Y<Pane.Height[0]; }
    FVector Point(const FPane& Pane,const FIntPoint& Struck)
    {
        return OnTop(Pane,Struck) ? FVector(Struck.Y,Struck.X,Pane.Box.Max.Z) : FVector(Pane.X,Struck.X,Struck.Y);
    }

    // The same pane as output/preview_base/studies/glass_01/glass.js. Left and up are the axes of the glass.
    struct FBuild
    {
        FMeshDescription Mesh;
        FStaticMeshAttributes Attributes{Mesh};
        FPolygonGroupID Pieces,Whole;
        FVector2D Blow;
        FVector Pivot;
        // Where the pane lies: X of the front one, Z of the top one.
        double Level=0;
        bool bTop=false;

        // What one shard needs to fall: centre, speed (left, up, inwards), spin, the moment it lands and its kind.
        struct FShard { FVector2D Middle; FVector Speed=FVector::ZeroVector,Spin=FVector::ZeroVector; double Land=0; int32 Kind=0; };

        FVertexInstanceID Corner(const FShard& Shard,const FVector2D& P,double Edge)
        {
            const FVertexID Vertex=Mesh.CreateVertex();
            Attributes.GetVertexPositions()[Vertex]=FVector3f((bTop ? FVector(P.Y,P.X,Level) : FVector(Level,P.X,P.Y))-Pivot);
            const FVertexInstanceID Out=Mesh.CreateVertexInstance(Vertex);
            Dress(Out,bTop ? FVector3f(0,0,1) : FVector3f(1,0,0),FVector3f(0,1,0));
            auto UVs=Attributes.GetVertexInstanceUVs();
            // The material lays a fallen piece flat. One of the top already is, so it only tells its width and tilts sideways.
            UVs.Set(Out,0,FVector2f(P.X-Shard.Middle.X,bTop ? 0. : P.Y-Shard.Middle.Y));
            UVs.Set(Out,1,FVector2f(Shard.Speed.X,Shard.Speed.Y));
            UVs.Set(Out,2,FVector2f(Shard.Speed.Z,Shard.Land));
            UVs.Set(Out,3,FVector2f(Shard.Spin.X,Shard.Spin.Y));
            UVs.Set(Out,4,FVector2f(Shard.Spin.Z,Shard.Kind));
            UVs.Set(Out,5,FVector2f(Edge,FVector2D::Distance(P,Blow)));
            return Out;
        }
        void Dress(FVertexInstanceID At,const FVector3f& Normal,const FVector3f& Tangent)
        {
            Attributes.GetVertexInstanceNormals()[At]=Normal;
            Attributes.GetVertexInstanceTangents()[At]=Tangent;
            Attributes.GetVertexInstanceBinormalSigns()[At]=1.f;
            Attributes.GetVertexInstanceColors()[At]=FVector4f(1,1,1,1);
        }
        void Quad(const FVector& A,const FVector& B,const FVector& C,const FVector& D)
        {
            const FVector3f Normal(((B-A)^(D-A)).GetSafeNormal()),Tangent((B-A).GetSafeNormal());
            FVertexInstanceID At[4];
            int32 I=0;
            for (const FVector& P:{A,B,C,D})
            {
                const FVertexID Vertex=Mesh.CreateVertex();
                Attributes.GetVertexPositions()[Vertex]=FVector3f(P-Pivot);
                At[I]=Mesh.CreateVertexInstance(Vertex);
                Dress(At[I++],Normal,Tangent);
            }
            Mesh.CreateTriangle(Whole,{At[0],At[1],At[2]});
            Mesh.CreateTriangle(Whole,{At[0],At[2],At[3]});
        }
    };

    using FShape=TArray<FVector2D,TInlineAllocator<16>>;
    // Keeps the side of A, against the line halfway to B.
    FShape Cut(const FShape& In,const FVector2D& A,const FVector2D& B)
    {
        const FVector2D Way=B-A,Middle=(A+B)*.5;
        FShape Out;
        for (int32 I=0;I<In.Num();++I)
        {
            const FVector2D &P=In[I],&Q=In[(I+1)%In.Num()];
            const double U=(P-Middle)|Way,V=(Q-Middle)|Way;
            if (U<=0.) Out.Add(P);
            if (U*V<0.) Out.Add(P+(Q-P)*(U/(U-V)));
        }
        return Out;
    }

    UStaticMesh* Shatter(const FPane& Pane,const FIntPoint& Struck)
    {
        auto* Broken=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/M_BrokenGlass.M_BrokenGlass"));
        auto* Clear=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/M_ShopGlass.M_ShopGlass"));
        if (!Broken || !Clear) return nullptr;
        // The same blow gives the same pieces on every machine.
        FRandomStream Random(HashCombine(GetTypeHash(Pane.Model),GetTypeHash(Struck)));
        const auto R=[&Random] { return double(Random.FRand()); };
        const bool bOther=Pane.bTwin && Struck.X<0,bTop=OnTop(Pane,Struck);
        const double X0=bOther ? -Pane.Left[1] : Pane.Left[0],X1=bOther ? -Pane.Left[0] : Pane.Left[1];
        // Up the front pane, or forward on the top one.
        const double Z0=bTop ? Pane.Box.Min.X+1. : Pane.Height[0],Z1=bTop ? Pane.Box.Max.X-1. : Pane.Height[1];
        const FVector2D Blow(Struck.X,Struck.Y);
        FBuild Build;
        Build.Blow=Blow;
        Build.bTop=bTop;
        Build.Level=bTop ? Pane.Box.Max.Z : Pane.X;
        Build.Pivot=Pane.Pivot*FVector(1,bOther ? -1 : 1,1);
        Build.Attributes.Register();
        Build.Attributes.GetVertexInstanceUVs().SetNumChannels(6);
        const FName Slots[2]={TEXT("Broken"),TEXT("Clear")};
        Build.Pieces=Build.Mesh.CreatePolygonGroup();
        Build.Attributes.GetPolygonGroupMaterialSlotNames()[Build.Pieces]=Slots[0];

        // Rings round the blow: small pieces near it, long ones far away.
        TArray<FVector2D> Seeds;
        const double Far=FVector2D(FMath::Max(Blow.X-X0,X1-Blow.X),FMath::Max(Blow.Y-Z0,Z1-Blow.Y)).Size();
        static constexpr int32 Around[]={6,7,9,10,10,9,9};
        int32 Ring=0;
        for (double Radius=2.4;Radius<Far;Radius*=1.62,++Ring)
        {
            const int32 Count=Around[FMath::Min<int32>(Ring,UE_ARRAY_COUNT(Around)-1)];
            const double First=R()*UE_DOUBLE_TWO_PI;
            for (int32 I=0;I<Count;++I)
            {
                const double Angle=First+(I+.32*(R()-.5))/Count*UE_DOUBLE_TWO_PI,Out=Radius*(1.+.3*(R()-.5));
                const FVector2D At=Blow+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*Out;
                if (At.X>X0+1. && At.X<X1-1. && At.Y>Z0+1. && At.Y<Z1-1.) Seeds.Add(At);
            }
        }
        const auto Board=[&Pane](double Z)
        {
            double Top=0;
            for (const FBoard& Each:Pane.Open) if (Each.From<Z) Top=Each.From;
            return Top;
        };
        // Time to fall from Z to Floor with an upward speed.
        const auto Fall=[](double Z,double Up,double Floor) { return (Up+FMath::Sqrt(Up*Up+4.*490.*FMath::Max(.5,Z-Floor)))/980.; };
        for (const FVector2D& Seed:Seeds)
        {
            FShape Shape={{X0,Z0},{X1,Z0},{X1,Z1},{X0,Z1}};
            for (const FVector2D& Other:Seeds) if (&Other!=&Seed && Shape.Num()) Shape=Cut(Shape,Seed,Other);
            if (Shape.Num()<3) continue;
            FBuild::FShard Shard;
            FVector2D Middle=FVector2D::ZeroVector;
            for (const FVector2D& P:Shape) Middle+=P/Shape.Num();
            double Size=0,High=0;
            for (const FVector2D& P:Shape)
            {
                Size=FMath::Max(Size,FVector2D::Distance(P,Middle));
                High=FMath::Max(High,FMath::Abs(P.Y-Middle.Y));
            }
            const double Away=FVector2D::Distance(Middle,Blow),Near=FMath::Exp(-Away/22.);
            // Inwards onto the board, or outwards to the ground in front of the furniture.
            const bool bInside=bTop || Size>8. || R()<.5+.4*Near;
            const double From=bTop ? Pane.Box.Max.Z : Middle.Y;
            const double Floor=bInside ? Board(From)+.5 : .6+R()*.5,Up=Near*40.*(R()-.2)-6.*R();
            Shard.Middle=Middle;
            Shard.Land=Fall(From,Up,Floor);
            // A landed piece lies flat: its height becomes depth, so it is placed to fit between the frame and the back.
            const double In=bTop ? (Size>8. ? 0. : Middle.Y-FMath::Clamp(Middle.Y+(Middle.Y-Blow.Y)/FMath::Max(Away,1e-3)*Near*6.,Z0+High,Z1-High)) :
                bInside ? FMath::Min(Pane.Depth-High-1.,High+1.+R()*FMath::Min(14.,6.+Near*12.)) : -(Pane.Front+4.+R()*14.);
            const double Drift=((Middle.X-Blow.X)/FMath::Max(Away,1e-3)*Near*34.+(R()-.5)*9.)*Shard.Land;
            const double Over=Size>8. ? 0. : FMath::Max(X0+Size-Middle.X,FMath::Min(X1-Size-Middle.X,Drift));
            Shard.Speed=FVector(Over/Shard.Land,Up,In/Shard.Land);
            Shard.Spin=FVector(R()-.5,R()-.5,R()-.5)*(Size>14. ? 3.2 : 11.);
            if (bTop) Shard.Spin.X=Shard.Spin.Y=0.;
            // A fan from the centre, so the distance to the edge draws the line between pieces.
            const FVertexInstanceID Centre=Build.Corner(Shard,Middle,1.);
            TArray<FVertexInstanceID,TInlineAllocator<16>> Rim;
            for (const FVector2D& P:Shape) Rim.Add(Build.Corner(Shard,P,0.));
            for (int32 I=0;I<Rim.Num();++I) Build.Mesh.CreateTriangle(Build.Pieces,{Centre,Rim[I],Rim[(I+1)%Rim.Num()]});
        }
        const auto Chip=[&Build](const FBuild::FShard& Shard,const FVector2D& A,const FVector2D& B,const FVector2D& C)
        {
            Build.Mesh.CreateTriangle(Build.Pieces,{Build.Corner(Shard,A,.6),Build.Corner(Shard,B,0.),Build.Corner(Shard,C,0.)});
        };
        // Splinters jump from the blow and are gone in under a second.
        for (int32 I=0;I<26;++I)
        {
            const double Angle=R()*UE_DOUBLE_TWO_PI,Out=1.+R()*7.,Size=.5+R()*1.1,Turn=R()*UE_DOUBLE_TWO_PI;
            FBuild::FShard Shard;
            Shard.Middle=Blow+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*Out;
            const double Side=R()<.5 ? -1. : 1.;
            Shard.Speed.X=FMath::Cos(Angle)*(30.+R()*80.);
            Shard.Speed.Z=Side*(25.+R()*70.);
            Shard.Speed.Y=20.+R()*110.;
            Shard.Spin=FVector(R()-.5,R()-.5,R()-.5)*30.;
            if (bTop) Shard.Spin.X=Shard.Spin.Y=0.;
            Shard.Land=9.;
            Shard.Kind=1;
            FVector2D P[3];
            for (int32 K=0;K<3;++K)
            {
                const double A=Turn+K*2.1+R();
                P[K]=Shard.Middle+FVector2D(FMath::Cos(A),FMath::Sin(A))*Size;
            }
            Chip(Shard,P[0],P[1],P[2]);
        }
        // Teeth that stay in the frame: the lasting sign of a robbed piece.
        const auto Teeth=[&](const FVector2D& From,const FVector2D& To,const FVector2D& In)
        {
            const int32 Count=FMath::Max(3,FMath::RoundToInt32(FVector2D::Distance(From,To)/13.));
            for (int32 I=0;I<Count;++I)
            {
                if (R()<.22) continue;
                const double A=(I+R()*.25)/Count,B=(I+.75+R()*.25)/Count,Wild=R(),Tall=1.6+Wild*Wild*6.5,Tip=A+(B-A)*(.25+.5*R());
                FBuild::FShard Shard;
                Shard.Middle=FMath::Lerp(From,To,Tip);
                Shard.Kind=2;
                Chip(Shard,Shard.Middle+In*Tall,FMath::Lerp(From,To,A),FMath::Lerp(From,To,B));
            }
        };
        Teeth({X0,Z0},{X1,Z0},{0,1});
        Teeth({X1,Z0},{X1,Z1},{-1,0});
        Teeth({X1,Z1},{X0,Z1},{0,-1});
        Teeth({X0,Z1},{X0,Z0},{1,0});

        if (Pane.Box.IsValid)
        {
            Build.Whole=Build.Mesh.CreatePolygonGroup();
            Build.Attributes.GetPolygonGroupMaterialSlotNames()[Build.Whole]=Slots[1];
            const FVector &A=Pane.Box.Min,&B=Pane.Box.Max;
            for (const double Y:{A.Y,B.Y}) Build.Quad({A.X,Y,A.Z},{B.X,Y,A.Z},{B.X,Y,B.Z},{A.X,Y,B.Z});
            if (bTop) Build.Quad({B.X,A.Y,A.Z},{B.X,B.Y,A.Z},{B.X,B.Y,B.Z},{B.X,A.Y,B.Z});
            else Build.Quad({A.X,A.Y,B.Z},{B.X,A.Y,B.Z},{B.X,B.Y,B.Z},{A.X,B.Y,B.Z});
        }
        auto* Mesh=NewObject<UStaticMesh>(GetTransientPackage(),NAME_None,RF_Transient);
        Mesh->GetStaticMaterials().Emplace_GetRef(Broken,Slots[0]).UVChannelData=FMeshUVChannelInfo(1.f);
        if (Pane.Box.IsValid) Mesh->GetStaticMaterials().Emplace_GetRef(Clear,Slots[1]).UVChannelData=FMeshUVChannelInfo(1.f);
        UStaticMesh::FBuildMeshDescriptionsParams Params;
        Params.bMarkPackageDirty=false;
        Params.bCommitMeshDescription=false;
        Params.bFastBuild=true;
        // Speeds and seconds travel in the UV channels.
        Params.PerLODOverrides.AddDefaulted_GetRef().bUseFullPrecisionUVs=true;
        return Mesh->BuildFromMeshDescriptions({&Build.Mesh},Params) ? Mesh : nullptr;
    }

    UStaticMesh* ShatterWindow(int32 Seed,double Width,double Height,double Sill,const FVector2D& BlowIn)
    {
        auto* Broken=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/M_BrokenGlass.M_BrokenGlass"));
        if (!Broken || Width<20. || Height<20.) return nullptr;
        const double HalfW=Width*.5, HalfH=Height*.5;
        const double X0=-HalfW, X1=HalfW, Z0=-HalfH, Z1=HalfH;
        const FVector2D Blow(FMath::Clamp(BlowIn.X,X0+6.,X1-6.),FMath::Clamp(BlowIn.Y,Z0+6.,Z1-6.));
        FRandomStream Random(HashCombine(GetTypeHash(Seed),HashCombine(GetTypeHash(FMath::RoundToInt32(Blow.X)),GetTypeHash(FMath::RoundToInt32(Blow.Y)))));
        const auto R=[&Random] { return double(Random.FRand()); };
        FBuild Build;
        Build.Blow=Blow;
        Build.bTop=false;
        Build.Level=0.;
        Build.Pivot=FVector::ZeroVector;
        Build.Attributes.Register();
        Build.Attributes.GetVertexInstanceUVs().SetNumChannels(6);
        const FName Slot(TEXT("Broken"));
        Build.Pieces=Build.Mesh.CreatePolygonGroup();
        Build.Attributes.GetPolygonGroupMaterialSlotNames()[Build.Pieces]=Slot;

        // Concentric Voronoi rings around the impact point: denser near the strike, larger plates near the frame.
        TArray<FVector2D> Seeds;
        const double Far=FVector2D(FMath::Max(Blow.X-X0,X1-Blow.X),FMath::Max(Blow.Y-Z0,Z1-Blow.Y)).Size();
        static constexpr int32 Around[]={6,8,9,10,10,9,8};
        int32 Ring=0;
        for (double Radius=10.;Radius<Far;Radius*=1.58,++Ring)
        {
            const int32 Count=Around[FMath::Min<int32>(Ring,UE_ARRAY_COUNT(Around)-1)];
            const double First=R()*UE_DOUBLE_TWO_PI;
            for (int32 I=0;I<Count;++I)
            {
                const double Angle=First+(I+.34*(R()-.5))/Count*UE_DOUBLE_TWO_PI, Out=Radius*(1.+.28*(R()-.5));
                const FVector2D At=Blow+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*Out;
                if (At.X>X0+4. && At.X<X1-4. && At.Y>Z0+4. && At.Y<Z1-4.) Seeds.Add(At);
            }
        }
        if (Seeds.IsEmpty()) Seeds.Add(Blow);
        const double GroundZ=Z0-FMath::Max(0.,Sill)+1.5;
        const auto Fall=[](double Z,double Up,double Floor) { return (Up+FMath::Sqrt(Up*Up+4.*490.*FMath::Max(1.,Z-Floor)))/980.; };
        for (const FVector2D& Site:Seeds)
        {
            FShape Shape={{X0,Z0},{X1,Z0},{X1,Z1},{X0,Z1}};
            for (const FVector2D& Other:Seeds) if (&Other!=&Site && Shape.Num()) Shape=Cut(Shape,Site,Other);
            if (Shape.Num()<3) continue;
            FBuild::FShard Shard;
            FVector2D Middle=FVector2D::ZeroVector;
            for (const FVector2D& P:Shape) Middle+=P/Shape.Num();
            double Size=0;
            for (const FVector2D& P:Shape) Size=FMath::Max(Size,FVector2D::Distance(P,Middle));
            const double Away=FVector2D::Distance(Middle,Blow), Near=FMath::Exp(-Away/65.);
            // Most shards burst inward into the shop; a fraction scatter outward onto the sidewalk.
            const bool bInside=R()<.72+.20*Near;
            const double Up=Near*65.*(R()-.15)-10.*R();
            Shard.Middle=Middle;
            Shard.Land=Fall(Middle.Y,Up,GroundZ+R()*2.);
            const double Travel=bInside ? (22.+R()*95.+Near*75.) : -(16.+R()*58.+Near*35.);
            const double Drift=((Middle.X-Blow.X)/FMath::Max(Away,1e-3)*Near*55.+(R()-.5)*22.)*Shard.Land;
            Shard.Speed=FVector(Drift/Shard.Land,Up,Travel/Shard.Land);
            Shard.Spin=FVector(R()-.5,R()-.5,R()-.5)*(Size>28. ? 4.2 : 11.5);
            const FVertexInstanceID Centre=Build.Corner(Shard,Middle,1.);
            TArray<FVertexInstanceID,TInlineAllocator<16>> Rim;
            for (const FVector2D& P:Shape) Rim.Add(Build.Corner(Shard,P,0.));
            for (int32 I=0;I<Rim.Num();++I) Build.Mesh.CreateTriangle(Build.Pieces,{Centre,Rim[I],Rim[(I+1)%Rim.Num()]});
        }
        const auto Chip=[&Build](const FBuild::FShard& Shard,const FVector2D& A,const FVector2D& B,const FVector2D& C)
        {
            Build.Mesh.CreateTriangle(Build.Pieces,{Build.Corner(Shard,A,.6),Build.Corner(Shard,B,0.),Build.Corner(Shard,C,0.)});
        };
        // Fast splinters burst out from the strike and vanish in under a second.
        for (int32 I=0;I<34;++I)
        {
            const double Angle=R()*UE_DOUBLE_TWO_PI, Out=2.+R()*22., Size=1.2+R()*2.8, Turn=R()*UE_DOUBLE_TWO_PI;
            FBuild::FShard Shard;
            Shard.Middle=Blow+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*Out;
            const double Side=R()<.7 ? 1. : -1.;
            Shard.Speed.X=FMath::Cos(Angle)*(45.+R()*130.);
            Shard.Speed.Z=Side*(55.+R()*140.);
            Shard.Speed.Y=30.+R()*140.;
            Shard.Spin=FVector(R()-.5,R()-.5,R()-.5)*32.;
            Shard.Land=9.;
            Shard.Kind=1;
            FVector2D P[3];
            for (int32 K=0;K<3;++K)
            {
                const double A=Turn+K*2.1+R();
                P[K]=Shard.Middle+FVector2D(FMath::Cos(A),FMath::Sin(A))*Size;
            }
            Chip(Shard,P[0],P[1],P[2]);
        }
        // Jagged glass teeth stay in the perimeter frame after the pane shatters.
        const auto Teeth=[&](const FVector2D& From,const FVector2D& To,const FVector2D& In)
        {
            const int32 Count=FMath::Max(4,FMath::RoundToInt32(FVector2D::Distance(From,To)/22.));
            for (int32 I=0;I<Count;++I)
            {
                if (R()<.24) continue;
                const double A=(I+R()*.22)/Count, B=(I+.78+R()*.22)/Count, Wild=R();
                const double Tall=3.0+Wild*Wild*11.5, Tip=A+(B-A)*(.25+.5*R());
                FBuild::FShard Shard;
                Shard.Middle=FMath::Lerp(From,To,Tip);
                Shard.Kind=2;
                Chip(Shard,Shard.Middle+In*Tall,FMath::Lerp(From,To,A),FMath::Lerp(From,To,B));
            }
        };
        Teeth({X0,Z0},{X1,Z0},{0,1});
        Teeth({X1,Z0},{X1,Z1},{-1,0});
        Teeth({X1,Z1},{X0,Z1},{0,-1});
        Teeth({X0,Z1},{X0,Z0},{1,0});

        auto* Mesh=NewObject<UStaticMesh>(GetTransientPackage(),NAME_None,RF_Transient);
        Mesh->GetStaticMaterials().Emplace_GetRef(Broken,Slot).UVChannelData=FMeshUVChannelInfo(1.f);
        UStaticMesh::FBuildMeshDescriptionsParams Params;
        Params.bMarkPackageDirty=false;
        Params.bCommitMeshDescription=false;
        Params.bFastBuild=true;
        Params.PerLODOverrides.AddDefaulted_GetRef().bUseFullPrecisionUVs=true;
        return Mesh->BuildFromMeshDescriptions({&Build.Mesh},Params) ? Mesh : nullptr;
    }
}
