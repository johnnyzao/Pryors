#pragma once

#include "PryorsNeighbourhoodPlan.h"

// Gentle hills under the street, in metres above the player's own yard. The road, the lanes, the plots and both
// ends of the street keep an exact height, and the open land is blended between them.
// The first plot is the lowest ground: a car stops on anything below the zero of the world.
// No engine types here: Tests/neighbourhood.py compiles this file alone.
namespace PryorsNeighbourhoodPlan
{
    struct FKnot { double Along,High; };
    inline constexpr FKnot Climb[]={{46,0},{142.3,3.5},{222.3,7.015},{304.5,3.361},{362.8,4.5},{437,7},{491.8,4.594},{555.4,7.442},{651.3,5},{727.1,8.296},{767.9,6.5},{835.4,8.277},{888.4,5.971},{951.1,5},{1010,4.378},{1094.18,8}};
    inline constexpr double PlotHigh[Plots]={0,9,3,13,4.5,11,6};
    // Mounds, banks, berms and hollows. Drawn once from seed 152 and kept here, so every computer has the same land.
    // Middle, turn in degrees, half length, half width on the steep side (+Y of the shape) and on the easy one, bend of the tips and height.
    struct FShape { double X,Y,Turn,Long,Steep,Easy,Bend,High; };
    inline constexpr FShape Shapes[]={
        {64,-37.2,356,18.7,15.8,43.7,12.3,7.3},
        {138.1,-9.4,194,44.1,13.9,14.7,5.1,2.8},
        {225.4,-3.5,180,49.1,14,15.7,-3.5,4.1},
        {289.6,-20.6,348,26,15.9,36.6,-4.8,7},
        {357.6,-15.8,190,37.8,12.9,17.9,5.3,-3},
        {499.6,-16.9,157,34.5,12.4,17,1.7,3.2},
        {680.5,7.6,218,66.9,13.4,18,-7.5,-4.9},
        {750.7,21.7,364,27.4,16.3,38.2,-10.6,4.2},
        {804,31.3,364,16.8,14.1,55.9,4.1,4.6},
        {879.9,50.2,191,53.6,15.6,17.7,-4.7,-3.3},
        {1037.6,175.7,430,67.6,14.3,43.6,9.6,6.9},
        {42.8,37.3,186,26.3,15.9,40.1,-0.1,5},
        {100.1,42.3,23,17,14.7,13,-2.3,-5},
        {155.8,57.8,3,18.4,14.4,14.5,-2.6,2.7},
        {224.7,53.2,-3,43.9,15,12,0.3,-4.4},
        {324,37.2,-8,60.4,14.3,15.3,2,4.1},
        {458.4,59.3,185,60.7,14.3,48.4,-11,5.4},
        {579.7,40.3,189,43.6,14.2,36.7,4.2,5.6},
        {679,81.3,23,26.6,15.9,13.9,-4.8,-4.4},
        {735.4,93,23,17.9,13.2,13.6,0.3,2.8},
        {846.8,100.9,2,22.6,14.9,13.8,6.8,4.2},
        {896.8,117.6,34,32.6,14.5,12,0.8,3.9},
        {935.1,153.4,224,31.4,15,54.9,-6.3,4.6},
        {970.6,198.1,63,26,15.2,16.2,-1.8,-4.2},
        {840.3,35.2,115,17.4,12,17,4.8,2.4},
        {148.1,159.8,353,47.8,23.4,49,-20.5,5},
        {1029.9,-37.5,228,48.3,34.9,32.9,-15.9,-5.7},
        {793.4,3.3,332,19.4,12,19.4,-7.8,3.1},
        {847.2,-73.7,224,22.8,12,12.1,2.8,3},
        {1010.8,303.9,143,62.9,23.7,49.8,-24.2,6.6},
        {958.8,-17.6,99,21.1,12,23.8,6.8,2.4},
        {993.9,110.1,1,36.4,18.3,34.8,3.4,3.7},
        {486.6,12.9,234,31.1,17.9,18.4,-2,4},
        {664.3,-142,327,29.4,21.9,17.6,1.9,2.9},
        {1032.9,35.9,79,24.2,17.1,13.6,-6.9,-2.2},
        {-0.3,-68.7,73,24,16.5,18.1,0.3,3.6},
        {663,242.1,96,54.7,35.7,35.6,7.2,7.6},
        {1026.6,194.9,138,22.1,12,22.6,-5.4,-1.9},
        {302.1,266.4,354,34.2,22.9,29.8,-0.2,5.5},
        {96.8,-195.2,183,16.2,12,12.1,-5.7,3},
        {442.5,185.2,170,17.8,12,13.2,1.9,2},
        {392.6,-73.2,258,28.8,13.2,18.1,9.2,3.1},
        {89.7,32.6,51,18.9,12,14.1,5.7,3.1},
        {506.4,171.7,174,48.4,17,51.6,21.6,5.2},
        {655.6,-18.7,82,65.3,44.4,56.9,-15.4,-3.7},
        {369.9,37.9,114,27.4,18.2,24.3,-0.3,-2.4},
        {357.3,224.1,44,23.3,12,14.4,-8,3.8},
        {-30.4,-137.2,183,45.9,31.5,30.4,-10.1,5.9},
        {15.7,109.5,310,42.7,31.9,25.2,-5.2,5.4},
        {359.4,-133.9,77,19.8,12,21.8,7.3,2.4},
        {700,334.1,81,39,30.4,25.5,1.5,6},
        {498.1,-123.9,287,44.2,24.1,37.8,-14.1,3.9},
        {834.1,107.6,344,39.2,25.5,45.1,1.8,4.7},
        {871.3,32.7,251,19.2,13.1,20.9,2.7,2.7},
        {886.3,253.1,199,27.1,13.4,20,-4.2,2.9},
        {299.9,160,358,20.1,13.2,16.7,4.9,2.2},
        {63.7,-22.1,333,34.1,24.2,28.7,-3.3,-4.4},
        {934,77,354,30,19.1,16.6,7.8,-3.8},
        {572.4,173.7,115,18.2,12,18.2,7.4,3.1},
        {430.9,-35.9,25,34.4,14.1,34.4,-10.2,3.3},
        {533.7,-52,255,17.2,12,15.1,6.1,2.4},
        {742.1,-100.6,230,18.1,12,18.3,-0.6,3.1},
        {116.8,-93.9,197,38.1,22.8,32.6,10.3,4},
        {146.6,-37.9,148,36.5,17.2,38,-5.4,4.9},
        {772.2,223.4,175,34.5,20.4,30.6,5.6,-2.1},
        {799.4,-114.7,74,54.2,39,30.9,19.3,-5},
        {285.2,-1.1,340,37.8,23.1,27.2,14.8,4.5},
        {420,218.8,280,17,12,13.5,4.7,2.7},
        {756,32.1,238,18.2,12,15.1,5.8,3.1},
        {163.9,236.6,307,30.3,14.7,32.7,-2.7,-2.9},
        {367.8,353.4,8,28.5,22.5,32.8,13.6,11.8},
        {110.5,255.6,156,62.6,28.4,45,5.9,5.1},
        {-54.6,-212.6,242,26.3,21.2,36.4,-15.8,8.5},
        {902.3,-155.2,157,28,20.5,42.3,4.5,6.3},
        {728.4,-250.8,79,40.5,28,30.2,1.2,8},
        {664.6,382.8,32,45,30.1,28.1,3.9,9.9},
        {467,-224.8,247,68.2,31.8,38.2,-1.6,5.9},
        {748.9,386.2,206,38.3,28,33.9,4.5,10.9},
        {411.9,-217.4,169,53.3,26.8,33.2,-12.1,8.8},
        {148.4,-231.2,259,41.6,23.9,38,-1.3,5.2},
        {-3.5,-219.9,124,26.5,33.5,25.6,7.2,10.2},
        {468.8,365.4,68,66.8,26.7,45.9,3.2,12.3},
        {779,365.7,50,41.5,25.8,36.8,5.7,11.5}};
    // Height of the shapes, how fast the land may rise away from a plot, and metres from something built at which the open land counts for half.
    inline constexpr double Strength=1.65, Rise=0.08, Hold=16, Bank=.36;
    inline constexpr double GateMargin=14, Ring=3, Sink=.16, Shoulder=4, Lap=.06;

