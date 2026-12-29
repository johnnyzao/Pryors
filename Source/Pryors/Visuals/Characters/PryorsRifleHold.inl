#pragma once

// The stride clips hold one long gun, and each design has its own stock and magazine. These keep every one of them out of
// Raven's and Hush's arms, chest and head, walking, running, sprinting and at the holster, with the wrist inside its range.
// In the sprint only the arm gives way: the weapon keeps the angle of the clip. The AWX also stands 8 degrees more upright,
// because its stock passes outside the elbow of the hand that PryorsCarryHands closes on it.
// Measured on the skins of both bodies. The firing hand never leaves the grip: the arm and the weapon move together.
namespace PryorsRifleHold
{
    // The elbow's swing about the line from the shoulder to the wrist, the hand ahead, out and up in cm, then the weapon's
    // yaw, pitch and roll about the wrist. Angles in degrees.
    constexpr int32 Values=7;
    struct FHold { double V[Values]={}; };
    struct FRow { double V[6][Values]={}; };
    // Walk and run for both bodies, then the sprint and the holster, Raven and Hush.
    static const FRow Rows[]={
        {{{0.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {-20.5,0.8,6.,1.,0.,0.,0.},{-14.6,-0.3,3.7,-0.8,0.,0.,0.},
          {-15.9,0.8,1.9,1.1,-9.7,10.1,-4.8},{-15.5,0.1,1.6,-1.,-13.5,-0.1,-0.5}}}, // MK4-A
        {}, // PX9-S
        {{{6.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,-0.3,2.,0.,0.},
          {0.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {-7.6,-1.8,3.7,-3.9,-4.6,-17.4,11.7},{-5.,-0.6,3.3,-2.3,18.5,12.1,6.6}}}, // R-880
        {{{-4.,1.3,1.1,0.6,2.6,0.6,-2.5},{-2.5,1.4,0.4,0.,2.6,0.7,-1.6},
          {-35.,-1.5,7.3,6.5,0.,-1.5,-8.},{-38.,-2.,5.3,5.,-0.5,-1.5,-7.5},
          {-20.8,2.4,2.3,2.,-14.9,16.3,-3.4},{-24.7,0.5,4.2,-2.9,-22.9,-4.,-3.1}}}, // AWX
        {{{0.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {1.4,-0.3,-0.1,-0.6,0.,0.,0.},{-28.,-0.5,3.4,1.7,0.,0.,0.},
          {-18.3,1.6,1.8,1.9,-4.4,17.4,-3.2},{-18.2,0.5,1.9,1.6,-10.6,8.4,-3.3}}}, // KA-47
        {{{0.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {4.8,2.2,0.,2.2,0.,0.,0.},{-34.8,-3.3,6.5,5.8,0.,0.,0.},
          {-13.6,4.7,2.2,4.1,10.8,18.6,-1.8},{-18.7,5.3,3.5,3.,24.3,34.8,-7.3}}}, // MX7
        {{{0.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {-1.3,3.4,-1.3,-3.4,0.,0.,0.},{-25.,-1.1,3.,-0.5,0.,0.,0.},
          {-16.9,1.4,1.8,0.7,-8.9,9.9,-3.3},{-14.6,-0.2,1.7,-0.4,-11.9,-0.9,-2.3}}}, // GR-12
        {{{0.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {0.,1.7,-1.2,-1.7,0.,0.,0.},{-22.,-0.2,4.3,0.2,0.,0.,0.},
          {-18.8,0.6,1.8,1.2,-10.4,10.4,-3.6},{-20.,-0.3,2.1,0.3,-15.4,3.7,-3.}}}, // VX-9
        {}, // Desert Hawk
        {}, // R-38
        {{{-8.,0.,2.2,2.5,0.,0.,0.},{-6.,1.3,0.,0.,0.,0.,0.},
          {0.9,0.,-1.6,0.8,0.,0.,0.},{-23.8,-1.5,2.7,0.7,0.,0.,0.},
          {-18.7,1.4,1.1,2.1,-8.5,11.9,0.3},{-21.3,-0.3,2.6,0.6,-16.,2.1,-3.8}}}, // T-45
        {{{0.,0.,0.,0.6,1.,0.,0.},{2.6,-0.6,-1.4,0.8,6.1,3.7,-2.9},
          {-23.6,-0.6,6.5,3.8,0.,0.,0.},{-17.8,0.,2.4,4.1,0.,0.,0.},
          {-17.4,-0.8,5.1,-2.7,-19.4,-10.3,-16.8},{-17.8,1.9,1.5,1.9,-20.,4.1,-3.2}}}, // LB-6
        {{{-6.,0.,0.,0.,0.,0.,0.},{0.,0.,0.,0.,0.,0.,0.},
          {1.1,3.9,-0.5,-2.4,0.,0.,0.},{-21.7,-0.2,1.7,1.4,0.,0.,0.},
          {-9.1,0.7,0.9,1.,-8.5,6.6,0.3},{-8.9,0.4,1.2,-0.1,-6.3,3.6,-2.1}}}}; // G-200
    static_assert(UE_ARRAY_COUNT(Rows)==WeaponDesigns::Count);

    // Halfway between the sprint and any other hold the weapon swings past the arm and the head. The elbow and the hand
    // give way there, and nowhere else: swing, ahead and out, Raven and Hush.
    static const double Cross[WeaponDesigns::Count][2][3]={
        {{0.,0.,0.},{0.,5.,4.}},
        {{0.,0.,0.},{0.,0.,0.}},
        {{0.,0.,0.},{0.,0.,0.}},
        {{-15.,5.,4.},{-15.,5.,4.}},
        {{15.,5.,0.},{0.,3.,4.}},
        {{0.,0.,0.},{-25.,3.,4.}},
        {{15.,5.,0.},{0.,5.,4.}},
        {{15.,5.,0.},{-15.,5.,4.}},
        {{0.,0.,0.},{0.,0.,0.}},
        {{0.,0.,0.},{0.,0.,0.}},
        {{-15.,9.,3.},{0.,3.,4.}},
        {{0.,3.,4.},{0.,0.,0.}},
        {{-10.,3.,7.},{0.,3.,4.}}};

    // Stride is how much of the hold of the stride is on the arms, Holster how much of the place beside the hip.
    inline FHold At(int32 Design,bool bRaven,double Run,double Sprint,double Stride,double Holster)
    {
        FHold Out;
        if (Design<0 || Design>=WeaponDesigns::Count) return Out;
        const auto& Row=Rows[Design].V;
        const int32 Body=bRaven ? 0 : 1;
        for (int32 I=0;I<Values;++I)
            Out.V[I]=(FMath::Lerp(FMath::Lerp(Row[0][I],Row[1][I],Run),Row[2+Body][I],Sprint)+
                (I<3 ? Cross[Design][Body][I]*4.*Sprint*(1.-Sprint) : 0.))*Stride+Row[4+Body][I]*Holster;
        return Out;
    }

    // Both arms turn as one about the line of the shoulders, so the hands keep their places on the weapon.
    inline void Raise(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Degrees)
    {
        const int32 Left=Ref.FindBoneIndex(TEXT("upperarm_l")), Right=Ref.FindBoneIndex(TEXT("upperarm_r"));
        if (FMath::Abs(Degrees)<.01 || !Pose.IsValidIndex(Left) || !Pose.IsValidIndex(Right)) return;
        const FVector Across=(Pose[Left].GetLocation()-Pose[Right].GetLocation()).GetSafeNormal();
        if (Across.IsNearlyZero()) return;
        const FQuat Turn(Across,FMath::DegreesToRadians(Degrees));
        for (const int32 Arm:{Left,Right}) TransformBranch(Pose,Ref,Arm,Turn,Pose[Arm].GetLocation());
    }

    // Component space: +Y ahead, X to the left and Z up. Sight takes the grip bone to the weapon.
    inline void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 GripBone,const FQuat& Sight,const FHold& Hold)
    {
        double Any=0.;
        for (const double V:Hold.V) Any+=FMath::Abs(V);
        const int32 Other=Ref.FindBoneIndex(TEXT("upperarm_l")), Upper=Ref.FindBoneIndex(TEXT("upperarm_r")),
            Lower=Ref.FindBoneIndex(TEXT("lowerarm_r")), Hand=Ref.FindBoneIndex(TEXT("hand_r"));
        if (Any<.01 || !Pose.IsValidIndex(Other) || !Pose.IsValidIndex(Upper) || !Pose.IsValidIndex(Lower) ||
            !Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(GripBone)) return;
        const FVector Top=Pose[Upper].GetLocation(), Elbow=Pose[Lower].GetLocation(), Wrist=Pose[Hand].GetLocation();
        const FVector Across=(Pose[Other].GetLocation()-Top).GetSafeNormal();
        const FVector Ahead=FVector::CrossProduct(FVector::UpVector,Across).GetSafeNormal();
        const FVector Goal=Wrist+Ahead*Hold.V[1]-Across*Hold.V[2]+FVector::UpVector*Hold.V[3];
        const double A=(Elbow-Top).Size(), B=(Wrist-Elbow).Size(), Reach=FMath::Min((Goal-Top).Size(),(A+B)*.995);
        const FVector Way=(Goal-Top).GetSafeNormal();
        if (Ahead.IsNearlyZero() || Way.IsNearlyZero() || A<1. || B<1. || Reach<=FMath::Abs(A-B)+.1) return;
        const FVector Pole=FQuat(Way,FMath::DegreesToRadians(Hold.V[0])).RotateVector(Elbow-Top);
        const FVector Side=FVector::VectorPlaneProject(Pole,Way).GetSafeNormal();
        if (Side.IsNearlyZero()) return;
        const FQuat Weapon=Pose[GripBone].GetRotation()*Sight;
        const FQuat Palm=FQuat(Weapon.GetAxisZ(),FMath::DegreesToRadians(Hold.V[4]))*
            FQuat(Weapon.GetAxisY(),FMath::DegreesToRadians(Hold.V[5]))*
            FQuat(Weapon.GetAxisX(),FMath::DegreesToRadians(Hold.V[6]))*Pose[Hand].GetRotation();
        const double Along=(A*A-B*B+Reach*Reach)/(2.*Reach);
        const FVector Bend=Top+Way*Along+Side*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along)), End=Top+Way*Reach;
        TransformBranch(Pose,Ref,Upper,FQuat::FindBetweenVectors(Elbow-Top,Bend-Top),Top);
        const FVector Joint=Pose[Lower].GetLocation();
        TransformBranch(Pose,Ref,Lower,FQuat::FindBetweenVectors(Pose[Hand].GetLocation()-Joint,End-Joint),Joint);
        TransformBranch(Pose,Ref,Hand,(Palm*Pose[Hand].GetRotation().Inverse()).GetNormalized(),Pose[Hand].GetLocation());
    }
}
