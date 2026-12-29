    // Local support heights in centimetres, using each installed building's Unreal axes.
    // The market till occupies the far end of the only clear checkout counter.
    const FTransform PoseK3(FRotator(0,-28.403832227,0),FVector(25964.7,-23702.2,1599.));
    Add(TEXT("K3"),PoseK3,FVector(-425,85,109),Bottle);
    Add(TEXT("K3"),PoseK3,FVector(-394,114,109),Tobacco);
    Add(TEXT("K3"),PoseK3,FVector(-425,146,109),Phone);

    // Gallery sideboards and low table. The hall import swaps and negates both plan axes.
    const FTransform PoseA1(FRotator(0,2.621565627,0),FVector(30099.05,-42311.95,4187.));
    Add(TEXT("A1"),PoseA1,FVector(-1060,656,96.2),Camera);
    Add(TEXT("A1"),PoseA1,FVector(-1062,-738,96.2),Perfume);
    Add(TEXT("A1"),PoseA1,FVector(-790,24,43.2),Phone);

    const FTransform PoseC1(FRotator(0,33.25492765,0),FVector(-12530,-18668,507.107215));
    Add(TEXT("C1"),PoseC1,FVector(-1550,545,76),Bottle);
    Add(TEXT("C1"),PoseC1,FVector(985,5,76),Phone);
    Add(TEXT("C1"),PoseC1,FVector(1650,-170,76),Tobacco);
    Add(TEXT("C1"),PoseC1,FVector(-143,-265,105),Bottle);

    // The chairs and tables are non-blocking detail meshes. Use the fixed bar.
    const FTransform PoseC2(FRotator(0,15.6764590383,0),FVector(18937,23646,1014.7));
    Add(TEXT("C2"),PoseC2,FVector(-209,425,105),Tobacco);
    Add(TEXT("C2"),PoseC2,FVector(128,422,105),Phone);
    Add(TEXT("C2"),PoseC2,FVector(425,425,105),Bottle);

    // Both equipment shops have open counter space beside the registers.
    const FTransform PoseD1(FRotator(0,33.30470244,0),FVector(-15571.05,-47996.25,4413.709));
    Add(TEXT("D1"),PoseD1,FVector(-132,-300,105),MedicKit);
    Add(TEXT("D1"),PoseD1,FVector(-46,-291,105),Camera);
    Add(TEXT("D1"),PoseD1,FVector(151,-296,105),Phone);

    const FTransform PoseD2(FRotator(0,-139.3298131655,0),FVector(10549.1,35876.95,4197));
    Add(TEXT("D2"),PoseD2,FVector(-273,-497,105),MedicKit);
    Add(TEXT("D2"),PoseD2,FVector(-100,-513,105),Phone);
    Add(TEXT("D2"),PoseD2,FVector(126,-499,105),Camera);
    Add(TEXT("D2"),PoseD2,FVector(301,-498,105),Tobacco);

    // Open electronics fixtures only, away from the product centres and glass cabinets.
    const FTransform PoseE2(FRotator(0,-3.1814191533,0),FVector(37707.5,64514.5,4500));
    Add(TEXT("E2"),PoseE2,FVector(399,-609,109),Phone);
    Add(TEXT("E2"),PoseE2,FVector(-1141,-47,109),Camera);
    Add(TEXT("E2"),PoseE2,FVector(1130,539,109),Phone);
    Add(TEXT("E2"),PoseE2,FVector(-692,-1175,80),Camera);

    // Pharmacy counter backs, behind the existing medicine rows and left of the tills.
    const FTransform PoseF1(FRotator(0,-168.7350171346,0),FVector(-25638,-30060,2341.5922));
    Add(TEXT("F1"),PoseF1,FVector(280,431,107.4),Medicine);
    Add(TEXT("F1"),PoseF1,FVector(635,431,107.4),Perfume);
    Add(TEXT("F1"),PoseF1,FVector(-536,431,107.4),Phone);

    const FTransform PoseF2(FRotator(0,-63.95569249,0),FVector(-9059.8,60309.05,4500));
    Add(TEXT("F2"),PoseF2,FVector(-353,421,107.4),Perfume);
    Add(TEXT("F2"),PoseF2,FVector(451,421,107.4),Medicine);
    Add(TEXT("F2"),PoseF2,FVector(642,421,107.4),Phone);

    // Bare ends of the two jeweller's benches, clear of the wheels, vice and ring trays.
    const FTransform PoseJ2(FRotator(0,-126.430208,0),FVector(19754.698055,46523.861374,4484));
    Add(TEXT("J2"),PoseJ2,FVector(-1179,-1139,104),Phone);
    Add(TEXT("J2"),PoseJ2,FVector(-924,-1148,104),Camera);
    Add(TEXT("J2"),PoseJ2,FVector(1176,-1140,104),Perfume);
    Add(TEXT("J2"),PoseJ2,FVector(922,-1138,104),Phone);

    const FTransform PoseN1(FRotator(0,154.7205986196,0),FVector(-26286,25865.5,1438));
    Add(TEXT("N1"),PoseN1,FVector(-2079,20,76),Phone);
    Add(TEXT("N1"),PoseN1,FVector(2611,-421,76),Tobacco);
    Add(TEXT("N1"),PoseN1,FVector(-1100,1065,76),Perfume);
    Add(TEXT("N1"),PoseN1,FVector(1133,-909,105),Bottle);

    // Hotel common rooms and fixed writing desks on each guest floor.
    const FTransform PoseT1(FRotator(0,-13.4593340462,0),FVector(-47003.4,-33984.1,3168.1));
    Add(TEXT("T1"),PoseT1,FVector(1503,-1494,78.6),Bottle);
    Add(TEXT("T1"),PoseT1,FVector(650,-500,411),Phone);
    Add(TEXT("T1"),PoseT1,FVector(1530,-1410,746),Perfume);
    Add(TEXT("T1"),PoseT1,FVector(2245,-500,1081),Camera);

    const FTransform PoseT2(FRotator(0,137.323475641,0),FVector(47970,38477.4,3398));
    Add(TEXT("T2"),PoseT2,FVector(-1055,430,76),Phone);
    Add(TEXT("T2"),PoseT2,FVector(650,-128,105),Bottle);
    Add(TEXT("T2"),PoseT2,FVector(-1080,497,411),Camera);
    Add(TEXT("T2"),PoseT2,FVector(1080,-383,746),Perfume);

    const FTransform PoseT3(FRotator(0,-7.17724585,0),FVector(-42146.95,44546.8,4267.8845));
    Add(TEXT("T3"),PoseT3,FVector(-1065,553,76),Bottle);
    Add(TEXT("T3"),PoseT3,FVector(1065,1251,76),Phone);
    Add(TEXT("T3"),PoseT3,FVector(-830,835,411),Perfume);
    Add(TEXT("T3"),PoseT3,FVector(645,1730,746),Camera);
    Add(TEXT("T3"),PoseT3,FVector(-80,768,1081),Phone);

    // Keep the guns and ammunition cases in their original positions.
    const FTransform PoseW1(FRotator(0,-5.16083507,0),FVector(47421.9,-46106.7,4185.2));
    Add(TEXT("W1"),PoseW1,FVector(-234,43,105),Phone);
    Add(TEXT("W1"),PoseW1,FVector(138,64,105),Tobacco);
    Add(TEXT("W1"),PoseW1,FVector(-773,46,105),MedicKit);
    Add(TEXT("W1"),PoseW1,FVector(-197,650,76),Camera);

    const FTransform PoseW2(FRotator(0,.556184394,0),FVector(-23000.65,44001.1,4450));
    Add(TEXT("W2"),PoseW2,FVector(-266,1458,105),Phone);
    Add(TEXT("W2"),PoseW2,FVector(268,1469,105),Tobacco);
    Add(TEXT("W2"),PoseW2,FVector(-440,2240,76),Camera);
    Add(TEXT("W2"),PoseW2,FVector(448,2243,76),Phone);
