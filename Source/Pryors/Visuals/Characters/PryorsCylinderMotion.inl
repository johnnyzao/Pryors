#pragma once

// The approved reload of the R-38, as plain motion: no component, clock or bone name of the engine.
// Component space: centimetres, X the character's left, Y forward, Z up. Weapon: X forward, Y right, Z up from the palm.
// It starts from the finished pose of the frame and gives it back exactly at 0 and at 1. Written over the pose on screen,
// so a step, an aim or a crouch under it goes on.
namespace PryorsCylinderMotion
{
    using namespace PryorsCylinderHands;

    constexpr double HingeY=-.45, HingeZ=2.35, AxisZ=5.603, Rear=4.838, Chamber=1.5, Long=3.7, OpenBy=85.;
    // Shares of the reload. The rounds count when the cylinder shuts.
    constexpr double Shut=.73, Pick=.24, Meet=.45, Seat=.54, Clear=.615, EmptyFrom=.2, EmptyTo=.33;

    inline FQuat Axis(const FVector& A,double Degrees) { return FQuat(A,FMath::DegreesToRadians(Degrees)); }
    inline double Ease(double A,double B,double X)
    {
        X=FMath::Clamp((X-A)/(B-A),0.,1.);
        return X*X*X*(X*(6.*X-15.)+10.);
    }
    inline double Bump(double A,double B,double C,double D,double X) { return Ease(A,B,X)*(1.-Ease(C,D,X)); }
    // 0 at both ends and 1 in the middle.
    inline double Arc(double K) { return 4.*K*(1.-K); }
    inline double Mix(double A,double B,double K) { return A+(B-A)*K; }
    inline FVector Mix(const FVector& A,const FVector& B,double K) { return A+(B-A)*K; }
    inline FQuat Turned(const FQuat& A,const FQuat& B,double K) { return FQuat::Slerp(A,B,K).GetNormalized(); }
    inline FQuat Read(const double (&Q)[4]) { return FQuat(Q[0],Q[1],Q[2],Q[3]).GetNormalized(); }

    struct FPlace
    {
        FVector P=FVector::ZeroVector;
        FQuat Q=FQuat::Identity;
        FPlace operator*(const FPlace& In) const { return {P+Q.RotateVector(In.P),(Q*In.Q).GetNormalized()}; }
        FVector Point(const FVector& In) const { return P+Q.RotateVector(In); }
        FPlace Inverse() const { const FQuat I=Q.Inverse(); return {I.RotateVector(P*-1.),I}; }
    };

    // Muzzle up, in degrees: up to drop the cases, slightly down to take the rounds, and home with the cylinder.
    inline double Tip(double U)
    {
        constexpr double Key[][2]={{0,0},{.06,0},{.2,46},{.29,48},{.42,-1},{.5,-6},{.58,-7},{.65,-3},{.72,-4},{.78,0},{1,0}};
        constexpr int32 Num=11;
        if (U<=0. || U>=1.) return 0.;
        int32 I=0;
        while (I<Num-2 && U>=Key[I+1][0]) ++I;
        const auto Slope=[&](int32 K)
        {
            if (K==0 || K==Num-1) return 0.;
            const double A=Key[K][0]-Key[K-1][0], B=Key[K+1][0]-Key[K][0];
            const double D0=(Key[K][1]-Key[K-1][1])/A, D1=(Key[K+1][1]-Key[K][1])/B;
            return D0*D1<=0. ? 0. : (D0>0. ? 1. : -1.)*FMath::Min(FMath::Abs((D0*B+D1*A)/(A+B)),2.2*FMath::Min(FMath::Abs(D0),FMath::Abs(D1)));
        };
        const double H=Key[I+1][0]-Key[I][0], T=FMath::Clamp((U-Key[I][0])/H,0.,1.), T3=T*T*T, T4=T3*T, T5=T4*T;
        return (1.-10.*T3+15.*T4-6.*T5)*Key[I][1]+(T-6.*T3+8.*T4-3.*T5)*H*Slope(I)+
            (10.*T3-15.*T4+6.*T5)*Key[I+1][1]+(-4.*T3+7.*T4-3.*T5)*H*Slope(I+1);
    }
    // How far out the cylinder is, in degrees.
    inline double Opening(double U)
    {
        return U>=Shut ? 0. : OpenBy*(Ease(.05,.17,U)-FMath::Pow(Ease(.645,Shut+.001,U),1.15));
    }
    // The cylinder against its closed place in the weapon.
    inline FPlace Swing(double Degrees)
    {
        const FQuat Q=Axis(FVector(1,0,0),Degrees);
        const FVector Hinge(0,HingeY,HingeZ);
        return {Hinge-Q.RotateVector(Hinge),Q};
    }
    // The six rounds against the open cylinder, on the way in.
    inline FPlace Rounds(double U)
    {
        const double Back=U<Seat ? 1.-Ease(Meet,Seat,U) : 0.;
        return {FVector(Rear-.12-(Long+.5)*Back,0,AxisZ),FQuat::Identity};
    }
    // Where each case leaves the cylinder: seconds of the share it lets go.
    inline double Leaves(int32 Case) { return EmptyFrom+(EmptyTo-EmptyFrom)*.12*((Case*7)%6)/5.; }
    inline FVector CaseAt(int32 Case)
    {
        const double A=FMath::DegreesToRadians(Case*60.+30.);
        return FVector(Rear-.1,FMath::Cos(A)*Chamber,AxisZ+FMath::Sin(A)*Chamber);
    }

