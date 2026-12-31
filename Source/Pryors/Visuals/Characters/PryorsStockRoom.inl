#pragma once

// Included by PryorsBodyMesh.cpp. How far the firing elbow gives way to the stock.
namespace PryorsStockRoom
{
    // The butt of each stock in its own model, in centimetres: how far back, its lowest and its highest edge. Pistols have none.
    struct FStock { double Back, Low, High; };
    static constexpr FStock Stocks[]={{-25.,-1.,16.},{},{-27.,-14.,1.},{-33.,-7.,9.},{-27.,-6.,7.},{-18.,-5.,11.},{-26.,-2.,14.},{-24.,-3.,12.},{},{},
        {-35.,-9.,6.},{-37.,2.,17.},{-33.,-2.,14.}};

    // How far the firing elbow has to turn away from the weapon, in degrees, for the arm to leave the stock. The hand stays where
    // it is. Zero when they do not touch. Thick is the arm and half the stock.
    inline double StockSwing(TConstArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,int32 Design,double Thick,bool bRight)
    {
        const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
        if (!Pose.IsValidIndex(Hand) || Design<0 || Design>=UE_ARRAY_COUNT(Stocks) || Stocks[Design].Back==0.) return 0.;
        const int32 Fore=Ref.GetParentIndex(Hand), Upper=Ref.GetParentIndex(Fore);
        const FVector Top=Pose[Upper].GetLocation(), Elbow=Pose[Fore].GetLocation(), Wrist=Pose[Hand].GetLocation(), Way=(Wrist-Top).GetSafeNormal();
        const FStock& S=Stocks[Design];
        const FVector At[]={FVector(S.Back+1.,0.,S.Low+2.),FVector(S.Back+1.,0.,.5*(S.Low+S.High)),FVector(S.Back+1.,0.,S.High-2.),
            FVector(S.Back+7.,0.,S.High-3.),FVector(S.Back+7.,0.,.4*S.Low+.6*S.High-1.),FVector(S.Back+13.,0.,S.High-3.)};
        FVector Points[UE_ARRAY_COUNT(At)];
        for (int32 I=0;I<UE_ARRAY_COUNT(At);++I) Points[I]=Weapon.TransformPosition(At[I]);
        const auto Gap=[&](double Degrees)
        {
            const FVector Bend=Top+FQuat(Way,FMath::DegreesToRadians(bRight ? Degrees : -Degrees)).RotateVector(Elbow-Top);
            double Least=1.e9;
            // The butt rests against the shoulder itself, and the wrist is always beside the grip.
            for (const FVector& Point:Points)
                Least=FMath::Min(Least,double(FMath::Min(FMath::PointDistToSegment(Point,FMath::Lerp(Top,Bend,.3),Bend),FMath::PointDistToSegment(Point,Bend,FMath::Lerp(Bend,Wrist,.55)))));
            return Least-Thick;
        };
        constexpr double Step=5., Most=75.;
        double Before=Gap(0.), Best=Before, Turn=0.;
        for (double Degrees=Step;Degrees<=Most && Before<0.;Degrees+=Step)
        {
            const double Here=Gap(Degrees);
            if (Here>=0.) return Degrees-Step*Here/(Here-Before);
            if (Here>Best) { Best=Here; Turn=Degrees; }
            Before=Here;
        }
        return Turn;
    }

    // How far the firing elbow has to come down and out, in degrees, when it stands higher than Least across the chest: 0 is
    // straight down and it grows to the outside. The hand stays where it is.
    inline double ElbowDrop(TConstArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,double Least,double Given)
    {
        const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l")), Left=Ref.FindBoneIndex(TEXT("upperarm_l")), Right=Ref.FindBoneIndex(TEXT("upperarm_r"));
        if (!Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(Left) || !Pose.IsValidIndex(Right)) return 0.;
        const int32 Fore=Ref.GetParentIndex(Hand);
        const FVector Top=Pose[bRight ? Right : Left].GetLocation(), Line=(Pose[Hand].GetLocation()-Top).GetSafeNormal();
        FVector Across=Pose[Left].GetLocation()-Pose[Right].GetLocation();
        Across.Z=0.;
        Across=Across.GetSafeNormal();
        const FVector Ahead=FVector::UpVector^Across;
        const FVector Under=FVector::VectorPlaneProject(Ahead*-.3-FVector::UpVector,Line).GetSafeNormal();
        const FVector Out=FVector::VectorPlaneProject(Across*(bRight ? -1. : 1.)-Ahead*.2,Line).GetSafeNormal();
        const FVector Side=FVector::VectorPlaneProject(Out-Under*(Out|Under),Line).GetSafeNormal(), Bend=Pose[Fore].GetLocation()-Top;
        double Angle=FMath::RadiansToDegrees(FMath::Atan2(Bend|Side,Bend|Under));
        // Straight up both ways are as long: there it gives up slowly, so it never changes sides in one frame. Once it holds the
        // elbow down it keeps its side.
        const double Kept=FMath::SmoothStep(20.,60.,Given);
        if (Kept>0. && Angle>120.) Angle-=360.;
        return Angle<Least ? (Least-Angle)*FMath::Max(Kept,FMath::SmoothStep(-178.,-155.,Angle)) : 0.;
    }
}
