// Included by PryorsNeighbourhood.cpp, inside PryorsNeighbourhoodPlan::Built and after FSite.
// Approved models and grounds of 25 December 2026: grounds and kerb, plants of the plots and of the open land, tarp, car lift and gate.
// Everything here answers false while its files are not imported, and the plain shapes stay.

#define PRYORS_GROUND(Name) TEXT("/Game/Pryors/Environments/Ground/" Name)
const TCHAR* const Works=TEXT("/Game/Pryors/Environments/Neighbourhood/SM_");
const TCHAR* const Kerbs=TEXT("/Game/Pryors/Environments/Ground/SM_Kerb_");

constexpr FFinish LotGround[Homes]={{Earth.Rich,Earth.Plain,Earth.Tint,Earth.Size,PRYORS_GROUND("MI_Ground_Lot0")},{Earth.Rich,Earth.Plain,Earth.Tint,Earth.Size,PRYORS_GROUND("MI_Ground_Lot1")},
    {Earth.Rich,Earth.Plain,Earth.Tint,Earth.Size,PRYORS_GROUND("MI_Ground_Lot2")},{Grass.Rich,Grass.Plain,Grass.Tint,Grass.Size,PRYORS_GROUND("MI_Ground_Lot3")}};
constexpr FFinish Verge{Paving.Rich,Paving.Plain,0,0,PRYORS_GROUND("M_Ground_Verge")}, Lane{Paving.Rich,Paving.Plain,0,0,PRYORS_GROUND("M_Ground_Lane")},
    Setts{Paving.Rich,Paving.Plain,0,0,PRYORS_GROUND("M_Ground_Setts")}, PadGround{Cement.Rich,Cement.Plain,Cement.Tint,0,PRYORS_GROUND("M_Ground_Concrete")},
    Spill{nullptr,nullptr,0,0,PRYORS_GROUND("M_Ground_Spill")}, Field{Grass.Rich,Grass.Plain,Grass.Tint,Grass.Size,PRYORS_GROUND("M_Ground_Land")};
#undef PRYORS_GROUND

// A flat piece around the shaft of the lift. The ground beside creeps in only at the outer edges.
void PiercedFloor(FSite& Site,const FFinish& Look,const FArea& All,const FArea& Pit,double Z,double High,const FVector4& Creep,bool bJoined,uint8 Use,std::span<const FArea> Cuts={})
{
    const double X0=FMath::Clamp(Pit.X0,All.X0,All.X1),X1=FMath::Clamp(Pit.X1,All.X0,All.X1),Y0=FMath::Clamp(Pit.Y0,All.Y0,All.Y1),Y1=FMath::Clamp(Pit.Y1,All.Y0,All.Y1);
    const bool bHole=X1>X0 && Y1>Y0;
    const FArea Parts[]={{All.X0,All.Y0,bHole ? X0 : All.X1,All.Y1},{X1,All.Y0,All.X1,All.Y1},{X0,All.Y0,X1,Y0},{X0,Y1,X1,All.Y1}};
    for (int32 I=0;I<(bHole ? 4 : 1);++I)
    {
        const FArea& P=Parts[I];
        if (P.X1-P.X0<.001 || P.Y1-P.Y0<.001) continue;
        const FVector4 Edges(P.X0==All.X0 ? Creep.X : 0,P.Y0==All.Y0 ? Creep.Y : 0,P.X1==All.X1 ? Creep.Z : 0,P.Y1==All.Y1 ? Creep.W : 0);
        if (!Cuts.empty())
        {
            PiercedFloor(Site,Look,P,Cuts.front(),Z,High,Edges,bJoined,Use,Cuts.subspan(1));
            continue;
        }
        Site.Floor(Look,(P.X0+P.X1)/2,(P.Y0+P.Y1)/2,Z,P.X1-P.X0,P.Y1-P.Y0,High,Edges,bJoined,Use);
    }
}