    // Work place of the weapon from the middle of the shoulders, muzzle up, muzzle outside, roll, the firing elbow and the turn
    // of the loading hand about the rounds.
    struct FWork { double Side,Ahead,Up,Pitch,Yaw,Roll,Out,Load; };
    constexpr FWork Works[2]={{12,41,-6.4,11,7,12,6,5},{13,42,-8.5,16,-11,-58,6,-118}};

    inline FPlace Weapon(const FPlace& Live,const FVector& Middle,bool bLeft,double Low,double U,double& Work)
    {
        const FWork& W=Works[bLeft];
        Work=Ease(0.,.2,U)*(1.-Ease(.75,1.,U));
        const double Up=Tip(U), Snap=U>Shut ? FMath::Exp(-(U-Shut)*26.)*FMath::Sin(FMath::Min(1.,(U-Shut)*45.)*UE_DOUBLE_PI) : 0.;
        const FQuat Q=Axis(FVector(0,0,1),W.Yaw+90.)*Axis(FVector(0,1,0),-(W.Pitch+Up))*Axis(FVector(1,0,0),W.Roll-3.*Snap);
        const FVector P=Middle+FVector((bLeft ? 1. : -1.)*W.Side,W.Ahead-2.*Low,W.Up+3.*Low)+
            FVector(0,-.08*FMath::Max(0.,Up),-.05*Up-.9*Ease(.645,Shut,U)*(1.-Ease(Shut,Shut+.09,U)));
        const double Over=Arc(Work);
        return {Mix(Live.P,P,Work)+FVector(0,5.*Over,-Over),Turned(Live.Q,Q,Work)};
    }

    // The skeleton, by index. Side 0 is the left arm and 1 the right one.
    struct FBones
    {
        int32 Pelvis=-1, Spine[3]={-1,-1,-1}, Neck[2]={-1,-1}, Head=-1;
        int32 Upper[2]={-1,-1}, Lower[2]={-1,-1}, Hand[2]={-1,-1}, Finger[2][Joints];
        FQuat PelvisRest=FQuat::Identity;
        // The turn of the hand on the forearm at rest, about the forearm, in degrees.
        double Rest[2]={0,0};
        TArray<int32> Parent;
    };
    struct FBody
    {
        const FBones& B;
        TArray<FVector> P;
        TArray<FQuat> Q;
        // A bone and everything on it, to a new place.
        void Put(int32 Root,const FQuat& To,const FVector& At)
        {
            const FQuat By=(To*Q[Root].Inverse()).GetNormalized();
            const FVector From=P[Root];
            TArray<bool,TInlineAllocator<160>> On;
            On.Init(false,P.Num());
            for (int32 I=Root;I<P.Num();++I)
            {
                On[I]=I==Root || (B.Parent[I]>=0 && On[B.Parent[I]]);
                if (!On[I]) continue;
                P[I]=At+By.RotateVector(P[I]-From);
                Q[I]=(By*Q[I]).GetNormalized();
            }
        }
        void Turn(int32 Root,const FQuat& By) { Put(Root,(By*Q[Root]).GetNormalized(),P[Root]); }
        FQuat Local(int32 I) const { return (Q[B.Parent[I]].Inverse()*Q[I]).GetNormalized(); }
    };

