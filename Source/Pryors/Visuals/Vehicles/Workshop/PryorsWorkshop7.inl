namespace Workshop7
{





static const FVector3f Roda_DE={114.00000f,-82.00000f,35.00000f};
static const FVector3f Roda_DD={114.00000f,82.00000f,35.00000f};
static const FVector3f Roda_TE={-139.00000f,-82.00000f,37.00000f};
static const FVector3f Roda_TD={-139.00000f,82.00000f,37.00000f};
// Match post-loader face ordinals. 6 = tyre, 7 = factory wing, 0 = keep shared default.
static int Face(FName Name,int Level,int Index)
{
    if (Level==0 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {477,484,5},
            {3300,3301,2},
            {3303,3310,2},
            {3313,3314,2},
            {3316,3328,2},
            {3339,3344,2},
            {3628,3634,2},
            {3636,3637,2},
            {4355,4361,2},
            {4371,4379,2},
            {4626,4632,2},
            {4642,4648,2},
            {4649,4650,2},
            {5004,5005,2},
            {5010,5011,2},
            {5012,5018,2},
            {5019,5020,2},
            {5021,5024,2},
            {5025,5026,2},
            {5028,5031,2},
            {5032,5033,2},
            {5093,5099,2},
            {5100,5104,2},
            {5106,5131,2},
            {5132,5306,2},
            {5307,5320,2},
            {5322,5341,2},
            {5385,5400,2},
            {5403,6612,3},
            {7524,8204,5},
            {16648,16655,5},
            {19471,19472,2},
            {19474,19481,2},
            {19484,19485,2},
            {19487,19499,2},
            {19510,19515,2},
            {19799,19805,2},
            {19807,19808,2},
            {20526,20532,2},
            {20542,20550,2},
            {20797,20803,2},
            {20813,20819,2},
            {20820,20821,2},
            {21175,21176,2},
            {21181,21182,2},
            {21183,21189,2},
            {21190,21191,2},
            {21192,21195,2},
            {21196,21197,2},
            {21199,21202,2},
            {21203,21204,2},
            {21264,21270,2},
            {21271,21275,2},
            {21277,21302,2},
            {21303,21477,2},
            {21478,21491,2},
            {21493,21512,2},
            {21556,21571,2},
            {21574,22783,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,860,4},
            {1206,1746,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,860,4},
            {1206,1746,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,860,4},
            {1206,1746,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,860,4},
            {1206,1746,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Door-1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Door1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {582,589,5},
            {2059,2710,5},
            {9669,9676,5},
            {11814,11815,2},
            {11817,11820,2},
            {11824,11826,2},
            {11915,11918,2},
            {12168,12170,2},
            {12172,12175,2},
            {12176,12177,2},
            {12378,12384,2},
            {12394,12399,2},
            {12400,12401,2},
            {12633,12635,2},
            {12636,12637,2},
            {12655,12660,2},
            {12661,12685,2},
            {12686,12690,2},
            {12699,12700,2},
            {12703,13246,3},
            {14441,14443,2},
            {14445,14448,2},
            {14452,14454,2},
            {14540,14542,2},
            {14799,14801,2},
            {14803,14808,2},
            {15007,15013,2},
            {15023,15028,2},
            {15029,15030,2},
            {15257,15259,2},
            {15260,15261,2},
            {15279,15284,2},
            {15285,15311,2},
            {15312,15317,2},
            {15326,15327,2},
            {15330,15874,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,706,4},
            {948,1434,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,708,4},
            {951,1437,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,704,4},
            {945,1469,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,706,4},
            {948,1466,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Door-1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Door1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {1122,1126,2},
            {1134,1137,2},
            {1217,1220,2},
            {1397,1398,2},
            {1485,1487,2},
            {1506,1508,2},
            {1509,1521,2},
            {1532,1536,2},
            {1537,2006,3},
            {2312,2582,5},
            {4345,4348,5},
            {5100,5106,2},
            {5108,5111,2},
            {5119,5122,2},
            {5207,5210,2},
            {5212,5213,2},
            {5406,5408,2},
            {5507,5509,2},
            {5526,5531,2},
            {5532,5537,2},
            {5538,5546,2},
            {5548,5550,2},
            {5564,5565,2},
            {5566,6061,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,432,4},
            {569,863,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,425,4},
            {562,856,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,425,4},
            {572,916,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,429,4},
            {576,916,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Door-1")
    {
        static constexpr int Runs[][3]={
            {0,9,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Door1")
    {
        static constexpr int Runs[][3]={
            {0,10,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {352,353,5},
            {781,784,2},
            {787,790,2},
            {797,798,2},
            {873,875,2},
            {1104,1107,2},
            {1128,1140,2},
            {1141,1143,2},
            {1153,1155,2},
            {1157,1530,3},
            {1761,1889,5},
            {3049,3051,2},
            {3052,3053,2},
            {3054,3058,2},
            {3063,3065,2},
            {3137,3140,2},
            {3354,3357,2},
            {3377,3381,2},
            {3383,3392,2},
            {3393,3395,2},
            {3407,3408,2},
            {3410,3772,3},
            {3773,3797,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,369,4},
            {479,720,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,368,4},
            {471,711,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,378,4},
            {479,723,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,370,4},
            {477,721,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Door1")
    {
        static constexpr int Runs[][3]={
            {0,5,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {792,944,7},
            {952,2201,7},
            {2993,2994,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {350,410,7},
            {418,1074,7},
            {1323,1324,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {153,183,7},
            {187,617,7},
            {619,624,7},
            {627,631,7},
            {633,652,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {122,524,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    return 0;
}
static int Zone(FName N,int L,int I){ int V=Face(N,L,I); return V<=5 ? V : 0; }
static bool Rim(FName N,int L,int I){ int V=Face(N,L,I); return V==4 || V==8; }
static bool Tyre(FName N,int L,int I){ return Face(N,L,I)==6; }
static bool Wing(FName N,int L,int I){ return Face(N,L,I)==7; }
static void Parts(FSurface& S,const FPart& Part,const FKoukiBuild& Build)
{
    if (Part.Name=="Body" && Build.bLip)
    {
        // Lower fascia sampled at 5 cm intervals, with a 2.6 cm visible edge.
        constexpr float Edge[]={230.0f,229.4f,228.5f,226.6f,225.0f,224.0f,224.0f,224.0f,224.0f,223.5f,222.0f,219.8f,216.8f,213.0f,208.2f,202.0f,194.0f};
        constexpr float Top=16.5f;
        for (float Side:{-1.f,1.f})
        {
            for (int32 I=1;I<int32(UE_ARRAY_COUNT(Edge));++I)
            {
                const float X=Edge[I-1],Y=Side*5.f*(I-1),U=Edge[I],V=Side*5.f*I;
                const FVector3f A[]={{X-14,Y,Top+1.f},{X+2,Y,Top},{X+3,Y,Top-2.6f},{X-14,Y,Top-2.6f}};
                const FVector3f B[]={{U-14,V,Top+1.f},{U+2,V,Top},{U+3,V,Top-2.6f},{U-14,V,Top-2.6f}};
                S.Solid(A,B);
            }
        }
        S.End(TEXT("gasket"));
    }
    if (Part.Name=="Body" && Build.bSkirts)
    {
        {
            const FVector3f A[]={{-85.00000f,-86.00000f,17.00000f},{-85.00000f,-95.00000f,16.00000f},{-85.00000f,-100.00000f,12.00000f},{-85.00000f,-99.00000f,10.00000f},{-85.00000f,-86.00000f,10.00000f}};
            const FVector3f B[]={{-65.00000f,-84.00000f,17.00000f},{-65.00000f,-93.00000f,16.00000f},{-65.00000f,-98.00000f,12.00000f},{-65.00000f,-97.00000f,10.00000f},{-65.00000f,-84.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-65.00000f,-84.00000f,17.00000f},{-65.00000f,-93.00000f,16.00000f},{-65.00000f,-98.00000f,12.00000f},{-65.00000f,-97.00000f,10.00000f},{-65.00000f,-84.00000f,10.00000f}};
            const FVector3f B[]={{-30.00000f,-83.00000f,17.00000f},{-30.00000f,-92.00000f,16.00000f},{-30.00000f,-97.00000f,12.00000f},{-30.00000f,-96.00000f,10.00000f},{-30.00000f,-83.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-30.00000f,-83.00000f,17.00000f},{-30.00000f,-92.00000f,16.00000f},{-30.00000f,-97.00000f,12.00000f},{-30.00000f,-96.00000f,10.00000f},{-30.00000f,-83.00000f,10.00000f}};
            const FVector3f B[]={{10.00000f,-83.00000f,17.00000f},{10.00000f,-92.00000f,16.00000f},{10.00000f,-97.00000f,12.00000f},{10.00000f,-96.00000f,10.00000f},{10.00000f,-83.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{10.00000f,-83.00000f,17.00000f},{10.00000f,-92.00000f,16.00000f},{10.00000f,-97.00000f,12.00000f},{10.00000f,-96.00000f,10.00000f},{10.00000f,-83.00000f,10.00000f}};
            const FVector3f B[]={{45.00000f,-82.00000f,17.00000f},{45.00000f,-91.00000f,16.00000f},{45.00000f,-96.00000f,12.00000f},{45.00000f,-95.00000f,10.00000f},{45.00000f,-82.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{45.00000f,-82.00000f,17.00000f},{45.00000f,-91.00000f,16.00000f},{45.00000f,-96.00000f,12.00000f},{45.00000f,-95.00000f,10.00000f},{45.00000f,-82.00000f,10.00000f}};
            const FVector3f B[]={{60.00000f,-84.00000f,17.00000f},{60.00000f,-93.00000f,16.00000f},{60.00000f,-98.00000f,12.00000f},{60.00000f,-97.00000f,10.00000f},{60.00000f,-84.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-85.00000f,86.00000f,17.00000f},{-85.00000f,95.00000f,16.00000f},{-85.00000f,100.00000f,12.00000f},{-85.00000f,99.00000f,10.00000f},{-85.00000f,86.00000f,10.00000f}};
            const FVector3f B[]={{-65.00000f,84.00000f,17.00000f},{-65.00000f,93.00000f,16.00000f},{-65.00000f,98.00000f,12.00000f},{-65.00000f,97.00000f,10.00000f},{-65.00000f,84.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-65.00000f,84.00000f,17.00000f},{-65.00000f,93.00000f,16.00000f},{-65.00000f,98.00000f,12.00000f},{-65.00000f,97.00000f,10.00000f},{-65.00000f,84.00000f,10.00000f}};
            const FVector3f B[]={{-30.00000f,83.00000f,17.00000f},{-30.00000f,92.00000f,16.00000f},{-30.00000f,97.00000f,12.00000f},{-30.00000f,96.00000f,10.00000f},{-30.00000f,83.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-30.00000f,83.00000f,17.00000f},{-30.00000f,92.00000f,16.00000f},{-30.00000f,97.00000f,12.00000f},{-30.00000f,96.00000f,10.00000f},{-30.00000f,83.00000f,10.00000f}};
            const FVector3f B[]={{10.00000f,83.00000f,17.00000f},{10.00000f,92.00000f,16.00000f},{10.00000f,97.00000f,12.00000f},{10.00000f,96.00000f,10.00000f},{10.00000f,83.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{10.00000f,83.00000f,17.00000f},{10.00000f,92.00000f,16.00000f},{10.00000f,97.00000f,12.00000f},{10.00000f,96.00000f,10.00000f},{10.00000f,83.00000f,10.00000f}};
            const FVector3f B[]={{45.00000f,82.00000f,17.00000f},{45.00000f,91.00000f,16.00000f},{45.00000f,96.00000f,12.00000f},{45.00000f,95.00000f,10.00000f},{45.00000f,82.00000f,10.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{45.00000f,82.00000f,17.00000f},{45.00000f,91.00000f,16.00000f},{45.00000f,96.00000f,12.00000f},{45.00000f,95.00000f,10.00000f},{45.00000f,82.00000f,10.00000f}};
            const FVector3f B[]={{60.00000f,84.00000f,17.00000f},{60.00000f,93.00000f,16.00000f},{60.00000f,98.00000f,12.00000f},{60.00000f,97.00000f,10.00000f},{60.00000f,84.00000f,10.00000f}};
            S.Solid(A,B);
        }
        S.End(TEXT("gasket"));
    }
    if (Part.Name=="Boot" && Build.bSpoiler)
    {
        {
            const FVector3f A[]={{-212.00000f,-42.00000f,88.00000f},{-207.00000f,-42.00000f,88.00000f},{-209.00000f,-42.00000f,107.00000f},{-215.00000f,-42.00000f,107.00000f}};
            const FVector3f B[]={{-212.00000f,-38.00000f,88.00000f},{-207.00000f,-38.00000f,88.00000f},{-209.00000f,-38.00000f,107.00000f},{-215.00000f,-38.00000f,107.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-212.00000f,38.00000f,88.00000f},{-207.00000f,38.00000f,88.00000f},{-209.00000f,38.00000f,107.00000f},{-215.00000f,38.00000f,107.00000f}};
            const FVector3f B[]={{-212.00000f,42.00000f,88.00000f},{-207.00000f,42.00000f,88.00000f},{-209.00000f,42.00000f,107.00000f},{-215.00000f,42.00000f,107.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-224.00000f,-73.00000f,109.00000f},{-204.00000f,-73.00000f,106.60000f},{-205.00000f,-73.00000f,105.00000f},{-224.00000f,-73.00000f,106.50000f}};
            const FVector3f B[]={{-224.00000f,73.00000f,109.00000f},{-204.00000f,73.00000f,106.60000f},{-205.00000f,73.00000f,105.00000f},{-224.00000f,73.00000f,106.50000f}};
            S.Solid(A,B);
        }
        S.End(TEXT("gasket"));
    }
}
}