// The concrete slab of the garage, its top where the plain path was. Never solid: the ground of the plot blocks. False while it is not imported.
bool WorkshopFloor(FSite& Site,const FHome& H)
{
    const FArea& G=H.Workshop;
    return Site.Prop(FString(Works)+TEXT("GarageFloor"),FTransform(FRotator(0,Site.ShopTurn-180,0),FVector((G.X0+G.X1)/2,(G.Y0+G.Y1)/2,.02)*100),Paint,0);
}
// Paths of a home. The worn earth of the first one is in the picture of its ground, so only its two slabs are drawn.
bool LotPaths(FSite& Site,int32 Kind,const FArea& Pit)
{
    if (!FSite::Has(LotGround[Kind]) || !FSite::Has(Setts) || !FSite::Has(PadGround)) return false;
    constexpr double E=.3;
    const auto& Paths=Home[Kind].Paths;
    for (int32 I=0;I<int32(Paths.size());++I)
    {
        const auto& P=Paths[I];
        if (P.Kind==EPath::Earth) continue;
        // The last path of the garage is its own slab.
        if (I==8 && WorkshopFloor(Site,Home[Kind])) continue;
        FArea A{P.X0,P.Y0,P.X1,P.Y1};
        // The front path keeps its edges; the ones that leave it reach under it, so no seam of grass is left between them.
        if (I==1) A.X1+=.8;
        else if (I==3) { A.Y0-=.8; A.Y1+=.8; }
        else if (I>0 && I<7) A.X0-=.8;
        const FVector4 Creep=I==0 ? FVector4(E,E,E,0) : I==2 || I==8 ? FVector4(0,E,E,E) : I==3 ? FVector4(E,0,E,0) : I==7 ? FVector4(E,E,E,E) : FVector4(0,E,0,E);
        PiercedFloor(Site,P.Kind==EPath::Paving ? Setts : PadGround,A,Pit,0,I>=7 ? .02 : .021+.001*I,Creep,I>0 && I<7,Paint);
    }
    // Loose stones of the lane that cars bring in.
    if (Kind!=Phase1) Site.Floor(Spill,0,Home[Kind].Deep/2-.75,.03,6,1.7,.004,FVector4(0,0,0,0),false,Paint,60,FQuat(FVector::ZAxisVector,PI),FVector2D(0,.85));
    return true;
}

// Whole kerb, two metres at a time, with a gap at each lane.
bool Kerb(FSite& Site,double Hand,double Cut)
{
    int32 Before=-1;
    for (int32 K=0;2*(K+1)<=Cut;++K)
    {
        const double S=2*K+1;
        bool bMouth=false;
        for (int32 I=0;I<Plots;++I) bMouth|=Side(I)==Hand && FMath::Abs(S-Lanes[I])<3.6;
        if (bMouth) continue;
        const FSpot A=From(RoadAt(S-1),0,Hand*4.42), B=From(RoadAt(S+1),0,Hand*4.42);
        const double Long=std::hypot(B.X-A.X,B.Y-A.Y);
        int32 Which=int32(uint32(K*2654435761u+(Hand>0 ? 77u : 0u))>>13)%4;
        if (Which==Before) Which=(Which+1)%4;
        Before=Which;
        Site.Go(RoadAt(S),RoadHigh(S),(RoadHigh(S+1)-RoadHigh(S-1))/2);
        const FTransform Local(FRotator(0,Hand>0 ? 180 : 0,0),FVector(Hand*Long/2,Hand*4.34,0)*100,FVector(Long/2,1,1));
        if (!Site.Prop(FString(Kerbs)+TCHAR('A'+Which),Local,Paint,140)) return false;
    }
    return true;
}

double PlantYaw(const FSite& Site,double X,double Y)
{
    const FVector Where=Site.Frame.TransformPosition(FVector(X,Y,0)*100);
    return FMath::Fmod(FMath::Abs(Where.X*.37+Where.Y*.61),360.);
}

// Trees, hedges, planters and vegetables of the plots. False keeps the old shape.
bool LotPlant(FSite& Site,const FThing& T)
{
    const double X=(T.X0+T.X1)/2, Y=(T.Y0+T.Y1)/2, W=T.X1-T.X0, D=T.Y1-T.Y0, Long=FMath::Max(W,D), Short=FMath::Min(W,D);
    const double Turn=W>=D ? 0 : 90;
    const auto Put=[&](const TCHAR* Name,double Yaw,double AtX,double AtY,const FVector& Size,uint8 Use=Wall)
    {
        return Site.Plant(Name,FTransform(FRotator(0,Yaw,0),FVector(AtX,AtY,0)*100,Size),Use);
    };
    switch (T.Kind)
    {
    case EThing::Tree:
    {
        // Every fifth is a cypress, and three of the others are olives.
        const int32 N=Site.Planted+1;
        const bool Cypress=N%5==0;
        const bool Olive=N==1 || N==4 || N==8;
        if (!Put(Cypress ? TEXT("SM_LotCypress") : Olive ? TEXT("SM_LotOlive") : TEXT("SM_LotOrange"),
            PlantYaw(Site,X,Y),X,Y,FVector(1.2),Shade)) return false;
        // Use the trunk dimensions from the lot plant importer, independent of the foliage mesh.
        const double Width=(Olive ? .44 : .30)*1.2;
        Site.Box(Wood,X,Y,0,Width,Width,(Cypress ? 2.2 : Olive ? 1.85 : 2.1)*1.2,Solid|Unseen);
        Site.Planted=N;
        return true;
    }
    case EThing::Hedge:
    {
        const int32 Rows=FMath::Max(1,FMath::RoundToInt32(Short/.8));
        for (int32 I=0;I<Rows;++I)
        {
            const double Off=((I+.5)/Rows-.5)*Short;
            if (!Put(X<-15 ? TEXT("SM_LotHedgeCamellia") : TEXT("SM_LotHedgeBox"),Turn+(I%2 ? 180 : 0),Turn ? X+Off : X,Turn ? Y : Y+Off,FVector(Long/8,Short/Rows/.8,1))) return false;
        }
        return true;
    }
    case EThing::Planter:
        if (Long<1.5) return Put(TEXT("SM_PotHydrangea"),PlantYaw(Site,X,Y),X,Y,FVector(1));
        if (Long>=3) return Put(Site.Planters++%2 ? TEXT("SM_PlanterLongBox") : TEXT("SM_PlanterLongLavender"),Turn,X,Y,FVector(Long/4,Short/.8,1));
        return Put(X<-12 ? TEXT("SM_PlanterHydrangea") : TEXT("SM_PlanterLavender"),Turn,X,Y,FVector(Long/2,Short,1));
    case EThing::Patch: return Put(TEXT("SM_VegetableBed"),Turn,X,Y,FVector(Long/5,Short/2.5,1));
    default: return false;
    }
}