    inline double Smooth(double T) { T=std::clamp(T,0.,1.); return T*T*(3-2*T); }
    inline double RoadHigh(double S)
    {
        const int Last=int(std::size(Climb))-1;
        if (S<=Climb[0].Along) return Climb[0].High;
        for (int I=1;I<=Last;++I) if (S<Climb[I].Along)
        {
            const FKnot& A=Climb[I-1]; const FKnot& B=Climb[I];
            return A.High+(B.High-A.High)*(1-std::cos(Pi*(S-A.Along)/(B.Along-A.Along)))/2;
        }
        return Climb[Last].High;
    }
    inline double EndHigh() { return RoadHigh(Length()); }
    // U metres along the road from the middle of the lane, V metres away from the road.
    // Ends of the slabs of the street between two points. Short ones near a lane, where a long tangent would cut the gravel.
    inline std::vector<double> Slabs(double A,double B)
    {
        const int N=int(std::ceil((B-A)/6));
        const double Width=(B-A)/N;
        std::vector<double> Ends{A};
        for (int I=0;I<N;++I)
        {
            int Parts=1;
            for (double S : Lanes) if (std::abs(A+Width*(I+.5)-S)<12) { Parts=4; break; }
            for (int J=1;J<=Parts;++J) Ends.push_back(A+Width*(I+double(J)/Parts));
        }
        return Ends;
    }
    // Slabs are flat, so in a dip they lie above the curve of the road.
    inline double SlabHigh(const std::vector<double>& Ends,double S)
    {
        const size_t I=size_t(std::clamp<ptrdiff_t>(std::upper_bound(Ends.begin(),Ends.end(),S)-Ends.begin(),1,ptrdiff_t(Ends.size())-1));
        const double Low=RoadHigh(Ends[I-1]);
        return Low+(RoadHigh(Ends[I])-Low)*(S-Ends[I-1])/(Ends[I]-Ends[I-1]);
    }
    inline double LaneHigh(int Plot,double U,double V)
    {
        const double T=Smooth((V-13)/80);
        return RoadHigh(Lanes[Plot]+U)*(1-T)+PlotHigh[Plot]*T;
    }

