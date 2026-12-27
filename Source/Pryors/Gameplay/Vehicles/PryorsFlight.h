#pragma once
#include <cmath>
#include <algorithm>

namespace PryorsFlight
{
    // Metres, seconds and degrees. Positive cyclic means nose down or right bank.
    struct Controls { double Lift{}, Forward{}, Right{}, Turn{}; };
    struct Keys
    {
        bool W{}, S{}, A{}, D{}, Space{}, Ctrl{}, Eight{}, Five{}, Four{}, Six{}, FreeLook{};
        double MouseX{}, MouseY{}; // Normalised mouse rates, Y positive upwards.
    };

    inline double Axis(double V) { return std::clamp(V,-1.,1.); }
    inline Controls Read(const Keys& K, bool Classic)
    {
        const double X=K.FreeLook ? 0 : Axis(K.MouseX);
        const double Y=K.FreeLook ? 0 : Axis(K.MouseY);
        if (Classic)
            return {double(K.W-K.S), Axis(K.Eight-K.Five+Y), Axis(K.Six-K.Four+X), double(K.D-K.A)};
        return {double(K.Space-K.Ctrl), double(K.W-K.S), double(K.D-K.A), X};
    }

    struct Tune
    {
        double SpinUp=2.2, SpinDown=4.5;
        double Tilt=29, TiltResponse=4.2, TurnRate=78, TurnResponse=3.7;
        double Climb=8, Sink=6, VerticalResponse=1.6;
        double TopSpeed=42, CoastDrag=.62;
    };

    struct State
    {
        double Vx{}, Vy{}, Vz{}, Heading{}, NoseDown{}, Bank{}, YawRate{}, Rotor{};
        bool Grounded=true;
        bool Rebounding=false;
        double SupportedTime{}, Compression{}, CompressionRate{};
        // Shock is the share of control a knock has taken away, 0..1. Lost
        // blades never come back. Down marks a wreck that has reached ground.
        double Shock{}, NoseRate{}, BankRate{};
        bool MainLost=false, TailLost=false, Down=false, OnSide=false;
    };

    inline bool Settled(const State& Q)
    {
        return Q.Grounded && Q.SupportedTime>=.25 && std::hypot(Q.Vx,Q.Vy)<.35 && std::abs(Q.YawRate)<5;
    }

    constexpr double WreckSpeed=9.;   // m/s into a solid surface
    constexpr double WreckSink=8.5;   // m/s onto the skids

    inline void BreakTail(State& Q)
    {
        Q.TailLost=true;
        Q.Shock=1;
    }

    // The main blades are gone: no lift, no control, and the unbalanced hub
    // throws the light airframe into a tumble.
    inline void BreakMain(State& Q,double Side=1)
    {
        if (Q.MainLost) return;
        Q.MainLost=true;
        Q.Rebounding=false;
        Q.Shock=1;
        const double Violence=.25+.75*Q.Rotor;
        Q.NoseRate+=38*Violence;
        Q.BankRate+=(Side<0 ? -95 : 95)*Violence;
        Q.YawRate+=(Side<0 ? -70 : 70)*Violence;
    }

    inline void Land(State& Q)
    {
        if (!Q.MainLost || Q.Down) return;
        Q.Down=true;
        Q.NoseRate=Q.BankRate=0;
        Q.NoseDown=std::remainder(Q.NoseDown,360.);
        Q.Bank=std::remainder(Q.Bank,360.);
        // A steep fall leaves it lying on its side, otherwise it stays on bent skids.
        Q.OnSide=std::abs(Q.Bank)>50;
    }

    // A light airframe. Every real knock turns it and takes the controls away
    // for a while. Speed is the closing speed along the unit world normal.
    inline void Jolt(State& Q,double Speed,double Nx,double Ny,double Nz,double ArmX,double ArmY)
    {
        if (Speed<.6) return;
        const double H=Q.Heading*(3.141592653589793/180.), C=std::cos(H), S=std::sin(H);
        const double Front=C*Nx+S*Ny, Side=C*Ny-S*Nx;
        const double X=C*ArmX+S*ArmY, Y=C*ArmY-S*ArmX;
        const double Kick=std::min(230.,30+40*Speed);
        Q.Shock=std::min(1.,Q.Shock+.35+Speed/7);
        Q.NoseRate=std::clamp(Q.NoseRate-Kick*(.8*Front+Nz*std::clamp(X/4,-1.,1.)),-230.,230.);
        Q.BankRate=std::clamp(Q.BankRate+Kick*(.8*Side-Nz*std::clamp(Y/2,-1.,1.)),-230.,230.);
        Q.YawRate=std::clamp(Q.YawRate+std::clamp((ArmX*Ny-ArmY*Nx)*Speed*14,-150.,150.),-220.,220.);
        if (Speed>WreckSpeed) BreakMain(Q,Side);
    }

