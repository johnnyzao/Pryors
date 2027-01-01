namespace BookingSet
{
    bool Build(FPryorsBookingRoom& Room)
    {
        const TCHAR* Cube=TEXT("/Engine/BasicShapes/Cube");
        const TCHAR* Wall=TEXT("/Game/Pryors/Environments/Homes/Third/M_ThirdOldPlaster");
        const TCHAR* Floor=TEXT("/Game/Pryors/Art/Booking/Set/M_CustodyFloor");
        if (!LoadObject<UMaterialInterface>(nullptr,Floor,nullptr,LOAD_NoWarn))
            Floor=TEXT("/Game/Pryors/Environments/Homes/Second/M_SecondTownConcrete");
        Room.Prop(Cube,{0,0,-5},{510,510,10},{0,0,0},Floor);
        Room.Prop(Cube,{0,328,-5},{510,146,10},{0,0,0},TEXT("/Game/Pryors/Environments/Homes/Second/M_SecondTownConcrete"));
        Room.Prop(Cube,{0,-62,142},{510,10,285},{0,0,0},Wall);
        Room.Prop(Cube,{250,150,142},{10,500,285},{0,0,0},Wall);
        const TCHAR* Granite=TEXT("/Game/Pryors/Art/Town/PortoV3/M_PortoGranite");
        Room.Prop(Cube,{-168,90,13},{18,240,26},{0,0,0},Granite);
        Room.Prop(Cube,{-168,90,279},{18,240,6},{0,0,0},Granite);
        Room.Prop(Cube,{-170,305,141},{20,190,282},{0,0,0},Wall);
        for (int Course=0;Course<6;++Course)
        {
            const double Width=Course<2 ? 36. : 30.;
            Room.Prop(Cube,{-161,-43,23.5+47.*Course},{Width,26,47},{0,0,0},Granite);
        }
        const TCHAR* Quay=TEXT("/Game/Pryors/Art/Booking/Set/M_Quay");
        if (LoadObject<UMaterialInterface>(nullptr,Quay,nullptr,LOAD_NoWarn))
        {
            if (auto* View=Room.Prop(TEXT("/Engine/BasicShapes/Plane"),{-168,89,151},{253,255,1},{0,-90,90},Quay))
                View->SetCastShadow(false);
        }
        Room.Prop(Cube,{0,150,286},{510,500,10},{0,0,0},Wall);

        // All props sit on the same 76 cm writing surface.
        Room.Prop(TEXT("/Game/Pryors/Environments/Interiors/SM_Desk"),{-65,188,38},{65,117,76},{0,-90,0},TEXT("/Game/Pryors/Art/Arrival/MI_metal"));
        Room.Prop(TEXT("/Game/Pryors/Equipment/PoliceFile/SM_PoliceFile"),{-68,191,78},{26,21,4},{0,8,0});
        Room.Prop(TEXT("/Game/Pryors/Art/Arrival/SM_Stamp"),{-61,166,80},{5,8,8},{0,17,0});
        Room.Prop(TEXT("/Game/Pryors/Environments/Interiors/SM_RecordsCabinet_File"),{-32,210,76.8},{16,29,1.6},{0,87,0});
        const TCHAR* Bag=TEXT("/Game/Pryors/Art/Tide/SM_TideBag");
        Room.Prop(Bag,{172,-35,115},{54,28,26});
        Room.Prop(Bag,{154,-35,75},{36,26,24});
        Room.Prop(TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfCamera"),{110,182,153},{23.49,14.6,10},{0,164,0});

        // Keep the live study usable during staggered content imports.
        const TCHAR* Kit=TEXT("/Game/Pryors/Art/Booking/Set/SM_CustodyKit");
        if (UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,Kit,nullptr,LOAD_NoWarn))
        {
            const FBox Bounds=Mesh->GetBoundingBox();
            // The imported kit shares the room origin and centimetre axes.
            Room.Prop(Kit,Bounds.GetCenter(),Bounds.GetSize());
        }
        else
        {
            Room.Prop(TEXT("/Game/Pryors/Environments/Farm/SM_Tripod"),{110,185,74},{64,64,148});
            Room.Prop(TEXT("/Game/Pryors/Environments/Cave/SM_CaveFloorLamp"),{146,112,112},{47,47,224},{0,-46,0});
        }
        return Room.Complete;
    }
}


