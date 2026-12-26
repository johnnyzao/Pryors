// Included by PryorsNeighbourhood.cpp, inside PryorsNeighbourhoodPlan::Built and after FSite.
// Draws an approved house from its FHouseData: meshes, solid boxes, lamps and garage doors.
// Everything here answers false while the files of the house are not imported, and the plain shapes stay.

FString HousePath(const FHouseData& House,const char* Name)
{
    if (Name[0]=='/') return ANSI_TO_TCHAR(Name);
    const FString Folder=ANSI_TO_TCHAR(House.Folder);
    return FString::Printf(TEXT("/Game/Pryors/Environments/Homes/%s/SM_%s"),*Folder,*Folder)+ANSI_TO_TCHAR(Name);
}
bool HasHouse(const FHouseData& House)
{
    if (&House!=&RanchData)
    {
        for (const FFixed& M : House.Meshes) if (!FPackageName::DoesPackageExist(HousePath(House,M.Name))) return false;
        return !House.Meshes.empty() && FPackageName::DoesPackageExist(&House==&FirstData ? HousePath(House,"DoorFront") : &House==&BrickData ? HousePath(House,"_Gate_Section1") : HousePath(RanchData,"Door"));
    }
    for (const char* Name : {"_Brick","_Wall","_Trim","Door","Gate_Section1"}) if (!FPackageName::DoesPackageExist(HousePath(House,Name))) return false;
    return true;
}

// A solid box that nobody sees: the meshes have no collision.
void HouseVeil(FSite& Site,const FArea& At,double Z,double High)
{
    const bool bWas=Site.bVeil;
    Site.bVeil=true;
    Site.Box(Ink,(At.X0+At.X1)/2,(At.Y0+At.Y1)/2,Z,At.X1-At.X0,At.Y1-At.Y0,High);
    Site.bVeil=bWas;
}
bool HousePut(FSite& Site,const FHouseData& House,const char* Name,double X,double Y,double Z,double Yaw,uint8 Use,double Reach)
{
    return Site.Prop(HousePath(House,Name),FTransform(FRotator(0,Yaw,0),FVector(X,Y,Z)*100),Use,Reach);
}
// The walls of a cellar face its rooms only, and the sun shone through them. A dark sheet inside each wall stops it.
void CellarShade(FSite& Site,const FHouseData& House)
{
    const auto Buried=[](const FSolid& S) { return S.Z<-1 && S.High>=3 && FMath::Min(S.At.X1-S.At.X0,S.At.Y1-S.At.Y0)<.3; };
    const auto Meets=[&](const FSolid& Self,double X,double Y)
    {
        for (const FSolid& S : House.Solids)
            if (&S!=&Self && Buried(S) && X>S.At.X0 && X<S.At.X1 && Y>S.At.Y0 && Y<S.At.Y1) return true;
        return false;
    };
    for (const FSolid& S : House.Solids)
    {
        if (!Buried(S)) continue;
        constexpr double In=.06, Over=.1;
        const FArea& W=S.At;
        const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
        const double X=(W.X0+W.X1)/2, Y=(W.Y0+W.Y1)/2;
        FArea At=bAlongX ? FArea{W.X0,W.Y0+In,W.X1,W.Y1-In} : FArea{W.X0+In,W.Y0,W.X1-In,W.Y1};
        // Corners stay closed; the ends at a doorway stop short of its frame.
        if (bAlongX) { At.X0+=Meets(S,W.X0-Over,Y) ? -Over : In; At.X1+=Meets(S,W.X1+Over,Y) ? Over : -In; }
        else { At.Y0+=Meets(S,X,W.Y0-Over) ? -Over : In; At.Y1+=Meets(S,X,W.Y1+Over) ? Over : -In; }
        if (At.X1-At.X0<.02 || At.Y1-At.Y0<.02) continue;
        Site.Box(Ink,(At.X0+At.X1)/2,(At.Y0+At.Y1)/2,S.Z,At.X1-At.X0,At.Y1-At.Y0,-.02-S.Z,Shade,60);
    }
}
void HouseMeshes(FSite& Site,const FHouseData& House)
{
    for (const FFixed& M : House.Meshes) HousePut(Site,House,M.Name,M.X,M.Y,M.Z,M.Turn,M.bShade ? Shade : Paint,M.Reach);
    for (const FSolid& S : House.Solids) HouseVeil(Site,S.At,S.Z,S.High);
    CellarShade(Site,House);
}
// A piece of the plan that has a mesh of its own: only its solid box is left to draw.
bool HousePiece(FSite& Site,const FHouseData& House,const FThing& T)
{
    for (const FFixed& M : House.Meshes)
        if (M.bStands && M.X>T.X0 && M.X<T.X1 && M.Y>T.Y0 && M.Y<T.Y1 && FPackageName::DoesPackageExist(HousePath(House,M.Name)))
        {
            HouseVeil(Site,{T.X0,T.Y0,T.X1,T.Y1},0,T.High);
            return true;
        }
    return false;
}
// Hanging lamps, each with its warm light.
void HouseLamps(FSite& Site,const FHouseData& House)
{
    for (const FMark& At : House.Lamps)
    {
        const bool bModel=&House!=&RanchData || HousePut(Site,RanchData,"Pendant",At.X,At.Y,House.Ceil,0,Paint,40);
        Site.Light(At.X,At.Y,At.Z,8,InsideDay,House.Ceil,!bModel);
    }
}

// Sections of a garage door follow their rail: up, round the bend and along under the ceiling.
// X is how far out of the wall, negative into the garage, and Y the height, in metres.
FVector2D GateRail(double Along)
{
    constexpr double Up=2.45, RailRadius=.3, Bend=RailRadius*UE_PI/2;
    if (Along<Up) return FVector2D(-.11,Along);
    if (Along<Up+Bend)
    {
        const double Angle=(Along-Up)/RailRadius;
        return FVector2D(-.11-RailRadius*(1-FMath::Cos(Angle)),Up+RailRadius*FMath::Sin(Angle));
    }
    return FVector2D(-.11-RailRadius-(Along-Up-Bend),Up+RailRadius);
}
// From the middle of the opening on the midline of its wall, which looks towards +Y. Share goes from shut to open.
FTransform GateSection(int32 Section,double Share)
{
    const double Gone=Share*2.62;
    const FVector2D A=GateRail(Section*.65+Gone), B=GateRail(Section*.65+.65+Gone);
    return FTransform(FQuat::FindBetweenNormals(FVector::UpVector,FVector(0,B.X-A.X,B.Y-A.Y).GetSafeNormal()),FVector(0,A.X,A.Y)*100);
}
// The rail asset faces +Y and runs back into the garage along -Y.
FRotator GarageFacing(bool bAlongX,int Out)
{
    return FRotator(0,bAlongX ? (Out>0 ? 0. : 180.) : (Out>0 ? -90. : 90.),0);
}

FString GateSectionPath(const FHouseData& House,int32 Section)
{
    return (&House==&BrickData ? HousePath(House,"_Gate_Section") : HousePath(RanchData,"Gate_Section"))+FString::FromInt(Section+1);
}