// Shrubs against the house and the walls, weeds at the foot of the walls and thin grass on the bare places. Nobody bumps into them.
void LotWeeds(FSite& Site,int32 Kind,int32 Plot)
{
    const FHome& H=Home[Kind];
    // Imported concrete panels have real expansion joints and sit above the lawn.
    // Bed only the baked runs, in the same level plot frame. Leave the graded lane,
    // the workshop slab and the lift and stair openings to their own geometry.
    if (H.Data) for (int32 I=H.Data->Slab;I<H.Data->Slab+H.Data->Slabs;++I)
    {
        const FPath& P=H.Paths[I];
        if (P.Kind!=EPath::Concrete) continue;
        // The Ranch garage floor stops at the centre of its 20 cm wall.
        // Return the bed beneath that wall instead of leaving turf in both openings.
        const double BackEdge=H.Data==&RanchData && I==H.Data->Slab+1 ? P.Y0-.12 : P.Y0;
        PiercedFloor(Site,PadGround,{P.X0,BackEdge,P.X1,P.Y1},PitOf(H),0,.009+.0002*I,
            FVector4(0,0,0,0),false,Paint,H.Data->FloorCuts);
    }
    FRandomStream Dice(1225+Plot*31+Kind);
    TArray<FArea> Kept;
    for (const auto& R : H.Roofs) Kept.Add({R.X0,R.Y0,R.X1,R.Y1});
    for (const auto& P : H.Paths) Kept.Add({P.X0,P.Y0,P.X1,P.Y1});
    // A cut in the lawn must also be a cut in the scatter, including the
    // overhang of the widest tuft and the exposed coping around the steps.
    if (H.Data) for (const FArea& Cut : H.Data->FloorCuts)
        Kept.Add({Cut.X0-.18,Cut.Y0-.18,Cut.X1+.18,Cut.Y1+.18});
    if (H.Workshop.X1>H.Workshop.X0) Kept.Add(H.Workshop);
    Kept.Add(H.Container);
    Kept.Add({H.Grate.X-1.2,H.Grate.Y-1.2,H.Grate.X+1.2,H.Grate.Y+1.2});
    for (const auto& Part : H.Yard) for (const auto& T : Part) if (T.Kind!=EThing::Tree) Kept.Add({T.X0,T.Y0,T.X1,T.Y1});
    // In front of the outer doors.
    FDoorway Doors[MostDoors];
    const int32 Total=Doorways(Kind,Doors);
    for (int32 I=0;I<Total;++I)
    {
        const auto& O=Doors[I];
        const double X=O.X+(O.bAlongX ? 0 : O.Out*1.), Y=O.Y+(O.bAlongX ? O.Out*1. : 0);
        Kept.Add({X-1,Y-1,X+1,Y+1});
    }
    const auto Clear=[&](double X,double Y,double Margin)
    {
        for (const auto& A : Kept) if (X>A.X0-Margin && X<A.X1+Margin && Y>A.Y0-Margin && Y<A.Y1+Margin) return false;
        return true;
    };
    const auto Put=[&](const TCHAR* Name,double X,double Y,double Size,uint8 Use,double Reach)
    {
        return Site.Prop(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Name,FTransform(FRotator(0,Dice.FRandRange(0,360),0),FVector(X,Y,0)*100,FVector(Size)),Use,Reach);
    };
    // The places of these were chosen for the homes of the residents.
    constexpr double Shrubs[][3]={{-37,-19.5,1},{-37,-13.6,1},{-26.5,5.2,1},{-18.2,5.2,1},{-54.6,20,0},{-55,-7,0},{-44,26.6,0},{-22,26.8,0},{-12.6,26.9,0},{22.7,-20,0},{1.6,-26.8,0},{-7.2,-22,1},{-7.2,-15.5,1},{22.9,3,0}};
    for (const auto& S : Shrubs)
        if (!H.Data && Clear(S[0],S[1],.2) && !Put(S[2] ? TEXT("SM_LotHydrangea") : TEXT("SM_LotShrub"),S[0],S[1],Dice.FRandRange(.9f,1.15f),Shade,120)) return;
    const double Back=-H.Deep/2, Gate=H.Deep/2;
    for (int32 I=0,Tries=0;I<240 && Tries<4000;++Tries)
    {
        // Close to the foot, thinner away from it.
        const double Bell=FMath::Sqrt(-2*FMath::Loge(FMath::Max(1e-6,double(Dice.FRand()))))*FMath::Cos(2*PI*Dice.FRand()), Off=FMath::Abs(Bell*.55)+.45, Share=Dice.FRand();
        const double Along=Dice.FRandRange(float(H.X0),float(H.X1)), Up=Dice.FRandRange(float(Back),float(Gate));
        const double X=Share<.36 || Share>=.78 ? Along : Share<.6 ? H.X0+Off : H.X1-Off, Y=Share<.36 ? Back+Off : Share>=.78 ? Gate-Off : Up;
        if (FMath::Abs(X)<4 || !Clear(X,Y,.2) || FMath::PerlinNoise2D(FVector2D(X*.3+Plot,Y*.3+9))<-.05) continue;
        const bool bFlowers=I++%5==0;
        Put(bFlowers ? TEXT("SM_TuftFlowers") : TEXT("SM_TuftDry"),X,Y,bFlowers ? Dice.FRandRange(.7f,1) : Dice.FRandRange(.6f,1),Paint,35);
    }
    for (int32 I=0,Tries=0;I<900 && Tries<9000;++Tries)
    {
        const double X=Dice.FRandRange(float(H.X0+.6),float(H.X1-.6)), Y=Dice.FRandRange(float(Back+.6),float(Gate-.6));
        if (!Clear(X,Y,.25) || FMath::PerlinNoise2D(FVector2D(X*.35+Plot,Y*.35+5))<-.02) continue;
        ++I;
        Put(TEXT("SM_TuftGreen"),X,Y,Dice.FRandRange(.6f,1.1f),Paint,35);
    }
}

