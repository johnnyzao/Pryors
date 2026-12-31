// Included by PryorsBodyMesh.cpp. A raised pistol: both arms reach out along the barrel and the elbows open to their own sides,
// as people hold one. The palms, the fingers and the line of the barrel stay as fitted. It is the pose only: the shot never reads it.
namespace PryorsPistolHold
{
    // How much further the hands go, in centimetres, and how straight an arm may get on the way.
    constexpr double Reach=10., Straight=.965;
    // Each elbow, in degrees out from straight down. The firing one opens less: more would stick out beside the sights.
    constexpr double Support=45., Firing=20.;

    // Barrel is the way the weapon points, in component space. Share goes from the fitted pose to the open one.
    inline void Open(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FVector& Barrel,bool bRightFires,double Share)
    {
        int32 Top[2], Mid[2], Hand[2];
        double Way=Reach*Share;
        for (int32 I=0;I<2;++I)
        {
            Top[I]=Ref.FindBoneIndex(Arms[I].Upper); Mid[I]=Ref.FindBoneIndex(Arms[I].Lower); Hand[I]=Ref.FindBoneIndex(Arms[I].End);
            if (!Pose.IsValidIndex(Top[I]) || !Pose.IsValidIndex(Mid[I]) || !Pose.IsValidIndex(Hand[I])) return;
        }
        for (int32 I=0;I<2;++I)
        {
            const FVector A=Pose[Top[I]].GetLocation(), B=Pose[Mid[I]].GetLocation(), C=Pose[Hand[I]].GetLocation();
            const double Longest=Straight*((B-A).Size()+(C-B).Size());
            while (Way>0. && (C+Barrel*Way-A).Size()>Longest) Way-=.25;
        }
        Way=FMath::Max(0.,Way);
        const FVector Across=(Pose[Top[0]].GetLocation()-Pose[Top[1]].GetLocation()).GetSafeNormal();
        for (int32 I=0;I<2;++I)
        {
            const bool bRight=I==1;
            if (Way>0.) PryorsSupportGrip::Shift(Pose,Ref,Barrel*Way,bRight);
            // Turn about shoulder to wrist: the hand stays where it is.
            const FVector Root=Pose[Top[I]].GetLocation(), Wrist=Pose[Hand[I]].GetLocation(), Line=(Wrist-Root).GetSafeNormal();
            const double Angle=FMath::DegreesToRadians(bRight==bRightFires ? Firing : Support);
            const FVector Now=FVector::VectorPlaneProject(Pose[Mid[I]].GetLocation()-Root,Line).GetSafeNormal();
            const FVector To=FVector::VectorPlaneProject(Across*(Arms[I].Side*FMath::Sin(Angle))-FVector::UpVector*FMath::Cos(Angle),Line).GetSafeNormal();
            if (Now.IsNearlyZero() || To.IsNearlyZero()) continue;
            const FQuat Swing(Line,FMath::Atan2((Now^To)|Line,Now|To)*Share);
            TransformBranch(Pose,Ref,Top[I],Swing,Root);
            TransformBranch(Pose,Ref,Hand[I],Swing.Inverse(),Wrist);
            PryorsSupportGrip::Forearm(Pose,Ref,1.,bRight);
        }
    }
}