    struct FLand
    {
        struct FBit { double Far,High; };
        std::vector<FSpot> Line, Yards;
        std::vector<double> X,Y,High,Sheet;
        const FSpot Last=End();
        const double Total=Length();

        // Distance outside the closed fence, including the opening across the entrance.
        static double Outside(const std::vector<FSpot>& Posts,double X0,double Y0)
        {
            double Best=1e12;
            bool Inside=false;
            for (size_t I=0,J=Posts.size()-1;I<Posts.size();J=I++)
            {
                const auto& P=Posts[J]; const auto& Q=Posts[I];
                const double U=Q.X-P.X,V=Q.Y-P.Y,A=X0-P.X,B=Y0-P.Y;
                if ((P.Y>Y0)!=(Q.Y>Y0) && A<U*B/V) Inside=!Inside;
                const double T=std::clamp((A*U+B*V)/std::max(1e-9,U*U+V*V),0.,1.);
                Best=std::min(Best,(A-T*U)*(A-T*U)+(B-T*V)*(B-T*V));
            }
            return Inside ? 0. : std::sqrt(Best);
        }

        static double Horizon(double A,double B,double D,double Base)
        {
            // Leave all triangles touching the fence and the entrance apron alone.
            if (D<=20) return Base;
            const double Gap=A<0 ? Smooth((std::abs(B)-18)/40) : 1.;
            const double Wave=std::sin(A/53+B/71)+.55*std::sin(B/28-A/33);
            const double Crest=68+11*Wave;
            const double Rise1=Smooth((D-20)/(Crest-20))*(1-Smooth((D-Crest)/54));
            const double Rise2=Smooth((D-85)/88)*(1-Smooth((D-180)/60));
            const double Ridge=39+8*std::sin(A/97-B/66)+5*std::cos(B/37+A/51)+3*Wave
                +Smooth((-A-70)/80)*(6*std::sin(B/28+.3)+3*std::cos(B/13));
            return Base+Gap*(10+4*Wave)*Rise1+Ridge*Rise2;
        }

