namespace PryorsPistolContacts
{
    namespace
    {


        struct FFingerTurns
        {
            double Main[5][3];
            double Support[5][3];
        };

        // Small closing-angle corrections in weapon space, fitted against the drawn
        // hand meshes. Rows are thumb, index, middle, ring and pinky, then MCP/PIP/DIP.
        // Main-hand index stays on its trigger target. The support index clears the
        // main middle finger while the remaining support fingers keep the handle wrapped.
        constexpr FFingerTurns Fits[2][4]={
            { // PX9-S
                { // Hush, carry
                    {{0,0,0},{0,0,0},{-4,-3,-1},{-9,-3,-1},{-3,-2,-1}},
                    {{-2,-1,0},{-8,-7,-3},{-2,-2,-1},{0,0,0},{0,0,0}}},
                { // Hush, aim
                    {{0,0,0},{0,0,0},{-8,-7,-3},{-9,-7,-3},{-5,-4,-2}},
                    {{-4,-2,-1},{-14,-12,-6},{-4,-3,-1},{-1,0,0},{0,0,0}}},
                { // Raven, carry
                    {{0,0,0},{0,0,0},{-3,-2,-1},{-3,-2,-1},{-2,-1,0}},
                    {{-2,-1,0},{-6,-5,-2},{-2,-1,0},{0,0,0},{0,0,0}}},
                { // Raven, aim
                    {{0,0,0},{0,0,0},{-6,-5,-2},{-6,-4,-2},{-3,-2,-1}},
                    {{-4,-2,-1},{-11,-9,-4},{-3,-2,-1},{-1,0,0},{0,0,0}}}
            },
            { // Desert Hawk
                { // Hush, carry
                    {{-1,0,0},{0,0,0},{-4,-3,-1},{-9,-3,-1},{-3,-2,-1}},
                    {{-3,-2,-1},{-8,-7,-3},{-2,-1,0},{0,0,0},{0,0,0}}},
                { // Hush, aim
                    {{-2,-1,0},{0,0,0},{-9,-9,-6},{-10,-8,-3},{-5,-4,-2}},
                    {{-6,-3,-1},{-15,-14,-9},{-4,-3,-1},{-1,0,0},{0,0,0}}},
                { // Raven, carry
                    {{-1,0,0},{0,0,0},{-3,-2,-1},{-4,-3,-1},{-2,-1,0}},
                    {{-3,-2,-1},{-7,-6,-2},{-2,-1,0},{0,0,0},{0,0,0}}},
                { // Raven, aim
                    {{-3,-1,0},{0,0,0},{-7,-5,-2},{-8,-6,-2},{-4,-3,-1}},
                    {{-7,-4,-1},{-13,-10,-4},{-3,-2,-1},{-1,0,0},{0,0,0}}}
            }
        };

        constexpr const TCHAR* Digits[5]={TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};

        void TurnFinger(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FVector& Axis,
            const TCHAR* Digit,int32 Joint,bool bRight,double Degrees)
        {
            if (FMath::Abs(Degrees)<.001) return;
            const int32 Root=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_%02d_%s"),Digit,Joint,bRight ? TEXT("r") : TEXT("l")));
            if (Pose.IsValidIndex(Root))
                TurnBranch(Pose,Ref,Root,FQuat(Axis,FMath::DegreesToRadians(Degrees)));
        }
    }

    inline void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Aim,bool bRight,bool bRaven,double Weight=1.)
    {
        if ((Design!=1 && Design!=8) || Weight<=0.) return;
        const int32 Model=Design==1 ? 0 : 1;
        const int32 Body=bRaven ? 1 : 0;
        const double A=FMath::Clamp(Aim,0.,1.);
        const double Sign=bRight ? 1. : -1.;
        const FVector Axis=Weapon.TransformVectorNoScale(FVector(0.,0.,1.));
        const auto& Carry=Fits[Model][Body*2];
        const auto& Raised=Fits[Model][Body*2+1];
        for (int32 Digit=0;Digit<5;++Digit)
            for (int32 Joint=1;Joint<=3;++Joint)
            {
                const double Main=FMath::Lerp(Carry.Main[Digit][Joint-1],Raised.Main[Digit][Joint-1],A)*Sign*Weight;
                const double Support=FMath::Lerp(Carry.Support[Digit][Joint-1],Raised.Support[Digit][Joint-1],A)*Sign*Weight;
                TurnFinger(Pose,Ref,Axis,Digits[Digit],Joint,bRight,Digit>=2 ? -Main : Main);
                TurnFinger(Pose,Ref,Axis,Digits[Digit],Joint,!bRight,Support*A);
            }
    }
}
