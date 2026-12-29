    // Local centimetres from TwinSites. Add uses the finished top, including floor offsets.
    // AddTable lists alternative floor positions for a single 80 x 135 cm table per site.

    // H1 bedroom, desk, dining table and kitchen sideboard.
    Add(TEXT("H1"), PryorsMaps::Site(&World,0,FVector::ZeroVector), FVector(-832,-295,52), Phone);
    Add(TEXT("H1"), PryorsMaps::Site(&World,0,FVector::ZeroVector), FVector(-477,-431,76), Camera);
    Add(TEXT("H1"), PryorsMaps::Site(&World,0,FVector::ZeroVector), FVector(612,187,76), Bottle);
    Add(TEXT("H1"), PryorsMaps::Site(&World,0,FVector::ZeroVector), FVector(632,-443,95), Medicine);

    // The small houses keep both opposed doors and the east window clear.
    AddTable(TEXT("Site01"), PryorsMaps::Site(&World,1,FVector::ZeroVector), FVector(300,225,0), Tobacco);
    AddTable(TEXT("Site01"), PryorsMaps::Site(&World,1,FVector::ZeroVector), FVector(205,-225,0), Bottle);
    AddTable(TEXT("Site01"), PryorsMaps::Site(&World,1,FVector::ZeroVector), FVector(-309,0,0), Phone);

    // H2 has a two-centimetre rise. Keep the centre of the kitchen worktop free for the pots.
    Add(TEXT("H2"), PryorsMaps::Site(&World,2,FVector::ZeroVector), FVector(745,270,54), Perfume);
    Add(TEXT("H2"), PryorsMaps::Site(&World,2,FVector::ZeroVector), FVector(-719,272,78), Phone);
    Add(TEXT("H2"), PryorsMaps::Site(&World,2,FVector::ZeroVector), FVector(730,-460,107), Bottle);
    Add(TEXT("H2"), PryorsMaps::Site(&World,2,FVector::ZeroVector), FVector(-735,-145,54), Medicine);

    // H3 has small objects baked into the desks and sideboards. Use their clear ends.
    Add(TEXT("H3"), PryorsMaps::Site(&World,3,FVector::ZeroVector), FVector(674,-781,76), Camera);
    Add(TEXT("H3"), PryorsMaps::Site(&World,3,FVector::ZeroVector), FVector(-453,-379,95), Perfume);
    Add(TEXT("H3"), PryorsMaps::Site(&World,3,FVector::ZeroVector), FVector(-588,371,76), Phone);
    Add(TEXT("H3"), PryorsMaps::Site(&World,3,FVector::ZeroVector), FVector(898,663,76), Bottle);

    // M1 dining room, office and two upstairs bedrooms. Upper floor is at 362 cm.
    Add(TEXT("M1"), PryorsMaps::Site(&World,4,FVector::ZeroVector), FVector(-918,394,78), Bottle);
    Add(TEXT("M1"), PryorsMaps::Site(&World,4,FVector::ZeroVector), FVector(817,406,78), Camera);
    Add(TEXT("M1"), PryorsMaps::Site(&World,4,FVector::ZeroVector), FVector(-1685,-345,414), Medicine);
    Add(TEXT("M1"), PryorsMaps::Site(&World,4,FVector::ZeroVector), FVector(1600,575,438), Phone);

    AddTable(TEXT("Site05"), PryorsMaps::Site(&World,5,FVector::ZeroVector), FVector(208,-225,0), Medicine);
    AddTable(TEXT("Site05"), PryorsMaps::Site(&World,5,FVector::ZeroVector), FVector(300,225,0), Tobacco);
    AddTable(TEXT("Site05"), PryorsMaps::Site(&World,5,FVector::ZeroVector), FVector(-309,0,0), Perfume);

    // Both checkout tops in each hall. K1 shifts by -80 cm on local Y and K2 turns 180 degrees.
    Add(TEXT("K1"), PryorsMaps::Site(&World,6,FVector::ZeroVector), FVector(-415,345,105.5), Tobacco);
    Add(TEXT("K1"), PryorsMaps::Site(&World,6,FVector::ZeroVector), FVector(-815,351,105.5), Bottle);
    Add(TEXT("K1"), PryorsMaps::Site(&World,6,FVector::ZeroVector), FVector(-423,392,105.5), Phone);
    Add(TEXT("K2"), PryorsMaps::Site(&World,7,FVector::ZeroVector), FVector(465,-648,105.5), Bottle);
    Add(TEXT("K2"), PryorsMaps::Site(&World,7,FVector::ZeroVector), FVector(840,-640,105.5), Tobacco);
    Add(TEXT("K2"), PryorsMaps::Site(&World,7,FVector::ZeroVector), FVector(849,-692,105.5), Perfume);

    // G1 counter beyond the till and workshop bench to the left of the toolbox.
    Add(TEXT("G1"), PryorsMaps::Site(&World,9,FVector::ZeroVector), FVector(394,-418,107.8), Tobacco);
    Add(TEXT("G1"), PryorsMaps::Site(&World,9,FVector::ZeroVector), FVector(513,-431,107.8), Phone);
    Add(TEXT("G1"), PryorsMaps::Site(&World,9,FVector::ZeroVector), FVector(604,-1032,100.75), MedicKit);

    // L1 court sits 2 cm above the site datum. The dining table already has food in the centre.
    Add(TEXT("L1"), PryorsMaps::Site(&World,25,FVector::ZeroVector), FVector(426,-300,78), Bottle);
    Add(TEXT("L1"), PryorsMaps::Site(&World,25,FVector::ZeroVector), FVector(-933,-217,97), Phone);
    Add(TEXT("L1"), PryorsMaps::Site(&World,25,FVector::ZeroVector), FVector(735,102,97), Perfume);

    AddTable(TEXT("Site26"), PryorsMaps::Site(&World,26,FVector::ZeroVector), FVector(495,343,0), Perfume);
    AddTable(TEXT("Site26"), PryorsMaps::Site(&World,26,FVector::ZeroVector), FVector(492,0,0), Camera);
    AddTable(TEXT("Site26"), PryorsMaps::Site(&World,26,FVector::ZeroVector), FVector(-242,-354,0), Phone);

    // Fabric shop. The clear width is 380 cm and the longitudinal aisle is centred at X=0.
    AddTable(TEXT("Fabric"), PryorsMaps::Site(&World,28,FVector::ZeroVector), FVector(137,292,0), Phone);
    AddTable(TEXT("Fabric"), PryorsMaps::Site(&World,28,FVector::ZeroVector), FVector(137,-292,0), Perfume);
    AddTable(TEXT("Fabric"), PryorsMaps::Site(&World,28,FVector::ZeroVector), FVector(-137,-62,0), Tobacco);

    // E1 open workbenches. Leave the register, glazed cases and original product slots alone.
    Add(TEXT("E1"), PryorsMaps::Site(&World,29,FVector::ZeroVector), FVector(-679,-928,80), Phone);
    Add(TEXT("E1"), PryorsMaps::Site(&World,29,FVector::ZeroVector), FVector(547,503,80), Camera);
    Add(TEXT("E1"), PryorsMaps::Site(&World,29,FVector::ZeroVector), FVector(-549,503,80), Phone);

    AddTable(TEXT("Pawn"), PryorsMaps::Site(&World,30,FVector::ZeroVector), FVector(506,-352,0), Camera);
    AddTable(TEXT("Pawn"), PryorsMaps::Site(&World,30,FVector::ZeroVector), FVector(503,342,0), Phone);
    AddTable(TEXT("Pawn"), PryorsMaps::Site(&World,30,FVector::ZeroVector), FVector(-502,-58,0), Perfume);

    // Operating table in the restricted room. The public west passage stays clear.
    Add(TEXT("Hospital"), PryorsMaps::Site(&World,31,FVector::ZeroVector), FVector(393,65,80), MedicKit);
    Add(TEXT("Hospital"), PryorsMaps::Site(&World,31,FVector::ZeroVector), FVector(368,-14,80), Medicine);
    Add(TEXT("Hospital"), PryorsMaps::Site(&World,31,FVector::ZeroVector), FVector(414,147,80), Phone);

    // J1 exposed wood outside the three velvet pads on each rear workbench.
    Add(TEXT("J1"), PryorsMaps::Site(&World,32,FVector::ZeroVector), FVector(-1332,-1151,100.5), Phone);
    Add(TEXT("J1"), PryorsMaps::Site(&World,32,FVector::ZeroVector), FVector(1068,-1151,100.5), Perfume);
    Add(TEXT("J1"), PryorsMaps::Site(&World,32,FVector::ZeroVector), FVector(1332,-1151,100.5), Tobacco);

    AddTable(TEXT("Warehouse"), PryorsMaps::Site(&World,33,FVector::ZeroVector), FVector(789,-45,0), Tobacco);
    AddTable(TEXT("Warehouse"), PryorsMaps::Site(&World,33,FVector::ZeroVector), FVector(-363,-428,0), Phone);
    AddTable(TEXT("Warehouse"), PryorsMaps::Site(&World,33,FVector::ZeroVector), FVector(325,-444,0), Bottle);

    AddTable(TEXT("Police"), PryorsMaps::Site(&World,35,FVector::ZeroVector), FVector(398,315,0), Camera);
    AddTable(TEXT("Police"), PryorsMaps::Site(&World,35,FVector::ZeroVector), FVector(379,142,0), Phone);
    AddTable(TEXT("Police"), PryorsMaps::Site(&World,35,FVector::ZeroVector), FVector(-208,371,0), MedicKit);

    // Bank. Keep the west passage, controls, drawers and both moving doors free.
    AddTable(TEXT("Bank"), PryorsMaps::Site(&World,36,FVector::ZeroVector), FVector(-47,-661,0), Phone);
    AddTable(TEXT("Bank"), PryorsMaps::Site(&World,36,FVector::ZeroVector), FVector(509,112,0), Camera);
    AddTable(TEXT("Bank"), PryorsMaps::Site(&World,36,FVector::ZeroVector), FVector(515,606,0), Perfume);