// Every plant of the open land, from the approved layout.
struct FSown { int16 Kind,X,Y,Yaw,Size,RiseX,RiseY; };
#include "PryorsNeighbourhoodField.inl"
bool HasField()
{
    static const bool bThere=FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Plants/SM_LandPine"));
    return bThere;
}
void Sow(FSite& Site)
{
    if (!HasField()) return;
    constexpr const TCHAR* Names[]={TEXT("SM_LandPine"),TEXT("SM_LandCork"),TEXT("SM_LandRound"),TEXT("SM_LandHeath"),TEXT("SM_LandBroom"),TEXT("SM_LotShrub"),TEXT("SM_LandRush")};
    // Sample the downhill lip of the trunk too. The trunk stays upright on banks.
    const auto Root=[&](const FSpot& At,double Scale)
    {
        const double R=.36*Scale;
        double Z=Site.Land.Ground(At.X,At.Y);
        for (double DX : {-R,R}) for (double DY : {-R,R})
            Z=FMath::Min(Z,Site.Land.Ground(At.X+DX,At.Y+DY));
        Site.Go(At,Z-.04);
    };
    const auto Put=[&](const FSown& P,uint8 Use,double Reach)
    {
        const FSpot At{P.X/10.,P.Y/10.,0};
        if (P.Kind<3)
        {
            // Thin the existing layout by location, independent of order and house choice.
            const uint32 Key=uint32(P.X)*73856093u ^ uint32(P.Y)*19349663u;
            if (Key%100u<37u) return;
            Root(At,P.Size/100.);
        }
        else Site.Go(At,Site.Land.Ground(At.X,At.Y)-.03,P.RiseX/100.,P.RiseY/100.);
        Site.Prop(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Names[P.Kind],FTransform(FRotator(0,P.Yaw,0),FVector::ZeroVector,FVector(P.Size/100.)),Use,Reach);
    };
    for (const auto& P : Sown) Put(P,P.Kind<3 ? Wall : P.Kind==6 ? Paint : Shade,P.Kind<3 ? 0 : P.Kind==6 ? 110 : 200);
    // Break up the first ridge with small stands, leaving the view down the entrance clear.
    const auto Posts=Fence();
    FRandomStream Stream(152);
    for (int32 I=5;I<int32(Posts.size());I+=Stream.RandRange(10,21))
    {
        const auto& A=Posts[I-1]; const auto& B=Posts[I];
        const FSpot Along{A.X,A.Y,std::atan2(B.Y-A.Y,B.X-A.X)};
        const FSpot Centre=From(Along,0,-Stream.RandRange(48,84));
        const int32 Count=Stream.RandRange(3,6);
        for (int32 K=0;K<Count;++K)
        {
            const FSpot P=From(Centre,K*7-14,Stream.RandRange(-10,10));
            if ((P.X<0 && std::abs(P.Y)<55) || FLand::Outside(Posts,P.X,P.Y)<30) continue;
            const double Scale=Stream.FRandRange(1.05f,1.58f);
            const int32 Turn=Stream.RandRange(0,359),Kind=Stream.RandRange(0,1);
            if (K%3==2) continue;
            Root({P.X,P.Y,0},Scale);
            Site.Prop(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Names[Kind],
                FTransform(FRotator(0,Turn,0),FVector::ZeroVector,FVector(Scale)),Paint,0);
        }
    }
    // The fence stops at the gate. Continue the stands on both shoulders beyond
    // the end of the asphalt, keeping the view through the middle of the gate.
    for (const FSpot& Grove : {FSpot{-42,-27},FSpot{-64,37},FSpot{-91,-50},FSpot{-110,23},
        FSpot{-125,-19},FSpot{-143,76},FSpot{-163,-85},FSpot{-178,49},FSpot{-199,-42}})
    {
        const int32 Count=Stream.RandRange(5,10);
        for (int32 K=0;K<Count;++K)
        {
            const double X=Grove.X+Stream.RandRange(-12,12), Y=Grove.Y+Stream.RandRange(-13,13);
            if (std::abs(Y)<13) continue;
            const double Scale=Stream.FRandRange(.95f,1.52f);
            const int32 Kind=Stream.RandRange(0,1);
            const int32 Turn=Stream.RandRange(0,359);
            if (K%3==2) continue;
            Root({X,Y,0},Scale);
            Site.Prop(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Names[Kind],
                FTransform(FRotator(0,Turn,0),FVector::ZeroVector,FVector(Scale)),Shade,0);
        }
    }
    // The tall ones hide a person and stop nobody.
    for (const auto& P : Thickets) Put(P,Shade,400);
}

