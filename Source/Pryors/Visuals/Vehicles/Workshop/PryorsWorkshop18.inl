// Include at namespace scope after FSurface and FFitting.
static constexpr FFitting WorkFit18={-65,139,104,41,283,36,193,0,0,0};
static bool WorkRim18(const FVector3f& A,const FVector3f& B,const FVector3f& C,float Side)
{
    // Keep only the brake disc. The cap, back plate and inner barrel are not paint zones.
    return !(FMath::Abs(A.Y*Side+.4f)<.08f && FMath::Abs(B.Y*Side+.4f)<.08f && FMath::Abs(C.Y*Side+.4f)<.08f);
}
static void WorkParts18(FSurface& S,const FKoukiBuild& Build)
{
    if (Build.bLip)
    {
        static const FVector3f Rail[][4]={
            {{248.00f,-90.00f,36.00f},{258.00f,-90.00f,36.00f},{259.00f,-90.00f,32.00f},{249.00f,-90.00f,32.00f}},
            {{255.50f,-80.00f,36.00f},{266.50f,-80.00f,36.00f},{267.50f,-80.00f,31.00f},{256.50f,-80.00f,31.00f}},
            {{262.00f,-70.00f,36.00f},{272.00f,-70.00f,36.00f},{274.00f,-70.00f,31.00f},{263.00f,-70.00f,31.00f}},
            {{267.00f,-60.00f,36.00f},{277.00f,-60.00f,36.00f},{279.00f,-60.00f,31.00f},{268.00f,-60.00f,31.00f}},
            {{270.50f,-50.00f,36.00f},{280.50f,-50.00f,36.00f},{282.50f,-50.00f,31.00f},{271.50f,-50.00f,31.00f}},
            {{272.70f,-40.00f,36.00f},{282.70f,-40.00f,36.00f},{284.70f,-40.00f,31.00f},{273.70f,-40.00f,31.00f}},
            {{273.90f,-30.00f,36.00f},{283.90f,-30.00f,36.00f},{285.90f,-30.00f,31.00f},{274.90f,-30.00f,31.00f}},
            {{274.30f,-20.00f,36.00f},{284.30f,-20.00f,36.00f},{286.30f,-20.00f,31.00f},{275.30f,-20.00f,31.00f}},
            {{274.70f,-10.00f,36.00f},{284.70f,-10.00f,36.00f},{286.70f,-10.00f,31.00f},{275.70f,-10.00f,31.00f}},
            {{275.00f,0.00f,36.00f},{285.00f,0.00f,36.00f},{287.00f,0.00f,31.00f},{276.00f,0.00f,31.00f}},
            {{274.70f,10.00f,36.00f},{284.70f,10.00f,36.00f},{286.70f,10.00f,31.00f},{275.70f,10.00f,31.00f}},
            {{274.30f,20.00f,36.00f},{284.30f,20.00f,36.00f},{286.30f,20.00f,31.00f},{275.30f,20.00f,31.00f}},
            {{273.90f,30.00f,36.00f},{283.90f,30.00f,36.00f},{285.90f,30.00f,31.00f},{274.90f,30.00f,31.00f}},
            {{272.70f,40.00f,36.00f},{282.70f,40.00f,36.00f},{284.70f,40.00f,31.00f},{273.70f,40.00f,31.00f}},
            {{270.50f,50.00f,36.00f},{280.50f,50.00f,36.00f},{282.50f,50.00f,31.00f},{271.50f,50.00f,31.00f}},
            {{267.00f,60.00f,36.00f},{277.00f,60.00f,36.00f},{279.00f,60.00f,31.00f},{268.00f,60.00f,31.00f}},
            {{262.00f,70.00f,36.00f},{272.00f,70.00f,36.00f},{274.00f,70.00f,31.00f},{263.00f,70.00f,31.00f}},
            {{255.50f,80.00f,36.00f},{266.50f,80.00f,36.00f},{267.50f,80.00f,31.00f},{256.50f,80.00f,31.00f}},
            {{248.00f,90.00f,36.00f},{258.00f,90.00f,36.00f},{259.00f,90.00f,32.00f},{249.00f,90.00f,32.00f}},
        };
        constexpr int32 Last=UE_ARRAY_COUNT(Rail)-1;
        for (int32 I=0;I<=Last;++I)
        {
            const auto& A=Rail[I];
            const auto& B=Rail[I==Last ? I-1 : I+1];
            if (!I || I==Last) S.Quad(A[0],A[1],A[2],A[3],A[0]-B[0]);
            if (I==Last) break;
            for (int32 J=0;J<4;++J)
            {
                const int32 K=(J+1)%4;
                S.Quad(A[J],A[K],B[K],B[J],A[J]+A[K]-A[(J+2)%4]-A[(J+3)%4]);
            }
        }
    }
    if (Build.bSkirts)
    {
        static const FVector3f Rail[][4]={
            {{-65.00f,90.00f,41.00f},{-65.00f,104.50f,41.00f},{-65.00f,105.50f,37.00f},{-65.00f,92.00f,37.00f}},
            {{-58.00f,90.00f,41.00f},{-58.00f,106.00f,41.00f},{-58.00f,107.00f,35.00f},{-58.00f,92.00f,35.00f}},
            {{132.00f,90.00f,41.00f},{132.00f,106.00f,41.00f},{132.00f,107.00f,35.00f},{132.00f,92.00f,35.00f}},
            {{139.00f,90.00f,41.00f},{139.00f,104.50f,41.00f},{139.00f,105.50f,37.00f},{139.00f,92.00f,37.00f}},
        };
        constexpr int32 Last=UE_ARRAY_COUNT(Rail)-1;
        for (int32 I=0;I<=Last;++I)
        {
            const auto& A=Rail[I];
            const auto& B=Rail[I==Last ? I-1 : I+1];
            if (!I || I==Last) S.Quad(A[0],A[1],A[2],A[3],A[0]-B[0]);
            if (I==Last) break;
            for (int32 J=0;J<4;++J)
            {
                const int32 K=(J+1)%4;
                S.Quad(A[J],A[K],B[K],B[J],A[J]+A[K]-A[(J+2)%4]-A[(J+3)%4]);
            }
        }
    }
    if (Build.bSkirts)
    {
        static const FVector3f Rail[][4]={
            {{-65.00f,-90.00f,41.00f},{-65.00f,-104.50f,41.00f},{-65.00f,-105.50f,37.00f},{-65.00f,-92.00f,37.00f}},
            {{-58.00f,-90.00f,41.00f},{-58.00f,-106.00f,41.00f},{-58.00f,-107.00f,35.00f},{-58.00f,-92.00f,35.00f}},
            {{132.00f,-90.00f,41.00f},{132.00f,-106.00f,41.00f},{132.00f,-107.00f,35.00f},{132.00f,-92.00f,35.00f}},
            {{139.00f,-90.00f,41.00f},{139.00f,-104.50f,41.00f},{139.00f,-105.50f,37.00f},{139.00f,-92.00f,37.00f}},
        };
        constexpr int32 Last=UE_ARRAY_COUNT(Rail)-1;
        for (int32 I=0;I<=Last;++I)
        {
            const auto& A=Rail[I];
            const auto& B=Rail[I==Last ? I-1 : I+1];
            if (!I || I==Last) S.Quad(A[0],A[1],A[2],A[3],A[0]-B[0]);
            if (I==Last) break;
            for (int32 J=0;J<4;++J)
            {
                const int32 K=(J+1)%4;
                S.Quad(A[J],A[K],B[K],B[J],A[J]+A[K]-A[(J+2)%4]-A[(J+3)%4]);
            }
        }
    }
    S.End(TEXT("gasket"));
    return;
}
// Loaded faces, indexed before replacement. Exclude Bay.
static uint8 WorkZone18(FName Name,int32 Level,int32 Face)
{
    struct FRun { const TCHAR* Part; int32 Level,First,End; uint8 Zone; };
    static const FRun Runs[]={
        {TEXT("Body"),0,4091,4092,2},
        {TEXT("Body"),0,4123,4124,2},
        {TEXT("Body"),0,4128,4129,2},
        {TEXT("Body"),0,4132,4133,2},
        {TEXT("Body"),0,4135,4139,2},
        {TEXT("Body"),0,4140,4141,2},
        {TEXT("Body"),0,4174,4175,2},
        {TEXT("Body"),0,4176,4177,2},
        {TEXT("Body"),0,4181,4182,2},
        {TEXT("Body"),0,4183,4184,2},
        {TEXT("Body"),0,4190,4191,2},
        {TEXT("Body"),0,4577,4578,2},
        {TEXT("Body"),0,4604,4612,2},
        {TEXT("Body"),0,4615,4682,2},
        {TEXT("Body"),0,4683,4797,2},
        {TEXT("Body"),0,4798,4817,2},
        {TEXT("Body"),0,4818,4836,2},
        {TEXT("Body"),0,4840,4847,2},
        {TEXT("Body"),0,4848,4852,2},
        {TEXT("Body"),0,4899,4917,2},
        {TEXT("Body"),0,4919,4939,2},
        {TEXT("Body"),0,5936,5943,2},
        {TEXT("Body"),0,5959,5963,2},
        {TEXT("Body"),0,5977,5981,2},
        {TEXT("Body"),0,5997,6001,2},
        {TEXT("Body"),0,6021,6023,2},
        {TEXT("Body"),0,6089,6097,2},
        {TEXT("Body"),0,6114,6121,2},
        {TEXT("Body"),0,6134,6139,2},
        {TEXT("Body"),0,6154,6157,2},
        {TEXT("Body"),0,6175,6178,2},
        {TEXT("Body"),0,19925,19926,2},
        {TEXT("Body"),0,19957,19958,2},
        {TEXT("Body"),0,19962,19963,2},
        {TEXT("Body"),0,19966,19967,2},
        {TEXT("Body"),0,19969,19973,2},
        {TEXT("Body"),0,19974,19975,2},
        {TEXT("Body"),0,20008,20009,2},
        {TEXT("Body"),0,20010,20011,2},
        {TEXT("Body"),0,20015,20016,2},
        {TEXT("Body"),0,20017,20018,2},
        {TEXT("Body"),0,20024,20025,2},
        {TEXT("Body"),0,20411,20412,2},
        {TEXT("Body"),0,20438,20446,2},
        {TEXT("Body"),0,20449,20516,2},
        {TEXT("Body"),0,20517,20631,2},
        {TEXT("Body"),0,20632,20651,2},
        {TEXT("Body"),0,20652,20670,2},
        {TEXT("Body"),0,20674,20681,2},
        {TEXT("Body"),0,20682,20686,2},
        {TEXT("Body"),0,20733,20751,2},
        {TEXT("Body"),0,20753,20773,2},
        {TEXT("Body"),0,21770,21777,2},
        {TEXT("Body"),0,21793,21797,2},
        {TEXT("Body"),0,21811,21815,2},
        {TEXT("Body"),0,21831,21835,2},
        {TEXT("Body"),0,21855,21857,2},
        {TEXT("Body"),0,21923,21931,2},
        {TEXT("Body"),0,21948,21955,2},
        {TEXT("Body"),0,21968,21973,2},
        {TEXT("Body"),0,21988,21991,2},
        {TEXT("Body"),0,22009,22012,2},
        {TEXT("Body"),0,8475,8850,3},
        {TEXT("Body"),0,1345,1366,5},
        {TEXT("Body"),0,8063,8475,5},
        {TEXT("Body"),0,8850,10056,5},
        {TEXT("Body"),0,17179,17200,5},
        {TEXT("Roda_DE"),0,0,180,4},
        {TEXT("Roda_DE"),0,352,820,4},
        {TEXT("Roda_DD"),0,0,180,4},
        {TEXT("Roda_DD"),0,352,820,4},
        {TEXT("Roda_TE"),0,0,180,4},
        {TEXT("Roda_TE"),0,352,820,4},
        {TEXT("Roda_TD"),0,0,180,4},
        {TEXT("Roda_TD"),0,352,820,4},
        {TEXT("Front-1"),0,48,60,3},
        {TEXT("Front-1"),0,0,48,5},
        {TEXT("Front-1"),0,60,76,5},
        {TEXT("Front1"),0,48,60,3},
        {TEXT("Front1"),0,0,48,5},
        {TEXT("Front1"),0,60,76,5},
        {TEXT("Rear-1"),0,48,60,3},
        {TEXT("Rear-1"),0,0,48,5},
        {TEXT("Rear-1"),0,60,76,5},
        {TEXT("Rear1"),0,48,60,3},
        {TEXT("Rear1"),0,0,48,5},
        {TEXT("Rear1"),0,60,76,5},
        {TEXT("Body"),1,10288,10289,2},
        {TEXT("Body"),1,10399,10401,2},
        {TEXT("Body"),1,10403,10416,2},
        {TEXT("Body"),1,10417,10435,2},
        {TEXT("Body"),1,10436,10443,2},
        {TEXT("Body"),1,10444,10447,2},
        {TEXT("Body"),1,10449,10450,2},
        {TEXT("Body"),1,10451,10452,2},
        {TEXT("Body"),1,10462,10466,2},
        {TEXT("Body"),1,10797,10799,2},
        {TEXT("Body"),1,10804,10805,2},
        {TEXT("Body"),1,10808,10809,2},
        {TEXT("Body"),1,10821,10823,2},
        {TEXT("Body"),1,10832,10835,2},
        {TEXT("Body"),1,10837,10838,2},
        {TEXT("Body"),1,10840,10841,2},
        {TEXT("Body"),1,13896,13897,2},
        {TEXT("Body"),1,14008,14011,2},
        {TEXT("Body"),1,14013,14025,2},
        {TEXT("Body"),1,14026,14043,2},
        {TEXT("Body"),1,14044,14056,2},
        {TEXT("Body"),1,14057,14058,2},
        {TEXT("Body"),1,14059,14061,2},
        {TEXT("Body"),1,14069,14071,2},
        {TEXT("Body"),1,14073,14076,2},
        {TEXT("Body"),1,14411,14413,2},
        {TEXT("Body"),1,14418,14419,2},
        {TEXT("Body"),1,14430,14432,2},
        {TEXT("Body"),1,14441,14444,2},
        {TEXT("Body"),1,3291,3624,3},
        {TEXT("Body"),1,1033,1054,5},
        {TEXT("Body"),1,2891,3291,5},
        {TEXT("Body"),1,3624,4830,5},
        {TEXT("Body"),1,7794,7815,5},
        {TEXT("Roda_DE"),1,0,180,4},
        {TEXT("Roda_DE"),1,297,587,4},
        {TEXT("Roda_DD"),1,0,180,4},
        {TEXT("Roda_DD"),1,296,588,4},
        {TEXT("Roda_TE"),1,0,180,4},
        {TEXT("Roda_TE"),1,296,586,4},
        {TEXT("Roda_TD"),1,0,180,4},
        {TEXT("Roda_TD"),1,296,584,4},
        {TEXT("Front-1"),1,48,60,3},
        {TEXT("Front-1"),1,0,48,5},
        {TEXT("Front-1"),1,60,76,5},
        {TEXT("Front1"),1,48,60,3},
        {TEXT("Front1"),1,0,48,5},
        {TEXT("Front1"),1,60,76,5},
        {TEXT("Rear-1"),1,48,60,3},
        {TEXT("Rear-1"),1,0,48,5},
        {TEXT("Rear-1"),1,60,76,5},
        {TEXT("Rear1"),1,48,60,3},
        {TEXT("Rear1"),1,0,48,5},
        {TEXT("Rear1"),1,60,76,5},
        {TEXT("Body"),2,1414,1415,2},
        {TEXT("Body"),2,1546,1549,2},
        {TEXT("Body"),2,1551,1570,2},
        {TEXT("Body"),2,1571,1598,2},
        {TEXT("Body"),2,1600,1610,2},
        {TEXT("Body"),2,1611,1616,2},
        {TEXT("Body"),2,1624,1625,2},
        {TEXT("Body"),2,1632,1636,2},
        {TEXT("Body"),2,1637,1645,2},
        {TEXT("Body"),2,1840,1841,2},
        {TEXT("Body"),2,1844,1845,2},
        {TEXT("Body"),2,1848,1849,2},
        {TEXT("Body"),2,1857,1860,2},
        {TEXT("Body"),2,1867,1868,2},
        {TEXT("Body"),2,4748,4749,2},
        {TEXT("Body"),2,4898,4900,2},
        {TEXT("Body"),2,4902,4925,2},
        {TEXT("Body"),2,4926,4969,2},
        {TEXT("Body"),2,4971,4976,2},
        {TEXT("Body"),2,4994,5004,2},
        {TEXT("Body"),2,5006,5011,2},
        {TEXT("Body"),2,5215,5216,2},
        {TEXT("Body"),2,5220,5221,2},
        {TEXT("Body"),2,5231,5236,2},
        {TEXT("Body"),2,5244,5246,2},
        {TEXT("Body"),2,5248,5249,2},
        {TEXT("Body"),2,5250,5251,2},
        {TEXT("Body"),2,5252,5253,2},
        {TEXT("Body"),2,2406,2438,3},
        {TEXT("Body"),2,1006,1013,5},
        {TEXT("Body"),2,2364,2406,5},
        {TEXT("Body"),2,2438,2823,5},
        {TEXT("Body"),2,4274,4282,5},
        {TEXT("Roda_DE"),2,0,78,4},
        {TEXT("Roda_DE"),2,154,318,4},
        {TEXT("Roda_DD"),2,0,75,4},
        {TEXT("Roda_DD"),2,151,309,4},
        {TEXT("Roda_TE"),2,0,81,4},
        {TEXT("Roda_TE"),2,161,325,4},
        {TEXT("Roda_TD"),2,0,82,4},
        {TEXT("Roda_TD"),2,161,323,4},
        {TEXT("Front-1"),2,0,7,5},
        {TEXT("Front1"),2,0,7,5},
        {TEXT("Rear-1"),2,0,4,5},
        {TEXT("Rear1"),2,0,6,5},
        {TEXT("Body"),3,1222,1223,2},
        {TEXT("Body"),3,1335,1337,2},
        {TEXT("Body"),3,1339,1359,2},
        {TEXT("Body"),3,1360,1394,2},
        {TEXT("Body"),3,1395,1400,2},
        {TEXT("Body"),3,1401,1403,2},
        {TEXT("Body"),3,1414,1421,2},
        {TEXT("Body"),3,1422,1428,2},
        {TEXT("Body"),3,1595,1596,2},
        {TEXT("Body"),3,1598,1599,2},
        {TEXT("Body"),3,1605,1609,2},
        {TEXT("Body"),3,1614,1615,2},
        {TEXT("Body"),3,4057,4058,2},
        {TEXT("Body"),3,4188,4191,2},
        {TEXT("Body"),3,4193,4218,2},
        {TEXT("Body"),3,4219,4261,2},
        {TEXT("Body"),3,4262,4266,2},
        {TEXT("Body"),3,4267,4269,2},
        {TEXT("Body"),3,4282,4289,2},
        {TEXT("Body"),3,4291,4295,2},
        {TEXT("Body"),3,4474,4475,2},
        {TEXT("Body"),3,4478,4479,2},
        {TEXT("Body"),3,4489,4494,2},
        {TEXT("Body"),3,4501,4502,2},
        {TEXT("Body"),3,2084,2102,3},
        {TEXT("Body"),3,850,857,5},
        {TEXT("Body"),3,2047,2084,5},
        {TEXT("Body"),3,2102,2428,5},
        {TEXT("Body"),3,3628,3636,5},
        {TEXT("Roda_DE"),3,0,52,4},
        {TEXT("Roda_DE"),3,112,237,4},
        {TEXT("Roda_DD"),3,0,48,4},
        {TEXT("Roda_DD"),3,108,233,4},
        {TEXT("Roda_TE"),3,0,53,4},
        {TEXT("Roda_TE"),3,111,238,4},
        {TEXT("Roda_TD"),3,0,53,4},
        {TEXT("Roda_TD"),3,111,234,4},
        {TEXT("Front-1"),3,0,6,5},
        {TEXT("Front1"),3,0,6,5},
        {TEXT("Rear-1"),3,0,4,5},
        {TEXT("Rear1"),3,0,6,5},
    };
    for (const auto& R:Runs)
        if (R.Level==Level && Face>=R.First && Face<R.End && Name==R.Part) return R.Zone;
    return 0;
}