    inline double Brake(double V,double Loss)
    {
        return std::copysign(std::max(0.,std::abs(V)-Loss),V);
    }

    // Both skids carry weight. Sideways motion scrubs faster than sliding along the rails.
    inline void SkidFriction(State& Q,double Load)
    {
        const double H=Q.Heading*(3.141592653589793/180.);
        const double X=std::cos(H), Y=std::sin(H);
        const double Along=Brake(X*Q.Vx+Y*Q.Vy,.36*Load);
        const double Across=Brake(X*Q.Vy-Y*Q.Vx,.62*Load);
        Q.Vx=X*Along-Y*Across;
        Q.Vy=Y*Along+X*Across;
    }

    inline void TouchDown(State& Q,double ClosingSpeed)
    {
        const double Sink=std::max(0.,ClosingSpeed);
        if (Sink>WreckSink) BreakMain(Q,Q.Bank);
        else if (Sink>4) Q.Shock=std::min(1.,Q.Shock+(Sink-4)/6);
        Land(Q);
        SkidFriction(Q,.45*Sink);
        Q.CompressionRate=std::min(2.4,.42*Sink);
        // A firm landing can unload the skids once. Let the aircraft fall back
        // under gravity even when the pilot releases the collective to hover.
        Q.Vz=Q.Rebounding ? 0. : std::clamp(.29*(Sink-2.4),0.,2.);
        Q.Rebounding=Q.Vz>.12;
        Q.Grounded=!Q.Rebounding;
        if (Q.Grounded) Q.Vz=0;
        Q.SupportedTime=0;
    }

    // Unit world normal and contact offset in metres. Only closing velocity
    // produces an impulse. Limit friction by the normal impulse on a glancing hit.
    inline void Strike(State& Q,double Nx,double Ny,double Nz,double ArmX,double ArmY)
    {
        const double Speed=-(Q.Vx*Nx+Q.Vy*Ny+Q.Vz*Nz);
        if (Speed<=0) return;
        const double X=Q.Vx+Speed*Nx, Y=Q.Vy+Speed*Ny, Z=Q.Vz+Speed*Nz;
        const double Slide=std::max(0.,1.-.18*Speed/std::max(.001,std::sqrt(X*X+Y*Y+Z*Z)));
        const double Bounce=std::clamp(.24*(Speed-1.5),0.,5.);
        Q.Vx=X*Slide+Bounce*Nx;
        Q.Vy=Y*Slide+Bounce*Ny;
        Q.Vz=Z*Slide+Bounce*Nz;
        Jolt(Q,Speed,Nx,Ny,Nz,ArmX,ArmY);
        if (Nz>.6) Land(Q);
    }

    // The disc reaches an obstacle. The blades shatter and take only a little
    // of the speed with them, so the airframe carries on into what they hit.
    inline void StrikeDisc(State& Q,double Nx,double Ny,double Nz)
    {
        const double Speed=std::max(0.,-(Q.Vx*Nx+Q.Vy*Ny+Q.Vz*Nz));
        Q.Vx+=.2*Speed*Nx;
        Q.Vy+=.2*Speed*Ny;
        Q.Vz+=.2*Speed*Nz;
        const double H=Q.Heading*(3.141592653589793/180.);
        BreakMain(Q,std::cos(H)*Ny-std::sin(H)*Nx);
    }

