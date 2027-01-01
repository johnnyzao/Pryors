namespace Workshop10
{





static const FVector3f Roda_DE={146.10001f,-84.75000f,40.00000f};
static const FVector3f Roda_DD={146.10001f,84.75000f,40.00000f};
static const FVector3f Roda_TE={-154.20000f,-85.50000f,40.00000f};
static const FVector3f Roda_TD={-154.20000f,85.50000f,40.00000f};
// Match post-loader face ordinals. 6 = tyre, 7 = factory wing, 0 = keep shared default.
static int Face(FName Name,int Level,int Index)
{
    if (Level==0 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {623,642,5},
            {2603,2604,2},
            {2605,2606,2},
            {2607,2608,2},
            {2609,2610,2},
            {2615,2616,2},
            {2617,2618,2},
            {2623,2624,2},
            {3082,3083,2},
            {3090,3094,2},
            {3107,3108,2},
            {3110,3115,2},
            {3116,3129,2},
            {3131,3141,2},
            {3153,3157,2},
            {3158,3163,2},
            {3164,3175,2},
            {3177,3291,2},
            {3292,3295,2},
            {3296,3299,2},
            {3300,3312,2},
            {3313,3328,2},
            {3329,3333,2},
            {3335,3336,2},
            {3337,3354,2},
            {3356,3358,2},
            {3359,3363,2},
            {3364,3375,2},
            {3379,3399,2},
            {3403,3436,2},
            {3608,3610,2},
            {3614,3615,2},
            {5273,5279,2},
            {5280,5286,2},
            {5287,5292,2},
            {5293,5299,2},
            {5300,5306,2},
            {5307,5319,2},
            {5321,5326,2},
            {5328,5333,2},
            {5335,5339,2},
            {5340,5343,2},
            {5344,5346,2},
            {5348,5353,2},
            {5355,5360,2},
            {5361,5366,2},
            {7472,8986,5},
            {8986,9308,3},
            {12642,12661,5},
            {14622,14623,2},
            {14624,14625,2},
            {14626,14627,2},
            {14628,14629,2},
            {14634,14635,2},
            {14636,14637,2},
            {14642,14643,2},
            {15101,15102,2},
            {15109,15113,2},
            {15126,15127,2},
            {15129,15134,2},
            {15135,15148,2},
            {15150,15160,2},
            {15172,15176,2},
            {15177,15182,2},
            {15183,15194,2},
            {15196,15310,2},
            {15311,15314,2},
            {15315,15318,2},
            {15319,15331,2},
            {15332,15347,2},
            {15348,15352,2},
            {15354,15355,2},
            {15356,15373,2},
            {15375,15377,2},
            {15378,15382,2},
            {15383,15394,2},
            {15398,15418,2},
            {15422,15455,2},
            {15627,15629,2},
            {15633,15634,2},
            {17292,17298,2},
            {17299,17305,2},
            {17306,17311,2},
            {17312,17318,2},
            {17319,17325,2},
            {17326,17338,2},
            {17340,17345,2},
            {17347,17352,2},
            {17354,17358,2},
            {17359,17362,2},
            {17363,17365,2},
            {17367,17372,2},
            {17374,17379,2},
            {17380,17385,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,320,8},
            {320,680,4},
            {680,720,8},
            {720,800,4},
            {800,864,8},
            {1202,1778,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,320,8},
            {320,680,4},
            {680,720,8},
            {720,800,4},
            {800,864,8},
            {1202,1778,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,320,8},
            {320,680,4},
            {680,720,8},
            {720,800,4},
            {800,864,8},
            {1202,1778,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,192,4},
            {192,320,8},
            {320,680,4},
            {680,720,8},
            {720,800,4},
            {800,864,8},
            {1202,1778,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,40,5},
            {40,52,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,40,5},
            {40,52,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Rear-1")
    {
        static constexpr int Runs[][3]={
            {0,40,5},
            {40,52,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==0 && Name=="Rear1")
    {
        static constexpr int Runs[][3]={
            {0,40,5},
            {40,52,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {1246,1265,5},
            {2714,4182,5},
            {4182,4504,3},
            {6730,6749,5},
            {8335,8336,2},
            {8491,8494,2},
            {8495,8496,2},
            {8501,8533,2},
            {8534,8540,2},
            {8543,8545,2},
            {8548,8556,2},
            {9547,9554,2},
            {9555,9560,2},
            {11341,11347,2},
            {11350,11378,2},
            {11379,11382,2},
            {11383,11385,2},
            {11387,11397,2},
            {11445,11446,2},
            {12399,12419,2},
            {12420,12424,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,136,4},
            {136,200,8},
            {200,434,4},
            {434,466,8},
            {466,504,4},
            {504,528,8},
            {783,1283,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,132,4},
            {132,196,8},
            {196,430,4},
            {430,463,8},
            {463,504,4},
            {504,528,8},
            {783,1289,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,136,4},
            {136,200,8},
            {200,434,4},
            {434,467,8},
            {467,506,4},
            {506,530,8},
            {785,1287,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,136,4},
            {136,200,8},
            {200,434,4},
            {434,466,8},
            {466,503,4},
            {503,527,8},
            {782,1282,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
            {28,40,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
            {28,40,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Rear-1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
            {28,40,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==1 && Name=="Rear1")
    {
        static constexpr int Runs[][3]={
            {0,28,5},
            {28,40,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {1040,1048,5},
            {1524,1525,2},
            {1665,1666,2},
            {1671,1676,2},
            {1677,1688,2},
            {1689,1698,2},
            {1701,1703,2},
            {1705,1709,2},
            {2046,2054,2},
            {2889,3466,5},
            {3466,3517,3},
            {4490,4499,5},
            {4998,4999,2},
            {5155,5156,2},
            {5160,5162,2},
            {5163,5181,2},
            {5182,5185,2},
            {5186,5188,2},
            {5191,5192,2},
            {5194,5197,2},
            {5198,5200,2},
            {5234,5235,2},
            {5557,5571,2},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,93,4},
            {93,126,8},
            {126,298,4},
            {298,318,8},
            {318,341,4},
            {341,353,8},
            {478,776,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,76,4},
            {76,109,8},
            {109,281,4},
            {281,300,8},
            {300,326,4},
            {326,338,8},
            {462,768,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,82,4},
            {82,114,8},
            {114,285,4},
            {285,304,8},
            {304,329,4},
            {329,341,8},
            {461,764,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,82,4},
            {82,113,8},
            {113,285,4},
            {285,305,8},
            {305,328,4},
            {328,340,8},
            {461,757,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,12,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,10,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Rear-1")
    {
        static constexpr int Runs[][3]={
            {0,11,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==2 && Name=="Rear1")
    {
        static constexpr int Runs[][3]={
            {0,9,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Body")
    {
        static constexpr int Runs[][3]={
            {974,979,5},
            {1382,1383,2},
            {1384,1396,2},
            {1397,1399,2},
            {1403,1404,2},
            {1675,1682,2},
            {2373,2721,5},
            {2721,2734,3},
            {3379,3384,5},
            {3798,3799,2},
            {3802,3812,2},
            {3813,3814,2},
            {3817,3822,2},
            {4120,4131,2},
            {4594,4595,3},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_DE")
    {
        static constexpr int Runs[][3]={
            {0,65,4},
            {65,86,8},
            {86,175,4},
            {175,186,8},
            {186,201,4},
            {201,213,8},
            {298,497,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_DD")
    {
        static constexpr int Runs[][3]={
            {0,68,4},
            {68,88,8},
            {88,178,4},
            {178,188,8},
            {188,203,4},
            {203,215,8},
            {296,509,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_TE")
    {
        static constexpr int Runs[][3]={
            {0,71,4},
            {71,92,8},
            {92,179,4},
            {179,190,8},
            {190,206,4},
            {206,218,8},
            {302,511,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Roda_TD")
    {
        static constexpr int Runs[][3]={
            {0,64,4},
            {64,86,8},
            {86,173,4},
            {173,184,8},
            {184,200,4},
            {200,212,8},
            {292,500,6},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Front-1")
    {
        static constexpr int Runs[][3]={
            {0,6,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Front1")
    {
        static constexpr int Runs[][3]={
            {0,6,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Rear-1")
    {
        static constexpr int Runs[][3]={
            {0,4,5},
        };
        int L=0,R=sizeof(Runs)/sizeof(Runs[0]);
        while (L<R) { int M=(L+R)/2; if (Runs[M][1]<=Index) L=M+1; else R=M; }
        return L<int(sizeof(Runs)/sizeof(Runs[0])) && Runs[L][0]<=Index ? Runs[L][2] : 0;
    }
    if (Level==3 && Name=="Rear1")
    {
        static constexpr int Runs[][3]={
            {0,4,5},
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
        constexpr float Edge[]={250.0f,249.8f,249.4f,248.7f,248.0f,247.0f,245.5f,244.0f,242.0f,240.0f,237.0f,235.0f,232.0f,229.0f,225.0f,220.0f,214.0f};
        constexpr float Top=29.3f;
        for (float Side:{-1.f,1.f})
        {
            for (int32 I=1;I<int32(UE_ARRAY_COUNT(Edge));++I)
            {
                const float X=Edge[I-1],Y=Side*5.f*(I-1),U=Edge[I],V=Side*5.f*I;
                const FVector3f A[]={{X-14,Y,Top+5.f},{X+2,Y,Top},{X+3,Y,Top-2.6f},{X-14,Y,Top-2.6f}};
                const FVector3f B[]={{U-14,V,Top+5.f},{U+2,V,Top},{U+3,V,Top-2.6f},{U-14,V,Top-2.6f}};
                S.Solid(A,B);
            }
        }
        S.End(TEXT("gasket"));
    }
    if (Part.Name=="Body" && Build.bSkirts)
    {
        {
            const FVector3f A[]={{-104.00000f,-72.00000f,23.00000f},{-104.00000f,-98.00000f,22.00000f},{-104.00000f,-98.00000f,20.00000f},{-104.00000f,-72.00000f,20.00000f}};
            const FVector3f B[]={{-92.00000f,-72.00000f,23.00000f},{-92.00000f,-96.00000f,22.00000f},{-92.00000f,-96.00000f,20.00000f},{-92.00000f,-72.00000f,20.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-92.00000f,-72.00000f,23.00000f},{-92.00000f,-96.00000f,22.00000f},{-92.00000f,-96.00000f,20.00000f},{-92.00000f,-72.00000f,20.00000f}};
            const FVector3f B[]={{70.00000f,-72.00000f,23.00000f},{70.00000f,-96.00000f,22.00000f},{70.00000f,-96.00000f,20.00000f},{70.00000f,-72.00000f,20.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{70.00000f,-72.00000f,23.00000f},{70.00000f,-96.00000f,22.00000f},{70.00000f,-96.00000f,20.00000f},{70.00000f,-72.00000f,20.00000f}};
            const FVector3f B[]={{90.00000f,-72.00000f,23.00000f},{90.00000f,-98.00000f,22.00000f},{90.00000f,-98.00000f,20.00000f},{90.00000f,-72.00000f,20.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-84.00000f,-72.00000f,22.00000f},{-84.00000f,-78.00000f,22.00000f},{-84.00000f,-78.00000f,29.00000f},{-84.00000f,-72.00000f,29.00000f}};
            const FVector3f B[]={{-76.00000f,-72.00000f,22.00000f},{-76.00000f,-78.00000f,22.00000f},{-76.00000f,-78.00000f,29.00000f},{-76.00000f,-72.00000f,29.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-4.00000f,-72.00000f,22.00000f},{-4.00000f,-78.00000f,22.00000f},{-4.00000f,-78.00000f,29.00000f},{-4.00000f,-72.00000f,29.00000f}};
            const FVector3f B[]={{4.00000f,-72.00000f,22.00000f},{4.00000f,-78.00000f,22.00000f},{4.00000f,-78.00000f,29.00000f},{4.00000f,-72.00000f,29.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{61.00000f,-72.00000f,22.00000f},{61.00000f,-78.00000f,22.00000f},{61.00000f,-78.00000f,29.00000f},{61.00000f,-72.00000f,29.00000f}};
            const FVector3f B[]={{69.00000f,-72.00000f,22.00000f},{69.00000f,-78.00000f,22.00000f},{69.00000f,-78.00000f,29.00000f},{69.00000f,-72.00000f,29.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-104.00000f,72.00000f,23.00000f},{-104.00000f,98.00000f,22.00000f},{-104.00000f,98.00000f,20.00000f},{-104.00000f,72.00000f,20.00000f}};
            const FVector3f B[]={{-92.00000f,72.00000f,23.00000f},{-92.00000f,96.00000f,22.00000f},{-92.00000f,96.00000f,20.00000f},{-92.00000f,72.00000f,20.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-92.00000f,72.00000f,23.00000f},{-92.00000f,96.00000f,22.00000f},{-92.00000f,96.00000f,20.00000f},{-92.00000f,72.00000f,20.00000f}};
            const FVector3f B[]={{70.00000f,72.00000f,23.00000f},{70.00000f,96.00000f,22.00000f},{70.00000f,96.00000f,20.00000f},{70.00000f,72.00000f,20.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{70.00000f,72.00000f,23.00000f},{70.00000f,96.00000f,22.00000f},{70.00000f,96.00000f,20.00000f},{70.00000f,72.00000f,20.00000f}};
            const FVector3f B[]={{90.00000f,72.00000f,23.00000f},{90.00000f,98.00000f,22.00000f},{90.00000f,98.00000f,20.00000f},{90.00000f,72.00000f,20.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-84.00000f,72.00000f,22.00000f},{-84.00000f,78.00000f,22.00000f},{-84.00000f,78.00000f,29.00000f},{-84.00000f,72.00000f,29.00000f}};
            const FVector3f B[]={{-76.00000f,72.00000f,22.00000f},{-76.00000f,78.00000f,22.00000f},{-76.00000f,78.00000f,29.00000f},{-76.00000f,72.00000f,29.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-4.00000f,72.00000f,22.00000f},{-4.00000f,78.00000f,22.00000f},{-4.00000f,78.00000f,29.00000f},{-4.00000f,72.00000f,29.00000f}};
            const FVector3f B[]={{4.00000f,72.00000f,22.00000f},{4.00000f,78.00000f,22.00000f},{4.00000f,78.00000f,29.00000f},{4.00000f,72.00000f,29.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{61.00000f,72.00000f,22.00000f},{61.00000f,78.00000f,22.00000f},{61.00000f,78.00000f,29.00000f},{61.00000f,72.00000f,29.00000f}};
            const FVector3f B[]={{69.00000f,72.00000f,22.00000f},{69.00000f,78.00000f,22.00000f},{69.00000f,78.00000f,29.00000f},{69.00000f,72.00000f,29.00000f}};
            S.Solid(A,B);
        }
        S.End(TEXT("gasket"));
    }
    if (Part.Name=="Boot" && Build.bSpoiler)
    {
        {
            const FVector3f A[]={{-179.00000f,-41.00000f,148.00000f},{-174.00000f,-41.00000f,148.00000f},{-176.00000f,-41.00000f,156.00000f},{-182.00000f,-41.00000f,156.00000f}};
            const FVector3f B[]={{-179.00000f,-37.00000f,148.00000f},{-174.00000f,-37.00000f,148.00000f},{-176.00000f,-37.00000f,156.00000f},{-182.00000f,-37.00000f,156.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-179.00000f,37.00000f,148.00000f},{-174.00000f,37.00000f,148.00000f},{-176.00000f,37.00000f,156.00000f},{-182.00000f,37.00000f,156.00000f}};
            const FVector3f B[]={{-179.00000f,41.00000f,148.00000f},{-174.00000f,41.00000f,148.00000f},{-176.00000f,41.00000f,156.00000f},{-182.00000f,41.00000f,156.00000f}};
            S.Solid(A,B);
        }
        {
            const FVector3f A[]={{-191.00000f,-62.00000f,158.00000f},{-171.00000f,-62.00000f,155.60000f},{-172.00000f,-62.00000f,154.00000f},{-191.00000f,-62.00000f,155.50000f}};
            const FVector3f B[]={{-191.00000f,62.00000f,158.00000f},{-171.00000f,62.00000f,155.60000f},{-172.00000f,62.00000f,154.00000f},{-191.00000f,62.00000f,155.50000f}};
            S.Solid(A,B);
        }
        S.End(TEXT("gasket"));
    }
}
}
