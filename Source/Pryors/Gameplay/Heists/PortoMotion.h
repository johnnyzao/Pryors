#pragma once

#include "Camera/PlayerCameraManager.h"

namespace PortoLocal
{
    // One world, two street readers, one basement landing. The two levels of the
    // rehearsal are offset in plan, so the transfer happens under a short fade.
    struct FMotion
    {
        struct FLeaf
        {
            TWeakObjectPtr<AActor> Actor;
            FVector Closed;
            int32 Landing;
            double Stroke;
        };
        TArray<FLeaf> Leaves;
        FTransform DrillRest=FTransform::Identity;
        double Elapsed=-1.;
        bool Ascending=false, Crossed=false, Failed=false;
        bool Read=false, UpperOpened=false, LowerOpened=false, BitEngaged=false;
        int32 Trips=0;

        static double Ramp(double Time,double From,double To)
        {
            const double T=FMath::Clamp((Time-From)/(To-From),0.,1.);
            return T*T*(3.-2.*T);
        }

        void Identify(AActor& A)
        {
            const FVector X=A.GetActorLocation();
            const bool Hall=FMath::Abs(X.X-637.)<1. && FMath::Abs(X.Z-5685.)<1.
                && FMath::Abs(FMath::Abs(FMath::Abs(X.Y)-1400.)-74.)<1.;
            const bool Below=FMath::Abs(X.X+1260.)<1. && FMath::Abs(X.Z-4965.)<1.
                && FMath::Abs(FMath::Abs(X.Y)-87.)<1.;
            if (Hall || Below)
            {
                if (auto* Root=A.GetRootComponent()) Root->SetMobility(EComponentMobility::Movable);
                // Slide within the stone jambs. Keep both leaves away from the
                // reader and the player. The fixed wall retains shaft collision.
                const int32 Landing=Hall ? (X.Y>0 ? 1 : -1) : 0;
                Leaves.Add(FLeaf{&A,X,Landing,(X.Y-Landing*1400.>0 ? 1. : -1.)*(Hall ? 103. : 108.)});
            }
            if (A.ActorHasTag(TEXT("PortoMounted"))) DrillRest=A.GetActorTransform();
        }

        void Slide(int32 Landing,double Amount)
        {
            for (const FLeaf& Leaf:Leaves)
                if (Leaf.Landing==Landing)
                    if (AActor* A=Leaf.Actor.Get())
                    {
                        const FVector To=Leaf.Closed+FVector(0,Amount*Leaf.Stroke,0);
                        A->SetActorLocation(To,false,nullptr,ETeleportType::TeleportPhysics);
                        if (Amount>.98 && A->GetActorLocation().Equals(To,.05))
                        {
                            if (Landing) UpperOpened=true;
                            else LowerOpened=true;
                        }
                    }
        }

        void Swipe(AActor& Card,double Side,double T)
        {
            // Centre of the luminous slot at X=606. Approach from the hall,
            // align the chip, swipe parallel to the reader and withdraw.
            const double Approach=Ramp(T,0.,.20)-Ramp(T,.53,.74);
            const double Stroke=Ramp(T,.16,.58);
            const FVector At(577.+24.5*Approach,Side*1600.+(Stroke-.5)*24.,5630.+11.*(1.-Approach));
            Card.SetActorLocationAndRotation(At,FRotator(90.,0.,0.),false,nullptr,ETeleportType::TeleportPhysics);
            Card.SetActorHiddenInGame(T>=.74);
            if (T>.27 && T<.48 && Card.GetActorLocation().Equals(At,.05)) Read=true;
        }

        void Bore(AActor& ToolActor,double Seconds,bool Running)
        {
            // Tip is 39.3 cm forward and 27.7 cm above the imported pivot.
            // Roll round the spindle, not the battery. Pause keeps the depth.
            const FVector Tip(-39.3,0.,27.7);
            const double Feed=Ramp(Seconds,0.,.34)*1.4+Ramp(Seconds,.34,7.8)*4.7;
            const double Motor=Running ? Ramp(Seconds,0.,.15)*(1.-Ramp(Seconds,7.75,8.)) : 0.;
            const double Roll=.018*Motor*FMath::Sin(Seconds*2.*PI*9.);
            const FQuat Rotation=DrillRest.GetRotation()*FQuat(FVector::ForwardVector,Roll);
            const FVector Contact=DrillRest.TransformPosition(Tip)+FVector(Feed+.09*Motor*FMath::Sin(Seconds*2.*PI*13.),0.,0.);
            const FVector Origin=Contact-Rotation.RotateVector(Tip*DrillRest.GetScale3D());
            ToolActor.SetActorLocationAndRotation(Origin,Rotation,false,nullptr,ETeleportType::TeleportPhysics);
            if (Running && Feed>1. && ToolActor.GetActorTransform().TransformPosition(Tip).Equals(Contact,.1)) BitEngaged=true;
        }
    };
}