    inline void Advance(State& Q, Controls C, bool Powered, double Dt, const Tune& T={},double Clearance=1000.)
    {
        constexpr double Rad=3.141592653589793/180.;
        constexpr double Gravity=9.81;
        auto Follow=[Dt](double& Value,double Goal,double Rate)
        {
            Value+=(Goal-Value)*(1-std::exp(-Rate*Dt));
        };
        Q.Rotor=std::clamp(Q.Rotor+Dt*(Q.MainLost ? -1/1.6 : Powered ? 1/T.SpinUp : -1/T.SpinDown),0.,1.);
        if (!Q.MainLost) Q.Shock=std::max(0.,Q.Shock-Dt/2.6);
        const double Control=1-Q.Shock;
        const double Authority=Q.MainLost ? 0. : Q.Rotor*Q.Rotor*(1-.5*Q.Shock);
        if (!Powered || Q.MainLost) C={};
        C={C.Lift*Control,C.Forward*Control,C.Right*Control,C.Turn*Control};
        const double Target=Axis(C.Lift)*(C.Lift>0 ? T.Climb : T.Sink);
        double Accel=std::clamp((Target-Q.Vz)*T.VerticalResponse,-Gravity,7.);
        // Ease the final metres of a slow approach. The rotor has finite
        // authority, so a ledge or a fast running landing can still hit hard.
        if (Powered && C.Lift<0 && Clearance<6)
        {
            const double Assist=std::clamp((12.-std::hypot(Q.Vx,Q.Vy))/6.,0.,1.);
            const double Approach=std::sqrt(1.8*1.8+6.*std::max(0.,Clearance));
            const double Limit=T.Sink+Assist*(Approach-T.Sink);
            Accel=std::max(Accel,std::min(7.,(-Limit-Q.Vz)*12.));
        }
        if (C.Lift>0) Q.Rebounding=false;
        if (Q.Rebounding) Accel=-Gravity;
        Q.Vz+=Dt*((Gravity+Accel)*Authority-Gravity);
        if (Q.MainLost) Q.Vz-=Dt*.0035*std::abs(Q.Vz)*Q.Vz;
        if (Q.Grounded && Q.Vz<=0) Q.Vz=0;
        else Q.Grounded=false;
        Q.SupportedTime=Q.Grounded ? Q.SupportedTime+Dt : 0.;
        Q.CompressionRate-=Dt*(700*Q.Compression+41*Q.CompressionRate);
        Q.Compression=std::clamp(Q.Compression+Dt*Q.CompressionRate,0.,.022);

        const double Length=std::hypot(C.Forward,C.Right);
        const double Scale=Q.Grounded ? 0 : Authority*T.Tilt/std::max(1.,Length);
        if (Q.Grounded && !Q.MainLost) Q.NoseRate=Q.BankRate=0;
        Q.NoseDown+=Q.NoseRate*Dt;
        Q.Bank+=Q.BankRate*Dt;
        Follow(Q.NoseRate,0,Q.MainLost ? .25 : 2.2);
        Follow(Q.BankRate,0,Q.MainLost ? .25 : 2.2);
        if (Q.Down)
        {
            const double Rest=Q.OnSide ? 95 : 10;
            Follow(Q.NoseDown,Q.OnSide ? 0 : 4,5);
            Follow(Q.Bank,Q.Bank<0 ? -Rest : Rest,5);
            Follow(Q.YawRate,0,4);
        }
        else if (Q.MainLost)
        {
            Q.NoseDown=std::clamp(Q.NoseDown,-80.,80.);
            Q.Bank=std::remainder(Q.Bank,360.);
            Follow(Q.YawRate,0,.2);
        }
        else
        {
            const double Grip=(1-Q.Shock)*(1-Q.Shock);
            Follow(Q.NoseDown,C.Forward*Scale,T.TiltResponse*Grip);
            Follow(Q.Bank,C.Right*Scale,T.TiltResponse*Grip);
            Q.NoseDown=std::clamp(Q.NoseDown,-65.,65.);
            Q.Bank=std::clamp(Q.Bank,-65.,65.);
            // Without the tail rotor nothing opposes the torque of the main one.
            const double Turn=Q.TailLost ? 230 : Axis(C.Turn)*T.TurnRate+45*Q.Shock;
            Follow(Q.YawRate,Q.Grounded ? 0 : Turn*Authority,
                Q.TailLost && !Q.Grounded ? 1.1 : T.TurnResponse*(1-.75*Q.Shock));
        }
        Q.Heading=std::remainder(Q.Heading+Q.YawRate*Dt,360.);
        if (Q.Grounded || (Q.Down && std::abs(Q.Vz)<1))
        {
            SkidFriction(Q,Gravity*Dt);
            return;
        }
        if (Q.MainLost)
        {
            Q.Vx-=.06*Q.Vx*Dt;
            Q.Vy-=.06*Q.Vy*Dt;
            return;
        }
        // Cyclic tilts the thrust vector. Retain world momentum while yawing.
        const double H=Q.Heading*Rad, A=Authority*Gravity;
        const double F=A*std::tan(Q.NoseDown*Rad), R=A*std::tan(Q.Bank*Rad);
        const double Speed=std::hypot(Q.Vx,Q.Vy);
        const double Drag=Gravity*std::tan(T.Tilt*Rad)*Speed/(T.TopSpeed*T.TopSpeed)
            + T.CoastDrag*(1-std::min(1.,Length));
        Q.Vx+=(F*std::cos(H)-R*std::sin(H)-Drag*Q.Vx)*Dt;
        Q.Vy+=(F*std::sin(H)+R*std::cos(H)-Drag*Q.Vy)*Dt;
    }
}