bool Tarp(FSite& Site,const FHome& H)
{
    const FArea& G=H.Workshop;
    const FVector Centre((G.X0+G.X1)*50,(G.Y0+G.Y1)*50,0);
    if (!Site.Prop(FString(Works)+TEXT("GarageTarp"),FTransform(FRotator(0,180,0),Centre),Wall,0)) return false;
    // The imported simple shapes cover only the posts. Follow the lower edge
    // of the fabric, including the valance, for camera sweeps from either side.
    for (double Side : {-1.,1.})
    {
        auto* CanvasBlocker=NewObject<UBoxComponent>(&Site.Owner);
        CanvasBlocker->SetupAttachment(Site.Owner.GetRootComponent());
        CanvasBlocker->SetMobility(EComponentMobility::Static);
        CanvasBlocker->InitBoxExtent(FVector(376,1037,3));
        CanvasBlocker->SetRelativeTransform(FTransform(FRotator(-Side*11.3,0,0),Centre+FVector(Side*368,0,346))*Site.Frame);
        CanvasBlocker->SetGenerateOverlapEvents(false);
        CanvasBlocker->SetCanEverAffectNavigation(false);
        CanvasBlocker->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        CanvasBlocker->SetCollisionResponseToAllChannels(ECR_Ignore);
        CanvasBlocker->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
        CanvasBlocker->ComponentTags.Add(TEXT("WorkshopCanvas"));
        CanvasBlocker->RegisterComponent();
    }
    return true;
}

// One lift for both posts of the plan. Its power unit stays on the side away from the drive.
bool CarLift(FSite& Site,const FThing& Post)
{
    const FTransform At(FRotator(0,Site.ShopTurn,0),FVector((Post.X0+Post.X1)/2,(Post.Y0+Post.Y1)/2+1.865,0)*100);
    if (Site.Posts%2) { ++Site.Posts; return FPackageName::DoesPackageExist(FString(Works)+TEXT("CarLift")); }
    if (!Site.Prop(FString(Works)+TEXT("CarLift"),At,Wall,250)) return false;
    ++Site.Posts;
    return true;
}
// A workshop piece of the garage: middle of its plan box, front to the left, at the cars. False while it is not imported.
bool Workshop(FSite& Site,const FThing& T,const TCHAR* Name,double Far)
{
    return Site.Prop(FString(Works)+Name,FTransform(FRotator(0,Site.ShopTurn,0),FVector((T.X0+T.X1)/2,(T.Y0+T.Y1)/2,0)*100),Wall,Far);
}

