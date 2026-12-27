// Standalone regression test. Compile with C++17 or later and assertions enabled.
#include "../Source/Pryors/Gameplay/Vehicles/PryorsFlight.h"
#include <cassert>
#include <cstdio>
using namespace PryorsFlight;

static State Route(int Hz)
{
    State Q;
    double Height=0;
    auto Fly=[&](Controls Input,int Seconds,bool Powered=true)
    {
        const int N=(120+Hz-1)/Hz;
        const double Dt=1./(Hz*N);
        for (int I=0;I<Seconds*Hz*N;++I)
        {
            Advance(Q,Input,Powered,Dt);
            Height+=Q.Vz*Dt;
            if (Height<=0) { Height=Q.Vz=0; Q.Grounded=true; }
        }
    };
    Fly({},3);
    assert(Q.Grounded && Q.Rotor==1);
    Fly({1},4);
    assert(Height>24 && !Q.Grounded);
    Fly({},5);
    assert(std::abs(Q.Vz)<.01 && std::hypot(Q.Vx,Q.Vy)==0);
    Fly({0,1},30);
    assert(Q.Vx>41 && Q.Vx<42.1 && Q.Vy==0);
    const double Peak=Q.Vx;
    Fly({0,0,0,1},1);
    assert(Q.Vx>10 && Q.Heading>50 && Q.Heading<65);
    Fly({},10);
    assert(std::hypot(Q.Vx,Q.Vy)<.1);
    Fly({0,0,1},2);
    assert(Q.Vx<0 && Q.Vy>0);
    Fly({-1},9);
    assert(Q.Grounded && Height==0);
    Fly({},5,false);
    assert(Q.Rotor==0 && Q.Grounded);
    std::printf("%d Hz: peak %.3f m/s, yaw %.3f deg, landed\n",Hz,Peak,Q.Heading);
    return Q;
}

static void Contacts(int Hz)
{
    const double Dt=1./(Hz*((120+Hz-1)/Hz));
    State Hard;
    Hard.Grounded=false;
    Hard.Rotor=1;
    Hard.Vz=-6;
    TouchDown(Hard,6);
    assert(Hard.Rebounding && Hard.Vz>1 && !Settled(Hard));
    double Height=0, Peak=0;
    for (double Time=0;Time<1;Time+=Dt)
    {
        Advance(Hard,{},true,Dt);
        Height+=Hard.Vz*Dt;
        Peak=std::max(Peak,Height);
        if (!Hard.Grounded && Height<=0)
        {
            TouchDown(Hard,-Hard.Vz);
            Height=0;
        }
    }
    assert(Peak>.045 && Peak<.06 && Settled(Hard));
    State Soft;
    Soft.Grounded=false;
    Soft.Rotor=1;
    Soft.Vz=-6;
    Height=10;
    for (double Time=0;Time<5 && Height>0;Time+=Dt)
    {
        Advance(Soft,{-1},true,Dt,{},Height);
        Height+=Soft.Vz*Dt;
    }
    const double Sink=-Soft.Vz;
    assert(Height<=0 && Sink>1.8 && Sink<2.4);
    TouchDown(Soft,Sink);
    assert(Soft.Grounded && !Soft.Rebounding && !Settled(Soft));

    State Fast;
    Fast.Grounded=false;
    Fast.Rotor=1;
    Fast.Vz=-6;
    Fast.Vx=20;
    Advance(Fast,{-1,1},true,Dt,{},.01);
    assert(Fast.Vz==-6);
    TouchDown(Fast,-Fast.Vz);
    assert(Fast.Rebounding && Fast.Vx>18 && Fast.Vx<20);
    Advance(Fast,{1},true,Dt);
    assert(!Fast.Grounded && !Fast.Rebounding && Fast.Vz>1);

    State Slide;
    Slide.Vx=Slide.Vy=6;
    TouchDown(Slide,1);
    double Along=0, Across=0;
    for (double Time=0;Time<3;Time+=Dt)
    {
        Advance(Slide,{},true,Dt);
        Along+=Slide.Vx*Dt;
        Across+=Slide.Vy*Dt;
    }
    assert(Settled(Slide) && Slide.Vx==0 && Slide.Vy==0);
    assert(Along>4.7 && Along<5 && Across>2.6 && Across<2.8);
    std::printf("%d Hz: assisted sink %.3f m/s, hard rebound %.3f m, slide %.3f / %.3f m\n",
        Hz,Sink,Peak,Along,Across);
}

