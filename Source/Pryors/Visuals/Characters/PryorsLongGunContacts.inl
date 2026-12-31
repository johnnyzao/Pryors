#pragma once

namespace PryorsLongGunContacts
{
    // Proximal joint turns in the weapon frame. Mirror yaw, keep pitch.
    inline void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Aim,bool bRight,bool bRaven,double Weight)
    {
        const double Carry=Weight*(1.-Aim);
        const auto Fit=[&](const TCHAR* Digit,double Yaw,double Pitch,double Share,bool bMeta=false)
        {
            if (Share<.001 || (Yaw==0. && Pitch==0.)) return;
            const int32 Bone=Ref.FindBoneIndex(*(FString(Digit)+(bMeta ? TEXT("_metacarpal") : TEXT("_01"))+(bRight ? TEXT("_r") : TEXT("_l"))));
            if (!Pose.IsValidIndex(Bone)) return;
            const FQuat Turn=FQuat(Weapon.GetUnitAxis(EAxis::Z),FMath::DegreesToRadians(Yaw*Share*(bRight ? 1. : -1.)))*
                FQuat(Weapon.GetUnitAxis(EAxis::Y),FMath::DegreesToRadians(Pitch*Share));
            TurnBranch(Pose,Ref,Bone,Turn);
        };
        switch (Design)
        {
        case 0: // MK4-A
            Fit(TEXT("thumb"),bRaven ? -6. : -12.,bRaven ? -6. : 0.,Carry);
            Fit(TEXT("middle"),bRaven ? 12. : 24.,bRaven ? -3. : 0.,Carry);
            Fit(TEXT("ring"),bRaven ? 9. : 18.,bRaven ? 0. : 6.,Carry);
            break;
        case 2: // R-880, under the taper of the stock
            Fit(TEXT("pinky"),bRaven ? -3. : -8.,0.,Weight*Aim);
            break;
        case 3: // AWX, the wide stock also needs a palm offset in carry
            Fit(TEXT("middle"),bRaven ? -3. : -9.,0.,Weight*Aim);
            break;
        case 4: // KA-47
            Fit(TEXT("thumb"),bRaven ? -9. : -12.,bRaven ? -3. : 0.,Carry);
            Fit(TEXT("middle"),bRaven ? 3. : 15.,0.,Carry);
            Fit(TEXT("ring"),bRaven ? 3. : 12.,bRaven ? 0. : 3.,Carry);
            break;
        case 5: // MX7
            Fit(TEXT("thumb"),-6.,0.,Carry);
            Fit(TEXT("middle"),bRaven ? 6. : 12.,bRaven ? -9. : -3.,Carry);
            Fit(TEXT("ring"),bRaven ? 21. : 24.,bRaven ? -6. : 3.,Carry);
            Fit(TEXT("ring"),bRaven ? -10. : 10.,0.,Carry,true);
            break;
        case 6: // GR-12
            Fit(TEXT("thumb"),bRaven ? -3. : -6.,bRaven ? 0. : -3.,Carry);
            Fit(TEXT("index"),bRaven ? 3. : 9.,0.,Carry);
            if (bRaven) Fit(TEXT("ring"),-6.,-6.,Carry);
            break;
        case 7: // VX-9
            Fit(TEXT("thumb"),bRaven ? -6. : -9.,bRaven ? -3. : 0.,Carry);
            if (!bRaven) Fit(TEXT("ring"),6.,0.,Carry);
            break;
        }
    }
}