    struct FWrist { double Twist=0,Flex=0,Dev=0; };
    inline FWrist Split(FQuat R,double Rest)
    {
        if (R.W<0.) R=FQuat(-R.X,-R.Y,-R.Z,-R.W);
        const double L=FMath::Sqrt(R.X*R.X+R.W*R.W), S=L>0. ? 1./L : 1.;
        const FQuat Twist(R.X*S,0,0,R.W*S);
        FQuat Bend=R*Twist.Inverse();
        if (Bend.W<0.) Bend=FQuat(-Bend.X,-Bend.Y,-Bend.Z,-Bend.W);
        const double H=FMath::Acos(FMath::Clamp(Bend.W,-1.,1.)), K=H<1e-5 ? 2. : 2.*H/FMath::Sin(H);
        return {FMath::UnwindDegrees(FMath::RadiansToDegrees(2.*FMath::Atan2(Twist.X,Twist.W))-Rest),
            FMath::RadiansToDegrees(-Bend.Z*K),FMath::RadiansToDegrees(Bend.Y*K)};
    }
    inline FQuat Join(const FWrist& W,double Rest)
    {
        const double A=FMath::Sqrt(W.Flex*W.Flex+W.Dev*W.Dev);
        return ((A<1e-5 ? FQuat::Identity : Axis(FVector(0,W.Dev/A,-W.Flex/A),A))*Axis(FVector(1,0,0),W.Twist+Rest)).GetNormalized();
    }

    // One arm, read from the finished pose of the frame.
    struct FArm
    {
        int32 S=0;
        FPlace Hand;
        // Where the elbow points about the line from the shoulder to the hand.
        FVector Elbow;
        FVector Shoulder;
        // The roll the pose already gives each bone about itself, against the plain one of this solve.
        FQuat UpperRoll, LowerRoll;
        FWrist Wrist;
        double UpperLong=0, LowerLong=0, Stretch=0;
        FQuat Fingers[Joints];
    };
    // The frame of a bone along V with its hinge on N. The right arm's bones run backwards.
    inline FQuat Face(const FVector& V,const FVector& N,int32 S)
    {
        const FVector X=S ? V*-1. : V, Z=(N-X*(X|N)).GetSafeNormal();
        return FRotationMatrix::MakeFromXZ(X,Z).ToQuat();
    }
    inline FArm ReadArm(const FBody& Body,int32 S)
    {
        const FBones& B=Body.B;
        FArm A;
        A.S=S;
        A.Hand={Body.P[B.Hand[S]],Body.Q[B.Hand[S]]};
        A.Shoulder=Body.P[B.Upper[S]];
        const FVector Bend=Body.P[B.Lower[S]], Line=(A.Hand.P-A.Shoulder).GetSafeNormal(), Out=Bend-A.Shoulder;
        A.Elbow=(Out-Line*(Line|Out)).GetSafeNormal();
        A.UpperLong=Out.Size();
        A.LowerLong=(A.Hand.P-Bend).Size();
        A.Stretch=(A.Hand.P-A.Shoulder).Size();
        const FVector U=Out.GetSafeNormal(), V=(A.Hand.P-Bend).GetSafeNormal(), N=(U^V).GetSafeNormal();
        A.UpperRoll=(Face(U,N,S).Inverse()*Body.Q[B.Upper[S]]).GetNormalized();
        const FQuat Lower=Face(V,N,S);
        A.LowerRoll=(Lower.Inverse()*Body.Q[B.Lower[S]]).GetNormalized();
        A.Wrist=Split((Lower.Inverse()*A.Hand.Q).GetNormalized(),B.Rest[S]);
        for (int32 I=0;I<Joints;++I) A.Fingers[I]=Body.Local(B.Finger[S][I]);
        return A;
    }