// The gate looks along its own X. Here it looks to +Y, from the middle of the wall.
FTransform GateAt(double Deep) { return FTransform(FRotator(0,90,0),FVector(0,Deep/2-.15,0)*100); }
FTransform GateBoxAt(double Deep) { return FTransform(FVector(30,-280,115))*GateAt(Deep); }
bool HasGate()
{
    static const bool bThere=FPackageName::DoesPackageExist(FString(Works)+TEXT("PlotGate_Leaf")) && FPackageName::DoesPackageExist(FString(Works)+TEXT("PlotGateBox_Lights"));
    return bThere;
}
constexpr double GateHigh=3.3, LeafWay=540;
constexpr uint32 LampShut=0x22e064, LampHacked=0xffae1a, LampBlocked=0xff2a1c, LampOpen=0xdfe9ee, LampHit=0xeafff0;
// Mode is the one of M_GateLights: all on, two running, going out, or a little lower.
void SetLamps(UMaterialInstanceDynamic& Look,uint32 Tone,float Mode,float Gone=0)
{
    Look.SetVectorParameterValue(TEXT("Tone"),FLinearColor::FromSRGBColor(FColor(Tone>>16,(Tone>>8)&255,Tone&255)));
    Look.SetScalarParameterValue(TEXT("Mode"),Mode);
    Look.SetScalarParameterValue(TEXT("Gone"),Gone);
}
UStaticMeshComponent* GatePart(AActor& Owner,const TCHAR* Name,const FTransform& Where,bool bMoves,bool bNamed=true)
{
    auto* Part=NewObject<UPryorsSceneryMesh>(&Owner,bNamed ? FName(Name) : NAME_None);
    Part->SetMobility(bMoves ? EComponentMobility::Movable : EComponentMobility::Static);
    Part->SetupAttachment(Owner.GetRootComponent());
    Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*(FString(Works)+Name)));
    Part->SetRelativeTransform(Where);
    Part->SetCollisionProfileName(bMoves ? TEXT("BlockAll") : TEXT("NoCollision"));
    Part->SetCastShadow(bMoves);
    Part->SetGenerateOverlapEvents(false);
    Part->SetCanEverAffectNavigation(false);
    Part->RegisterComponent();
    return Part;
}
// Pillars, rail and the box outside. The leaf and the lights of a raided plot are in RaidGate, which moves them.
bool GatePosts(FSite& Site,double Deep,bool bOpen,bool bRaided)
{
    if (!HasGate()) return false;
    const FTransform At=GateAt(Deep), Box=GateBoxAt(Deep);
    const FString Path(Works);
    Site.Prop(Path+TEXT("PlotGate_PillarLeft"),FTransform(FVector(0,280,0))*At,Wall,0);
    Site.Prop(Path+TEXT("PlotGate_PillarRight"),FTransform(FVector(0,-280,0))*At,Wall,0);
    Site.Prop(Path+TEXT("PlotGate_Track"),At,Wall,0);
    Site.Prop(Path+TEXT("PlotGateBox_Body"),Box,Wall,120);
    if (bRaided) return true;
    // The lamp material needs a regular mesh component. Several closed gates share this actor.
    if (!bOpen)
    {
        auto* Lamps=GatePart(Site.Owner,TEXT("PlotGateBox_Lights"),Box*Site.Frame,false,false);
        Lamps->SetCullDistance(16000);
        return true;
    }
    if (auto* Lights=GatePart(Site.Owner,TEXT("PlotGateBox_Lights"),Box*Site.Frame,false)) if (auto* Look=Lights->CreateDynamicMaterialInstance(0)) SetLamps(*Look,LampOpen,3);
    return true;
}

// Only what is near the player: grass of the open land, in cells of 8 m that come and go. The rules are the ones of the approved layout.
struct FNearGrass
{
    static constexpr double Cell=8, Reach=48;
    static constexpr int32 Seed=1225;
    TWeakObjectPtr<AActor> Host;
    TWeakObjectPtr<UInstancedStaticMeshComponent> Kinds[3];
    // Places in the batches of each cell. An empty place is kept with no size, so the others keep their tone.
    TMap<FIntPoint,TArray<int32>> Cells;
    TArray<int32> Free[3];
    std::vector<FSpot> Edge;
    FIntPoint Last{MAX_int32,0};
    bool bFull=false;