static void Damage(int Hz)
{
    const double Dt=1./(Hz*((120+Hz-1)/Hz));
    auto Hover=[]
    {
        State Q;
        Q.Grounded=false;
        Q.Rotor=1;
        return Q;
    };
    // A nudge below walking speed already takes the controls away, then they return.
    State Q=Hover(), Clean=Hover();
    Q.Vx=1.5;
    Strike(Q,-1,0,0,2.4,.6);
    assert(Q.Shock>.5 && Q.Shock<.7 && !Q.MainLost && Q.NoseRate>20 && Q.YawRate>0);
    double Height=0, Lowest=0, Tilt=0;
    for (double Time=0;Time<.4;Time+=Dt) { Advance(Q,{0,0,1},true,Dt); Advance(Clean,{0,0,1},true,Dt); Height+=Q.Vz*Dt; }
    assert(Q.Bank<.6*Clean.Bank && Q.Vz<-.4);
    for (double Time=0;Time<6;Time+=Dt)
    {
        Advance(Q,{},true,Dt);
        Height+=Q.Vz*Dt;
        Lowest=std::min(Lowest,Height);
        Tilt=std::max(Tilt,std::abs(Q.NoseDown));
    }
    assert(Q.Shock==0 && std::abs(Q.Vz)<.05 && std::abs(Q.NoseDown)<1 && Tilt>12 && Tilt<35 && Lowest<-.4 && Lowest>-5);

    // A firm knock throws the airframe over without destroying it.
    State Firmer=Hover();
    Firmer.Vx=5;
    Strike(Firmer,-1,0,0,2.4,.6);
    double Over=0;
    for (double Time=0;Time<3;Time+=Dt) { Advance(Firmer,{1},true,Dt); Over=std::max(Over,std::abs(Firmer.NoseDown)); }
    assert(!Firmer.MainLost && Over>45);

    // Contact while sliding along a wall is not a knock.
    State Rub=Hover();
    Rub.Vx=.4;
    Rub.Vy=12;
    Strike(Rub,-1,0,0,2,0);
    assert(Rub.Shock==0 && Rub.NoseRate==0);

    // Lost blades: full climb does nothing and it falls all the way.
    State Fall=Hover();
    Fall.Vx=8;
    StrikeDisc(Fall,-1,0,0);
    assert(Fall.MainLost && std::abs(Fall.Vx-6.4)<1.e-9);
    double Drop=0;
    for (double Time=0;Time<2-Dt/2;Time+=Dt) { Advance(Fall,{1,1,0,1},true,Dt); Drop-=Fall.Vz*Dt; }
    assert(Drop>18 && Drop<20.5 && Fall.Vz<-17 && Fall.Rotor==0);
    TouchDown(Fall,-Fall.Vz);
    assert(Fall.Down);
    const double Rest=Fall.OnSide ? 95 : 10;
    for (double Time=0;Time<4;Time+=Dt)
    {
        Advance(Fall,{1},true,Dt);
        if (!Fall.Grounded && Fall.Vz<0) TouchDown(Fall,-Fall.Vz);
    }
    assert(Fall.Grounded && std::abs(std::abs(Fall.Bank)-Rest)<.5 && Fall.Vx==0);

    // Without the tail rotor the opposite pedal cannot stop the spin.
    State Spin=Hover();
    BreakTail(Spin);
    for (double Time=0;Time<5;Time+=Dt) Advance(Spin,{0,0,0,-1},true,Dt);
    assert(Spin.YawRate>180 && !Spin.MainLost);

    State Crash=Hover();
    Crash.Vx=15;
    Strike(Crash,-1,0,0,2,0);
    assert(Crash.MainLost);
    State Slam=Hover();
    Slam.Vz=-9;
    TouchDown(Slam,9);
    assert(Slam.MainLost && Slam.Down);
    State Firm=Hover();
    Firm.Vz=-6;
    TouchDown(Firm,6);
    assert(!Firm.MainLost);
    State Tilted=Hover(), Level=Hover();
    Tilted.Bank=-70;
    TouchDown(Tilted,9);
    TouchDown(Level,9);
    assert(Tilted.OnSide && !Level.OnSide);
    for (double Time=0;Time<3;Time+=Dt) Advance(Tilted,{},true,Dt);
    assert(std::abs(Tilted.Bank+95)<.5);
    std::printf("%d Hz: knock 1.5 m/s drops %.2f m and tilts %.1f deg, lost blades fall %.2f m in 2 s, tail loss %.0f deg/s, 5 m/s tilts %.0f deg\n",
        Hz,-Lowest,Tilt,Drop,Spin.YawRate,Over);
}

static void Collisions()
{
    State Q;
    Q.Vx=15;
    Strike(Q,-1,0,0,2,0);
    assert(Q.Vx<-3 && Q.Vx>-3.5 && Q.MainLost);
    const double After=Q.Vx;
    Strike(Q,-1,0,0,2,0);
    assert(Q.Vx==After);
    Q.Vx=2;
    Q.Vy=16;
    Strike(Q,-1,0,0,2,1);
    assert(Q.Vy>15 && Q.Vy<16 && Q.Vx<0 && Q.YawRate>0);
    Q.Vz=8;
    Strike(Q,0,0,-1,0,0);
    assert(Q.Vz<0);
    for (int I=-60;I<=60;++I)
    for (int J=-60;J<=60;++J)
    {
        Q.Vx=I;
        Q.Vy=J;
        Q.Vz=0;
        Strike(Q,.6,.8,0,-5,1);
        assert(Q.Vx*Q.Vx+Q.Vy*Q.Vy<=I*I+J*J+1.e-6);
        assert(.6*Q.Vx+.8*Q.Vy>=-1.e-6);
    }
}

int main()
{
    Keys K;
    K.W=K.D=K.Space=true;
    K.MouseX=.75;
    auto C=Read(K,false);
    assert(C.Forward==1 && C.Right==1 && C.Lift==1 && C.Turn==.75);
    K.FreeLook=true;
    assert(Read(K,false).Turn==0);
    K.Eight=K.Four=true;
    C=Read(K,true);
    assert(C.Lift==1 && C.Turn==1 && C.Forward==1 && C.Right==-1);
    K.Ctrl=K.A=K.S=K.Five=K.Six=true;
    for (bool Classic : {true,false})
    {
        C=Read(K,Classic);
        assert(!C.Lift && !C.Right && !C.Forward && !C.Turn);
    }
    Collisions();
    for (int Hz : {30,60,90,120,144,240})
    {
        assert(std::abs(Route(Hz).Heading-78)<.05);
        Contacts(Hz);
        Damage(Hz);
    }
}