    // The elbow is told as degrees from straight down towards the outside.
    inline void Down(const FVector& Shoulder,const FVector& Goal,int32 S,FVector& Under,FVector& Out)
    {
        const FVector Line=(Goal-Shoulder).GetSafeNormal();
        const auto Flat=[&Line](const FVector& V){ return (V-Line*(Line|V)).GetSafeNormal(); };
        Under=Flat(FVector(0,-.3,-1));
        Out=Flat(FVector(S ? -1. : 1.,-.2,0));
    }
    inline FVector Pole(const FVector& Shoulder,const FVector& Goal,int32 S,double Degrees)
    {
        FVector Under,Out;
        Down(Shoulder,Goal,S,Under,Out);
        const double A=FMath::DegreesToRadians(Degrees);
        return (Under*FMath::Cos(A)+Out*FMath::Sin(A)).GetSafeNormal();
    }
    inline double PoleAngle(const FVector& Shoulder,const FVector& Goal,int32 S,const FVector& Elbow)
    {
        FVector Under,Out;
        Down(Shoulder,Goal,S,Under,Out);
        const FVector Line=(Goal-Shoulder).GetSafeNormal(), E=(Elbow-Line*(Line|Elbow)).GetSafeNormal();
        const double C=Under|Out, D=FMath::Max(1e-6,1.-C*C), X=E|Under, Y=E|Out;
        double A=FMath::RadiansToDegrees(FMath::Atan2((Y-C*X)/D,(X-C*Y)/D));
        // Behind the back is further round, never the short way across the chest.
        if (A<-105.) A+=360.;
        return A;
    }

    struct FSolved { FVector Elbow,Wrist; FQuat Upper,Lower; FWrist Ask; double Miss=0; };
    // Two bones to Goal. Held: how much of the roll of the live pose is still on the arm.
    inline FSolved Solve(const FBody& Body,const FArm& Arm,const FVector& Goal,const FVector& Way,const FQuat* Hand,double Held)
    {
        const double A=Arm.UpperLong, B=Arm.LowerLong;
        const FVector O=Body.P[Body.B.Upper[Arm.S]], G=Goal-O;
        const double Least=FMath::Min(Arm.Stretch,FMath::Sqrt(A*A+B*B+2.*A*B*FMath::Cos(FMath::DegreesToRadians(143.))));
        const double D=FMath::Clamp(G.Size(),Least,FMath::Max(Arm.Stretch,(A+B)*.995));
        const FVector Line=G.GetSafeNormal(), P=(Way-Line*(Line|Way)).GetSafeNormal();
        const double Along=(A*A-B*B+D*D)/(2.*D);
        FSolved Out;
        Out.Elbow=O+Line*Along+P*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
        Out.Wrist=O+Line*D;
        const FVector U=(Out.Elbow-O).GetSafeNormal(), V=(Out.Wrist-Out.Elbow).GetSafeNormal(), N=(U^V).GetSafeNormal();
        const FQuat Lower=Face(V,N,Arm.S);
        Out.Upper=(Face(U,N,Arm.S)*Turned(FQuat::Identity,Arm.UpperRoll,Held)).GetNormalized();
        Out.Lower=(Lower*Turned(FQuat::Identity,Arm.LowerRoll,Held)).GetNormalized();
        if (Hand) Out.Ask=Split((Lower.Inverse()**Hand).GetNormalized(),Body.B.Rest[Arm.S]);
        Out.Miss=(Goal-Out.Wrist).Size();
        return Out;
    }
    struct FGoal { FVector P=FVector::ZeroVector; FWrist W; };
    // Every joint stays in its range, or in the one the pose already used.
    inline double Reach(FBody& Body,const FArm& Arm,const FGoal& Goal,double Out,double Held)
    {
        const int32 S=Arm.S;
        const FBones& B=Body.B;
        const FSolved K=Solve(Body,Arm,Goal.P,Pole(Body.P[B.Upper[S]],Goal.P,S,Out),nullptr,Held);
        const auto Keep=[](double X,double Low,double High,double Now){ return FMath::Clamp(X,FMath::Min(Low,Now),FMath::Max(High,Now)); };
        const FWrist W{Keep(Goal.W.Twist,-93.,93.,Arm.Wrist.Twist),Keep(Goal.W.Flex,-68.,73.,Arm.Wrist.Flex),Keep(Goal.W.Dev,-24.,24.,Arm.Wrist.Dev)};
        const FVector V=(K.Wrist-K.Elbow).GetSafeNormal(), U=(K.Elbow-Body.P[B.Upper[S]]).GetSafeNormal();
        const FQuat Hand=Face(V,(U^V).GetSafeNormal(),S)*Join(W,B.Rest[S]);
        Body.Put(B.Upper[S],K.Upper,Body.P[B.Upper[S]]);
        Body.Put(B.Lower[S],K.Lower,K.Elbow);
        Body.Put(B.Hand[S],Hand.GetNormalized(),K.Wrist);
        return K.Miss;
    }
    inline FWrist Ask(const FBody& Body,const FArm& Arm,const FPlace& Hand,double Out,double Held)
    {
        return Solve(Body,Arm,Hand.P,Pole(Body.P[Body.B.Upper[Arm.S]],Hand.P,Arm.S,Out),&Hand.Q,Held).Ask;
    }
    // Between two holds the wrist turns in the space of the forearm, so it never goes the long way round.
    inline FWrist Between(const FWrist& A,const FWrist& B,double K) { return {Mix(A.Twist,B.Twist,K),Mix(A.Flex,B.Flex,K),Mix(A.Dev,B.Dev,K)}; }