        FLand()
        {
            for (double S=0;S<=Total;S+=4) Line.push_back(RoadAt(S));
            for (int I=0;I<Plots;++I) Yards.push_back(PlotAt(I));
            Yards.push_back(OwnerAt());
            double Low[2]{1e9,1e9}, Top[2]{-1e9,-1e9};
            const auto Posts=Fence();
            for (const auto& P : Posts)
            {
                Low[0]=std::min(Low[0],P.X); Top[0]=std::max(Top[0],P.X);
                Low[1]=std::min(Low[1],P.Y); Top[1]=std::max(Top[1],P.Y);
            }
            // Half steps in the playable field keep the original grid origin and outer ridges.
            const auto Lines=[](double From,double To)
            {
                std::vector<double> R;
                for (double Q=std::floor((From-24)/12)*12;Q<To+36;Q+=12)
                {
                    R.push_back(Q);
                    if (Q+12<To+36) R.push_back(Q+6);
                }
                for (double Step : {24.,24.,30.,36.,48.,60.}) { R.insert(R.begin(),R.front()-Step); R.push_back(R.back()+Step); }
                return R;
            };
            X=Lines(Low[0],Top[0]); Y=Lines(Low[1],Top[1]);
            std::vector<double> Clearance;
            for (double B : Y) for (double A : X)
            {
                const auto Bits=Near(A,B);
                double Far=1e9;
                for (const auto& Each : Bits) Far=std::min(Far,Each.Far);
                High.push_back(Horizon(A,B,Outside(Posts,A,B),Blend(A,B,Bits)));
                Clearance.push_back(Far);
            }
            // Round the changes in grade before cooking collision. Fade the filter out
            // at fixed foundations, roads and the outer low resolution grid.
            const size_t N=X.size(),M=Y.size();
            for (int Pass=0;Pass<4;++Pass)
            {
                const auto Previous=High;
                for (size_t J=7;J+7<M;++J) for (size_t I=7;I+7<N;++I)
                {
                    const size_t K=J*N+I;
                    const auto Row=[&](size_t L){ return Previous[L-1]+2*Previous[L]+Previous[L+1]; };
                    const double Mean=(Row(K-N)+2*Row(K)+Row(K+N))/16;
                    High[K]+=(Mean-Previous[K])*Smooth((Clearance[K]-4)/16);
                }
            }
            for (size_t K=0;K<High.size();++K)
                Sheet.push_back(High[K]-Sink*(1-Smooth((Clearance[K]-9)/12)));
        }
        static double Out(const FSpot& P,double X0,double X1,double Y0,double Y1)
        {
            return std::hypot(std::max({X0-P.X,0.,P.X-X1}),std::max({Y0-P.Y,0.,P.Y-Y1}));
        }
        static double Left(int I) { return I<Plots ? PlotLeft : OwnerLeft; }
        static double Right(int I) { return I<Plots ? PlotRight : OwnerRight; }
        static double Deep(int I) { return I<Plots ? Depths[I] : OwnerDeep; }
        static double Yard(int I) { return I<Plots ? PlotHigh[I] : EndHigh(); }
        double ToYard(int I,double A,double B,double Margin=0) const
        {
            const double D=Deep(I)/2+Margin;
            return Out(Seen(Yards[I],{A,B}),Left(I)-Margin,Right(I)+Margin,-D,D);
        }
        // Everything with a height of its own, and how far away it is.
        std::vector<FBit> Near(double A,double B) const
        {
            const FSpot P{A,B};
            size_t Best=0; double Least=1e18;
            for (size_t I=0;I<Line.size();++I)
            {
                const double D=(Line[I].X-A)*(Line[I].X-A)+(Line[I].Y-B)*(Line[I].Y-B);
                if (D<Least) { Least=D; Best=I; }
            }
            double S=Best*4.;
            for (int I=0;I<3;++I) S=std::clamp(S+Seen(RoadAt(S),P).X,0.,Total);
            const FSpot Side0=Seen(RoadAt(S),P);
            std::vector<FBit> R{{std::max(0.,std::hypot(Side0.X,Side0.Y)-Front),RoadHigh(S)},
                {Out(P,-400,GateMargin,-17,17),0},{Out(Seen(Last,P),100,142,-24,24),EndHigh()}};
            for (int I=0;I<Plots;++I)
            {
                const FSpot L=Seen(RoadAt(Lanes[I]),P);
                const double V=L.Y*Side(I);
                R.push_back({Out({L.X,V},-3,3,5,Front+LaneLong+1),LaneHigh(I,std::clamp(L.X,-3.,3.),V)});
            }
            for (int I=0;I<=Plots;++I) R.push_back({ToYard(I,A,B,Ring),Yard(I)});
            return R;
        }
        double Blend(double A,double B,const std::vector<FBit>& Bits) const
        {
            for (const auto& Each : Bits) if (Each.Far<1e-6) return Each.High;
            double Sum=0,Weight=0;
            for (const auto& Each : Bits) { const double W=1/(Each.Far*Each.Far+3600); Sum+=W*Each.High; Weight+=W; }
            double Open=Sum/Weight;
            double Rises=0;
            for (const auto& M : Shapes)
            {
                const FSpot P=Seen({M.X,M.Y,M.Turn*Pi/180},{A,B});
                const double U=P.X/M.Long, V=P.Y-M.Bend*U*U, W=V/(V>0 ? M.Steep : M.Easy), Far=U*U+W*W;
                if (Far<=12) Rises+=Strength*M.High*std::exp(-Far);
            }
            // Shapes on top of each other grow less.
            Open+=Rises/(1+std::abs(Rises)/30);
            // No bank steeper than this rises or falls from what is built.
            for (const auto& Each : Bits) Open=std::max(Each.High-.2-Bank*Each.Far,std::min(Each.High+.2+Bank*Each.Far,Open));
            // Hollows flatten out at the level of the lowest plot.
            const double Round=std::max(0.,1-std::abs(Open));
            Open=std::max(Open,0.)+Round*Round/4;
            // Beside a plot the land stays low, so its wall goes on hiding the yard and nobody steps over it.
            for (int I=0;I<=Plots;++I)
            {
                const double Cap=Yard(I)-.1+Rise*ToYard(I,A,B), H=std::max(0.,.8-std::abs(Open-Cap))/.8;
                Open=std::min(Open,Cap)-H*H*.2;
            }
            const auto Six=[](double Far) { const double Q=Far*Far; return Q*Q*Q; };
            const double Half=Six(Hold);
            Sum=std::max(Open,0.)/Half; Weight=1/Half;
            for (const auto& Each : Bits) { const double W=1/Six(Each.Far); Sum+=W*Each.High; Weight+=W; }
            return Sum/Weight;
        }
        double At(double A,double B) const { return Blend(A,B,Near(A,B)); }
        // The sheet itself, on the same triangles that are drawn.
        double Ground(double A,double B) const
        {
            const auto Cell=[](const std::vector<double>& V,double Q)
            {
                return size_t(std::clamp<ptrdiff_t>(std::upper_bound(V.begin(),V.end(),Q)-V.begin(),1,ptrdiff_t(V.size())-1));
            };
            const size_t I=Cell(X,A), J=Cell(Y,B), N=X.size();
            const double U=(A-X[I-1])/(X[I]-X[I-1]), V=(B-Y[J-1])/(Y[J]-Y[J-1]);
            const double P=Sheet[(J-1)*N+I-1], Q=Sheet[(J-1)*N+I], R=Sheet[J*N+I-1], S=Sheet[J*N+I];
            return U>V ? P+(Q-P)*U+(S-Q)*V : P+(R-P)*V+(S-R)*U;
        }