    static double Hash(int32 X,int32 Y,int32 S)
    {
        uint32 H=uint32(X)*374761393u^uint32(Y)*668265263u^uint32(S)*(2147483647u^1274126177u);
        H=(H^H>>13)*1274126177u;
        H=(H^H>>16)*2246822519u;
        return (H^H>>15)/4294967296.;
    }
    struct FDice
    {
        uint32 A;
        double operator()() { A+=0x6D2B79F5u; uint32 T=(A^A>>15)*(1|A); T=(T+(T^T>>7)*(61|T))^T; return (T^T>>14)/4294967296.; }
    };
    static double Value(double X,double Y,int32 S)
    {
        const int32 I=FMath::FloorToInt32(X), J=FMath::FloorToInt32(Y);
        const double U=X-I, V=Y-J, A=U*U*(3-2*U), B=V*V*(3-2*V), P=Hash(I,J,S), Q=Hash(I+1,J,S), R=Hash(I,J+1,S), T=Hash(I+1,J+1,S);
        return P+(Q-P)*A+(R-P+(P-Q-R+T)*A)*B;
    }
    static double Blot(double X,double Y,double M,int32 S)
    {
        const double A=(X*.8-Y*.6)/M, B=(X*.6+Y*.8)/M;
        return .55*Value(A,B,S)+.29*Value(A*2.3+5,B*2.3,S+1)+.16*Value(A*5.1,B*5.1+9,S+2);
    }
    static double Step(double A,double B,double V) { return Smooth((V-A)/(B-A)); }
    // How deep a place is in the hollows, or how high on the round hills.
    static double Most(double X,double Y,bool bWet)
    {
        // One for each shape that is a round hill, in the order of Shapes.
        static constexpr char Hills[]="00000000000000000000000011011111110110111111001111111111001111110011100000000000000";
        double Best=0;
        for (int32 I=0;I<int32(std::size(Shapes));++I)
        {
            const auto& M=Shapes[I];
            if (bWet ? M.High>=0 : I>=int32(sizeof(Hills))-1 || Hills[I]!='1') continue;
            const FSpot P=Seen({M.X,M.Y,M.Turn*Pi/180},{X,Y});
            const double U=P.X/M.Long, V=P.Y-M.Bend*U*U, W=V/(V>0 ? M.Steep : M.Easy), Far=U*U+W*W;
            if (Far<=12) Best=FMath::Max(Best,FMath::Exp(-Far));
        }
        return Best;
    }
    bool Inside(double X,double Y) const
    {
        bool bIn=false;
        for (size_t I=0,J=Edge.size()-1;I<Edge.size();J=I++)
            if ((Edge[I].Y>Y)!=(Edge[J].Y>Y) && X<(Edge[J].X-Edge[I].X)*(Y-Edge[I].Y)/(Edge[J].Y-Edge[I].Y)+Edge[I].X) bIn=!bIn;
        return bIn;
    }
    void Grow(const FIntPoint& At,const FSpot& Base,double BaseHigh)
    {
        const FLand& Land=Measured();
        TArray<int32>& Mine=Cells.Add(At);
        FDice R{uint32(Hash(At.X,At.Y,Seed)*4294967296.)};
        const int32 Many=FMath::FloorToInt32(.2*Cell*Cell*4.2+R());
        for (int32 K=0;K<Many;++K)
        {
            const double X=(At.X+R())*Cell, Y=(At.Y+R())*Cell, A=R(), B=R(), C=R(), Yaw=R()*360, Dense=.12+.88*Step(.36,.6,Blot(X,Y,12,301));
            if (A>Dense) continue;
            const double Wet=Most(X,Y,true), Grove=Step(.4398,.5098,Blot(X,Y,118,31));
            const double Soil=.6*Step(.63,.72,Blot(X,Y,17,71))*(1-Wet);
            if (A>Dense*(1-.85*Soil)*(1-.45*Grove) || !Inside(X,Y)) continue;
            const auto Bits=Land.Near(X,Y);
            double High=Land.Ground(X,Y);
            bool bFree=Bits[0].Far>=.3 && Bits[1].Far>=.3 && Bits[2].Far>=.3;
            for (int32 I=0;I<Plots && bFree;++I) bFree=Bits[3+I].Far>=.3;
            for (int32 I=0;I<=Plots && bFree;++I) bFree=Land.ToYard(I,X,Y)>=.4;
            if (!bFree) continue;
            // On the shoulder of grass beside the road and the lanes.
            for (int32 I=0;I<3+Plots;++I) if (Bits[I].Far<Shoulder) High=FMath::Max(High,FMath::Lerp(Bits[I].High-.01,FMath::Min(High,Bits[I].High)-.03,Bits[I].Far/Shoulder));
            const double Dry=FMath::Clamp(.42+(Blot(X,Y,46,51)-.5)*1.9+.3*Most(X,Y,false)-.75*Wet,0.,1.);
            const int32 Kind=B<.12*2.4*Step(.5,.64,Blot(X,Y,24,331)) ? 0 : C<.06+Dry*Dry*.8 ? 1 : 2;
            const FSpot S=Seen(Base,{X,Y,0});
            const double RiseX=(Land.Ground(X+1,Y)-Land.Ground(X-1,Y))/2, RiseY=(Land.Ground(X,Y+1)-Land.Ground(X,Y-1))/2;
            const FQuat Tilt=FRotationMatrix::MakeFromXY(FVector(1,0,RiseX),FVector(0,1,RiseY)).ToQuat();
            const FTransform Where(FQuat(FVector::ZAxisVector,S.A)*Tilt*FQuat(FRotator(0,Yaw,0)),FVector(S.X,S.Y,High-.03-BaseHigh)*100,FVector(.65+.4*Hash(K,At.X,At.Y)));
            auto* Batch=Kinds[Kind].Get();
            int32 Id;
            if (Free[Kind].IsEmpty()) Id=Batch->AddInstance(Where);
            else { Id=Free[Kind].Pop(EAllowShrinking::No); Batch->UpdateInstanceTransform(Id,Where,false,false,true); }
            Mine.Add(Id*3+Kind);
        }
    }
    void Cut(const TArray<int32>& Gone)
    {
        for (const int32 Each : Gone)
        {
            Kinds[Each%3]->UpdateInstanceTransform(Each/3,FTransform(FQuat::Identity,FVector(0,0,-5000),FVector(.001)),false,false,true);
            Free[Each%3].Add(Each/3);
        }
    }
    bool Ready(UWorld& World)
    {
        if (Host.IsValid() && Host->GetWorld()==&World) return Kinds[0].IsValid();
        if (!HasField()) return false;
        AActor* Found=nullptr;
        for (TActorIterator<AActor> It(&World);It && !Found;++It) if (It->ActorHasTag(TEXT("Street")) && !It->IsActorBeingDestroyed()) Found=*It;
        if (!Found) return false;
        *this=FNearGrass();
        Host=Found;
        Edge=Fence();
        constexpr const TCHAR* Names[]={TEXT("SM_TuftFlowers"),TEXT("SM_TuftDry"),TEXT("SM_TuftGreen")};
        for (int32 I=0;I<3;++I)
        {
            auto* Batch=NewObject<UInstancedStaticMeshComponent>(Found);
            Batch->SetMobility(EComponentMobility::Movable);
            Batch->SetupAttachment(Found->GetRootComponent());
            Batch->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Names[I])));
            Batch->SetCollisionProfileName(TEXT("NoCollision"));
            Batch->SetCastShadow(false);
            Batch->SetGenerateOverlapEvents(false);
            Batch->SetCanEverAffectNavigation(false);
            Batch->SetCullDistances(int32((Reach-9)*100),int32(Reach*100));
            Batch->RegisterComponent();
            // Empty at registration. Recycled slots later shrink to .001 offstage.
            PryorsSceneryDetail::RegisterGrowingBatch(*Batch,.65f);
            Kinds[I]=Batch;
        }
        return true;
    }
    void Tick(UWorld& World,const FVector& Eye,bool bAll)
    {
        if (!Ready(World)) return;
        const FSpot Base=MyPlot(), Here=From(Base,Eye.X/100,Eye.Y/100);
        const FIntPoint Middle(FMath::FloorToInt32(Here.X/Cell),FMath::FloorToInt32(Here.Y/Cell));
        if (Middle==Last && bFull) return;
        Last=Middle;
        const auto Far=[&](const FIntPoint& C) { return std::hypot((C.X+.5)*Cell-Here.X,(C.Y+.5)*Cell-Here.Y); };
        bool bChanged=false;
        for (auto It=Cells.CreateIterator();It;++It) if (Far(It.Key())>Reach+14) { bChanged|=!It.Value().IsEmpty(); Cut(It.Value()); It.RemoveCurrent(); }
        TArray<TPair<double,FIntPoint>> Missing;
        for (int32 I=-7;I<=7;++I) for (int32 J=-7;J<=7;++J)
        {
            const FIntPoint C(Middle.X+I,Middle.Y+J);
            if (const double Away=Far(C); Away<Reach+6 && !Cells.Contains(C)) Missing.Add({Away,C});
        }
        Missing.Sort([](const auto& A,const auto& B) { return A.Key<B.Key; });
        // A few cells each frame, the nearest first.
        const int32 Now=bAll ? Missing.Num() : FMath::Min(3,Missing.Num());
        for (int32 I=0;I<Now;++I) { Grow(Missing[I].Value,Base,MyHigh()); bChanged=true; }
        bFull=Now==Missing.Num();
        if (bChanged) for (const auto& Each : Kinds) if (Each.IsValid()) Each->MarkRenderInstancesDirty();
    }
};