    // A drawn hand by its fingers and its palm.
    inline FQuat Palm(const FVector& Fingers,const FVector& Out,int32 S)
    {
        const FVector F=Fingers.GetSafeNormal(), N=(Out-F*(F|Out)).GetSafeNormal();
        return FRotationMatrix::MakeFromXY(S ? F*-1. : F,S ? N : N*-1.).ToQuat();
    }

    struct FAsk
    {
        double U=0;
        // How far the live pose is raised to the sights and how far it crouches, 0..1.
        double Aim=0, Low=0;
        bool bLeft=false, bRaven=false;
    };
    struct FShown
    {
        FPlace Weapon, Cylinder, Rounds;
        double Degrees=0;
        bool bRounds=false;
        // What the arms could not reach, in centimetres.
        double Miss[2]={0,0};
    };

    inline FShown Pose(FBody& Body,const FPlace& Live,const FAsk& In)
    {
        const FBones& B=Body.B;
        const double U=FMath::Clamp(In.U,0.,1.), Aim=In.Aim, Low=In.Low, Up=1.-Aim;
        const bool bLeft=In.bLeft;
        const int32 Fire=bLeft ? 0 : 1, Free=1-Fire;
        const double Side=bLeft ? -1. : 1.;
        const FArm Firing=ReadArm(Body,Fire), Loading=ReadArm(Body,Free);
        const FPlace Grip=Live.Inverse()*Firing.Hand, Fore=Live.Inverse()*Loading.Hand;
        const FVector Middle=(Firing.Shoulder+Loading.Shoulder)*.5;
        FShown Out;
        double Work=0;
        const FPlace G=Out.Weapon=Weapon(Live,Middle,bLeft,Low,U,Work);
        Out.Degrees=Opening(U);
        const FPlace C=Out.Cylinder=G*Swing(Out.Degrees);

        // The chest settles over the work and the eyes go to the cylinder.
        constexpr double Lean[3]={.3,.35,.35};
        for (int32 I=0;I<3;++I)
            Body.Turn(B.Spine[I],Axis(FVector(0,0,1),Side*-4.*Work*Lean[I])*Axis(FVector(1,0,0),-5.*Work*Lean[I]));
        {
            const double Look=Bump(.03,.24,.66,.95,U);
            const FVector D=(C.Point(FVector(Rear,0,AxisZ))-(Body.P[B.Head]+FVector(0,8,6))).GetSafeNormal();
            const double Pitch=FMath::RadiansToDegrees(FMath::Atan2(D.Z,FMath::Sqrt(D.X*D.X+D.Y*D.Y)));
            const double Yaw=FMath::RadiansToDegrees(FMath::Atan2(-D.X,D.Y));
            const FQuat Q=Axis(FVector(0,0,1),FMath::Clamp(Yaw,-30.,30.)*.62*Look)*Axis(FVector(1,0,0),FMath::Clamp(Pitch+4.,-42.,10.)*.62*Look);
            Body.Turn(B.Neck[0],Turned(FQuat::Identity,Q,.3));
            Body.Turn(B.Neck[1],Turned(FQuat::Identity,Q,.35));
            Body.Turn(B.Head,Turned(FQuat::Identity,Q,.35));
        }

        // The firing hand never leaves the grip.
        {
            const FPlace Goal=G*Grip;
            const FVector Shoulder=Body.P[B.Upper[Fire]];
            const double Now=PoleAngle(Shoulder,Goal.P,Fire,Firing.Elbow), Way=Mix(Now,Works[bLeft].Out,Work), Held=1.-Work;
            Out.Miss[Fire]=Reach(Body,Firing,{Goal.P,Ask(Body,Firing,Goal,Way,Held)},Way,Held);
            const double Lift=Bump(0.,.09,.80,.94,U);
            // Index and thumb are the last seven.
            for (int32 I=12;I<Joints;++I)
            {
                const int32 Bone=B.Finger[Fire][I];
                Body.Put(Bone,Body.Q[B.Parent[Bone]]*Turned(Firing.Fingers[I],Read(PryorsCylinderHands::OffDrum[In.bRaven][bLeft][I]),Lift),Body.P[Bone]);
            }
        }

        // The other hand: pouch, rounds, push, and back to where the pose has it.
        const FLoad& Fit=Load[In.bRaven][bLeft];
        const FQuat Wrist=Read(Fit.Wrist);
        const FVector Shoulder=Body.P[B.Upper[Free]], Drift=Shoulder-Loading.Shoulder;
        const FPlace Rest=[&]
        {
            const FPlace OnGun=G*Fore, OnBody{Loading.Hand.P+Drift,Loading.Hand.Q};
            return FPlace{Mix(OnBody.P,OnGun.P,Aim),Turned(OnBody.Q,OnGun.Q,Aim)};
        }();
        const double Now=PoleAngle(Shoulder,Rest.P,Free,Loading.Elbow), Outside=bLeft ? 40. : 34.;
        const double Held=1.-Ease(0.,Pick,U)*(1.-Ease(Clear,.985,U));
        // Coming off the grip, the hand first opens to its own side.
        const auto Off=[&](double K){ return G.Q.RotateVector(FVector(2.5,bLeft ? 11. : -7.,bLeft ? -4. : -3.5)*(K*Aim)); };
        const FQuat Hips=Turned(FQuat::Identity,(Body.Q[B.Pelvis]*B.PelvisRest.Inverse()).GetNormalized(),.9);
        const FPlace Pouch{Body.P[B.Pelvis]+Hips.RotateVector(FVector(Side*Mix(21.,28.,Low),Mix(17.,20.,Low),Mix(7.,24.,Low))),
            (Hips*Palm(FVector(-.3*Side,.55,-.75),FVector(-.75*Side,-.6,-.1),Free)*Wrist).GetNormalized()};
        const FPlace Around{FVector::ZeroVector,Axis(FVector(1,0,0),Works[bLeft].Load)};
        const FPlace OnRounds=Around*FPlace{FVector(Fit.At[0],Fit.At[1],Fit.At[2]),Read(Fit.Turn)};
        const FPlace Open=U>Seat ? G*Swing(OpenBy) : C;
        const FVector Along=G.Q.RotateVector(FVector(1,0,0));
        FPlace Push=Open*Rounds(FMath::Min(U,Seat))*OnRounds;
        // The fingers slip back to the rims and finish the push from behind.
        Push.P-=Along*(2.7*Ease(Meet+.35*(Seat-Meet),Seat,U));

        FGoal Goal;
        double Way=0, Shape=1;
        const auto Travel=[&](const FPlace& From,double A,const FPlace& To,double Z,double K)
        {
            Goal.W=Between(Ask(Body,Loading,From,A,Held),Ask(Body,Loading,To,Z,Held),K);
        };
        if (U<=Pick)
        {
            const double K=Ease(Mix(.01,.045,Aim),Pick,U), Loose=Ease(.005,.09,U);
            Travel(Rest,Now,Pouch,30.,K);
            Goal.P=Mix(Rest.P,Pouch.P,K)+FVector(Side*Mix(Mix(7.,13.,Low),3.,Aim),Mix(2.,-2.,Low)*Up,0)*Arc(K)+Off(Loose*(1.-K));
            Shape=Ease(0.,.06,U);
            Way=Mix(Now,30.,K);
        }
        else if (U<Meet)
        {
            const double K=Ease(Pick,Meet,U);
            const FPlace Far{Push.P-Along*(3.*(1.-K)),Push.Q};
            Travel(Pouch,30.,Far,Outside,Ease(0.,.9,K));
            Goal.P=Mix(Pouch.P,Far.P,K)+(bLeft ? FVector(Side*5.,6.,5.) : FVector(Side*4.,4.,0.))*Arc(K);
            Way=Mix(30.,Outside,K);
        }
        else if (U<=Seat)
        {
            Goal={Push.P,Ask(Body,Loading,Push,Outside,Held)};
            Way=Outside;
        }
        else
        {
            // Back along the weapon first, then out to its own side.
            const double Exit=Ease(Seat+.005,Clear+.03,U), K=Ease(Clear-.03,Mix(.985,.95,Aim),U), Loose=1.-Ease(.88,.995,U);
            const FPlace Aside{Push.P-Along*(5.*Exit)+FVector(Side*(bLeft ? 10. : 7.),0,bLeft ? 1. : -3.)*Exit,Push.Q};
            Travel(Aside,Outside,Rest,Now,K);
            const double Knee=Low*Up;
            Goal.P=Mix(Aside.P,Rest.P,K)+FVector(Side*(bLeft ? 8. : 4.),bLeft ? -1. : 2.,0)*(Arc(K)*(1.-Knee))+
                FVector(Side*16.,-7.,0)*(6.75*K*K*(1.-K)*Knee)+Off(Loose*K);
            Shape=1.-Ease(Mix(Clear,.93,Aim),Mix(.93,1.,Aim),U);
            Way=Mix(Outside,Now,K);
        }
        Out.Miss[Free]=Reach(Body,Loading,Goal,Way,Held);
        {
            const double Loose=Bump(Seat+.03,Clear,Clear+.1,1.,U);
            const double Straight=Aim*FMath::Max(U<Pick ? 1.-Ease(.09,Pick,U) : 0.,Ease(.8,.9,U));
            for (int32 I=0;I<Joints;++I)
            {
                const FQuat Hold=Turned(Turned(Read(Fit.Closed[I]),Read(Fit.Loose[I]),Loose),Read(Fit.Straight[I]),Straight);
                const int32 Bone=B.Finger[Free][I];
                Body.Put(Bone,Body.Q[B.Parent[Bone]]*Turned(Loading.Fingers[I],Hold,Shape),Body.P[Bone]);
            }
        }
        Out.bRounds=U>=Pick;
        if (U>=Seat) Out.Rounds=C*Rounds(Seat);
        else if (U>=Meet) Out.Rounds=Open*Rounds(U);
        else if (U>=Pick) Out.Rounds=FPlace{Body.P[B.Hand[Free]],Body.Q[B.Hand[Free]]}*OnRounds.Inverse();
        return Out;
    }
}