        // Grass from the edge of what is built down into the sheet: inner edge, outer edge, both with their height.
        struct FRim { FSpot In,Out; double Up,Down; };
        std::vector<std::vector<FRim>> Rims() const
        {
            std::vector<std::vector<FRim>> All;
            const auto Add=[&](std::vector<FRim>& Rim,const FSpot& In,const FSpot& Beyond,double Up,double Recess=.01)
            {
                Rim.push_back({In,Beyond,Up-Recess,std::min(Ground(Beyond.X,Beyond.Y),Up)-.03});
            };
            for (double Hand : {-1.,1.})
            {
                std::vector<FRim> Rim;
                const double First=GateMargin, Stop=Total-39;
                const auto Ends=Slabs(0,Hand>0 ? Total-30.6 : Total);
                std::vector<double> Along{First,Stop};
                for (size_t I=1;I<Ends.size();++I)
                {
                    const int Parts=int(std::ceil((Ends[I]-Ends[I-1])/2.1));
                    for (int K=0;K<Parts;++K)
                    {
                        const double S=Ends[I-1]+(Ends[I]-Ends[I-1])*K/Parts;
                        if (S>First && S<Stop) Along.push_back(S);
                    }
                }
                // The gravel of a lane stays above the grass, so the strip changes height right at its edges.
                for (int I=0;I<Plots;++I) if (Side(I)*Hand>0)
                    for (double Edge : {-LaneWide/2-.02,-LaneWide/2,LaneWide/2,LaneWide/2+.02}) Along.push_back(Lanes[I]+Edge);
                std::sort(Along.begin(),Along.end());
                for (double S : Along)
                {
                    const FSpot P=RoadAt(S);
                    bool Crossing=false;
                    for (int I=0;I<Plots;++I) Crossing|=Side(I)*Hand>0 && std::abs(S-Lanes[I])<LaneWide/2+.01;
                    Add(Rim,From(P,0,Hand*(Front-(Crossing ? .12 : Lap))),From(P,0,Hand*(Front+Shoulder)),SlabHigh(Ends,S)+.03,.003);
                    if (Crossing) continue;
                    // The grass falls away at once. Start it high enough to pass over the edge of the slab, whose side is dark.
                    auto& R=Rim.back();
                    R.Up=SlabHigh(Ends,S)+.03;
                    R.Up+=.002+(R.Up-R.Down)*(Lap+.025)/(Shoulder-.025);
                }
                All.push_back(Rim);
            }
            for (int I=0;I<Plots;++I) for (double Hand : {-1.,1.})
            {
                std::vector<FRim> Rim;
                const FSpot P=RoadAt(Lanes[I]);
                for (int K=0;K<=32;++K)
                {
                    const double V=Front+LaneLong*K/32;
                    Add(Rim,From(P,Hand*(LaneWide/2-.10),Side(I)*V),From(P,Hand*(LaneWide/2+Shoulder),Side(I)*V),LaneHigh(I,Hand*LaneWide/2,V)+.03,.003);
                }
                All.push_back(Rim);
            }
            // Around a rectangle, in panels of about 6 m, with a wedge at each corner.
            const auto Around=[&](const FSpot& C,double X0,double X1,double Y0,double Y1,double Up)
            {
                std::vector<FRim> Rim;
                const FSpot Corner[]={{X0,Y0},{X1,Y0},{X1,Y1},{X0,Y1}}, Way[]={{0,-1},{1,0},{0,1},{-1,0}};
                for (int I=0;I<4;++I)
                {
                    const FSpot& A=Corner[I]; const FSpot& B=Corner[(I+1)%4];
                    const int N=std::max(1,int(std::hypot(B.X-A.X,B.Y-A.Y)/6));
                    for (int K=0;K<=N;++K)
                    {
                        const double X2=A.X+(B.X-A.X)*K/N, Y2=A.Y+(B.Y-A.Y)*K/N;
                        Add(Rim,From(C,X2,Y2),From(C,X2+Way[I].X*Shoulder,Y2+Way[I].Y*Shoulder),Up);
                    }
                }
                Rim.push_back(Rim.front());
                All.push_back(Rim);
            };
            for (int I=0;I<=Plots;++I) Around(Yards[I],Left(I),Right(I),-Deep(I)/2,Deep(I)/2,Yard(I));
            Around({0,0,0},-60,GateMargin,-17,17,-.02);
            Around(Last,100,142,-24,24,EndHigh()-.02);
            return All;
        }
    };
}
