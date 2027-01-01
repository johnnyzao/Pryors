namespace Workshop16
{





static const FVector3f Roda_DE={122.20000f,-76.80000f,34.35000f};
static const FVector3f Roda_DD={122.20000f,76.80000f,34.35000f};
static const FVector3f Roda_TE={-122.80000f,-77.20000f,36.10000f};
static const FVector3f Roda_TD={-122.80000f,77.20000f,36.10000f};
// Match post-loader face ordinals. 6 = tyre, 7 = factory wing, 0 = keep shared default.
static int Face(FName Name,int Level,int Index)
{
    if (Level==0 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {681,698,5},
            {4389,4390,2},
            {4487,4489,2},
            {4494,4495,2},
            {4506,4508,2},
            {4512,4514,2},
            {4518,4519,2},
            {4523,4525,2},
            {4530,4532,2},
            {4558,4559,2},
            {4579,4580,2},
            {4585,4588,2},
            {4589,4590,2},
            {4598,4599,2},
            {4604,4606,2},
            {5001,5003,2},
            {5170,5181,2},
            {5183,5219,2},
            {5220,5222,2},
            {5223,5227,2},
            {5237,5239,2},
            {5243,5247,2},
            {5580,5581,2},
            {5583,5585,2},
            {5596,5598,2},
            {6488,6489,2},
            {6490,6752,2},
            {8392,9762,5},
            {9762,10044,3},
            {16248,16265,5},
            {19956,19957,2},
            {20054,20056,2},
            {20061,20062,2},
            {20073,20075,2},
            {20079,20081,2},
            {20085,20086,2},
            {20090,20092,2},
            {20097,20099,2},
            {20125,20126,2},
            {20146,20147,2},
            {20152,20155,2},
            {20156,20157,2},
            {20165,20166,2},
            {20171,20173,2},
            {20568,20570,2},
            {20737,20748,2},
            {20750,20786,2},
            {20787,20789,2},
            {20790,20794,2},
            {20804,20806,2},
            {20810,20814,2},
            {21147,21148,2},
            {21150,21152,2},
            {21163,21165,2},
            {22055,22056,2},
            {22057,22319,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,316,8},
            {316,496,4},
            {496,556,8},
            {556,620,4},
            {620,780,8},
            {1024,1504,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,316,8},
            {316,496,4},
            {496,556,8},
            {556,620,4},
            {620,780,8},
            {1024,1504,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,316,8},
            {316,496,4},
            {496,556,8},
            {556,620,4},
            {620,780,8},
            {1024,1504,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,316,8},
            {316,496,4},
            {496,556,8},
            {556,620,4},
            {620,780,8},
            {1024,1504,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {693,857,7},
            {1565,1729,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {1287,1304,5},
            {3616,4928,5},
            {4928,5210,3},
            {9290,9307,5},
            {12070,12071,2},
            {12079,12080,2},
            {12096,12097,2},
            {12222,12223,2},
            {12274,12287,2},
            {12362,12365,2},
            {12671,12700,2},
            {14694,14695,2},
            {14708,14709,2},
            {14833,14834,2},
            {14884,14887,2},
            {14889,14898,2},
            {14971,14974,2},
            {15288,15315,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,128,8},
            {128,276,4},
            {276,382,8},
            {382,479,4},
            {479,521,8},
            {521,578,4},
            {578,603,8},
            {829,1217,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,128,8},
            {128,274,4},
            {274,380,8},
            {380,477,4},
            {477,519,8},
            {519,576,4},
            {576,601,8},
            {827,1215,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,128,8},
            {128,292,4},
            {292,398,8},
            {398,495,4},
            {495,537,8},
            {537,594,4},
            {594,619,8},
            {846,1240,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,128,8},
            {128,292,4},
            {292,398,8},
            {398,495,4},
            {495,537,8},
            {537,594,4},
            {594,619,8},
            {846,1238,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {415,483,7},
            {763,831,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {857,861,5},
            {1646,1647,2},
            {1649,1650,2},
            {1651,1652,2},
            {1664,1666,2},
            {1827,1836,2},
            {1914,1917,2},
            {2107,2127,2},
            {2682,3186,5},
            {3186,3255,3},
            {5569,5573,5},
            {6456,6457,2},
            {6462,6463,2},
            {6465,6466,2},
            {6467,6468,2},
            {6482,6483,2},
            {6671,6675,2},
            {6676,6677,2},
            {6680,6681,2},
            {6766,6767,2},
            {6768,6770,2},
            {6776,6777,2},
            {6994,7013,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,46,8},
            {46,130,4},
            {130,191,8},
            {191,259,4},
            {259,287,8},
            {287,318,4},
            {318,329,8},
            {441,725,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,46,8},
            {46,124,4},
            {124,184,8},
            {184,252,4},
            {252,280,8},
            {280,311,4},
            {311,322,8},
            {434,716,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,48,8},
            {48,128,4},
            {128,189,8},
            {189,261,4},
            {261,290,8},
            {290,321,4},
            {321,332,8},
            {448,744,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,48,8},
            {48,129,4},
            {129,192,8},
            {192,264,4},
            {264,295,8},
            {295,326,4},
            {326,337,8},
            {454,750,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,10,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,9,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {127,195,7},
            {334,393,7},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {806,809,5},
            {1204,1205,2},
            {1212,1215,2},
            {1226,1228,2},
            {1229,1231,2},
            {1323,1324,2},
            {1370,1377,2},
            {1380,1382,2},
            {1456,1459,2},
            {1465,1466,2},
            {1628,1640,2},
            {2015,2320,5},
            {2320,2342,3},
            {3456,3458,5},
            {3903,3904,2},
            {3905,3906,2},
            {3909,3910,2},
            {3915,3916,2},
            {3926,3927,2},
            {3929,3930,2},
            {4080,4083,2},
            {4084,4085,2},
            {4089,4091,2},
            {4169,4170,2},
            {4171,4173,2},
            {4334,4347,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,40,8},
            {40,113,4},
            {113,168,8},
            {168,229,4},
            {229,257,8},
            {257,288,4},
            {288,299,8},
            {388,591,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,38,8},
            {38,111,4},
            {111,164,8},
            {164,225,4},
            {225,253,8},
            {253,284,4},
            {284,295,8},
            {384,587,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,36,8},
            {36,102,4},
            {102,159,8},
            {159,225,4},
            {225,253,8},
            {253,284,4},
            {284,295,8},
            {388,584,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,38,8},
            {38,107,4},
            {107,166,8},
            {166,232,4},
            {232,260,8},
            {260,291,4},
            {291,302,8},
            {396,597,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,5,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,7,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Boot")
    {
        static constexpr int Runs[][3]={
            {59,106,7},
            {180,227,7},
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
        constexpr float Edge[]={227.0f,226.9f,226.6f,226.0f,225.0f,224.0f,222.5f,221.0f,220.0f,218.8f,217.0f,214.5f,212.0f,209.0f,205.0f,200.0f,194.0f};
        constexpr float Top=16.9f;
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
            const FVector3f A[]={{-77.00000f,-82.00000f,18.00000f},{-77.00000f,-91.00000f,17.00000f},{-77.00000f,-96.00000f,13.00000f},{-77.00000f,-95.00000f,11.00000f},{-77.00000f,-82.00000f,11.00000f}};
            const FVector3f B[]={{-60.00000f,-81.00000f,18.00000f},{-60.00000f,-90.00000f,17.00000f},{-60.00000f,-95.00000f,13.00000f},{-60.00000f,-94.00000f,11.00000f},{-60.00000f,-81.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-60.00000f,-81.00000f,18.00000f},{-60.00000f,-90.00000f,17.00000f},{-60.00000f,-95.00000f,13.00000f},{-60.00000f,-94.00000f,11.00000f},{-60.00000f,-81.00000f,11.00000f}};
            const FVector3f B[]={{-30.00000f,-79.00000f,18.00000f},{-30.00000f,-88.00000f,17.00000f},{-30.00000f,-93.00000f,13.00000f},{-30.00000f,-92.00000f,11.00000f},{-30.00000f,-79.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-30.00000f,-79.00000f,18.00000f},{-30.00000f,-88.00000f,17.00000f},{-30.00000f,-93.00000f,13.00000f},{-30.00000f,-92.00000f,11.00000f},{-30.00000f,-79.00000f,11.00000f}};
            const FVector3f B[]={{0.00000f,-78.00000f,18.00000f},{0.00000f,-87.00000f,17.00000f},{0.00000f,-92.00000f,13.00000f},{0.00000f,-91.00000f,11.00000f},{0.00000f,-78.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{0.00000f,-78.00000f,18.00000f},{0.00000f,-87.00000f,17.00000f},{0.00000f,-92.00000f,13.00000f},{0.00000f,-91.00000f,11.00000f},{0.00000f,-78.00000f,11.00000f}};
            const FVector3f B[]={{50.00000f,-78.00000f,18.00000f},{50.00000f,-87.00000f,17.00000f},{50.00000f,-92.00000f,13.00000f},{50.00000f,-91.00000f,11.00000f},{50.00000f,-78.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{50.00000f,-78.00000f,18.00000f},{50.00000f,-87.00000f,17.00000f},{50.00000f,-92.00000f,13.00000f},{50.00000f,-91.00000f,11.00000f},{50.00000f,-78.00000f,11.00000f}};
            const FVector3f B[]={{75.00000f,-77.00000f,18.00000f},{75.00000f,-86.00000f,17.00000f},{75.00000f,-91.00000f,13.00000f},{75.00000f,-90.00000f,11.00000f},{75.00000f,-77.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-77.00000f,82.00000f,18.00000f},{-77.00000f,91.00000f,17.00000f},{-77.00000f,96.00000f,13.00000f},{-77.00000f,95.00000f,11.00000f},{-77.00000f,82.00000f,11.00000f}};
            const FVector3f B[]={{-60.00000f,81.00000f,18.00000f},{-60.00000f,90.00000f,17.00000f},{-60.00000f,95.00000f,13.00000f},{-60.00000f,94.00000f,11.00000f},{-60.00000f,81.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-60.00000f,81.00000f,18.00000f},{-60.00000f,90.00000f,17.00000f},{-60.00000f,95.00000f,13.00000f},{-60.00000f,94.00000f,11.00000f},{-60.00000f,81.00000f,11.00000f}};
            const FVector3f B[]={{-30.00000f,79.00000f,18.00000f},{-30.00000f,88.00000f,17.00000f},{-30.00000f,93.00000f,13.00000f},{-30.00000f,92.00000f,11.00000f},{-30.00000f,79.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-30.00000f,79.00000f,18.00000f},{-30.00000f,88.00000f,17.00000f},{-30.00000f,93.00000f,13.00000f},{-30.00000f,92.00000f,11.00000f},{-30.00000f,79.00000f,11.00000f}};
            const FVector3f B[]={{0.00000f,78.00000f,18.00000f},{0.00000f,87.00000f,17.00000f},{0.00000f,92.00000f,13.00000f},{0.00000f,91.00000f,11.00000f},{0.00000f,78.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{0.00000f,78.00000f,18.00000f},{0.00000f,87.00000f,17.00000f},{0.00000f,92.00000f,13.00000f},{0.00000f,91.00000f,11.00000f},{0.00000f,78.00000f,11.00000f}};
            const FVector3f B[]={{50.00000f,78.00000f,18.00000f},{50.00000f,87.00000f,17.00000f},{50.00000f,92.00000f,13.00000f},{50.00000f,91.00000f,11.00000f},{50.00000f,78.00000f,11.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{50.00000f,78.00000f,18.00000f},{50.00000f,87.00000f,17.00000f},{50.00000f,92.00000f,13.00000f},{50.00000f,91.00000f,11.00000f},{50.00000f,78.00000f,11.00000f}};
            const FVector3f B[]={{75.00000f,77.00000f,18.00000f},{75.00000f,86.00000f,17.00000f},{75.00000f,91.00000f,13.00000f},{75.00000f,90.00000f,11.00000f},{75.00000f,77.00000f,11.00000f}};
            S.Solid(A,B);
        }
        S.End(TEXT("gasket"));
    }
    if (Part.Name=="Boot" && Build.bSpoiler)
    {
        {
            const FVector3f A[]={{-206.00000f,-42.00000f,92.00000f},{-201.00000f,-42.00000f,92.00000f},{-203.00000f,-42.00000f,109.00000f},{-209.00000f,-42.00000f,109.00000f}};
            const FVector3f B[]={{-206.00000f,-38.00000f,92.00000f},{-201.00000f,-38.00000f,92.00000f},{-203.00000f,-38.00000f,109.00000f},{-209.00000f,-38.00000f,109.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-206.00000f,38.00000f,92.00000f},{-201.00000f,38.00000f,92.00000f},{-203.00000f,38.00000f,109.00000f},{-209.00000f,38.00000f,109.00000f}};
            const FVector3f B[]={{-206.00000f,42.00000f,92.00000f},{-201.00000f,42.00000f,92.00000f},{-203.00000f,42.00000f,109.00000f},{-209.00000f,42.00000f,109.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-218.00000f,-68.00000f,111.00000f},{-198.00000f,-68.00000f,108.60000f},{-199.00000f,-68.00000f,107.00000f},{-218.00000f,-68.00000f,108.50000f}};
            const FVector3f B[]={{-218.00000f,68.00000f,111.00000f},{-198.00000f,68.00000f,108.60000f},{-199.00000f,68.00000f,107.00000f},{-218.00000f,68.00000f,108.50000f}};
            S.Solid(A,B);
        }
        S.End(TEXT("gasket"));
    }
}
}
