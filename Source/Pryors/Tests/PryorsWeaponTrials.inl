// Inside PryorsFieldProbe::Run, after its authority guard, before bool bOk.
// The existing field key command opens K. Only row selection is accelerated.
if (Verb==TEXT("weaponTrial"))
{
    using namespace PryorsFieldGrid;
    using FMenu=FPryorsAdminMenu;
    const int32 Seq=FCString::Atoi(*Parts[0]);
    const int32 Design=Parts.Num()==4 ? FCString::Atoi(*Parts[2]) : INDEX_NONE;
    if (Design<9 || Design>12 || !WeaponDesigns::IsTrial(Design) || Parts[2]!=FString::FromInt(Design) ||
        World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone")) ||
        !Controller.IsLocalController() || !Controller.AdminMode() || !Controller.FieldReady() || Controller.FieldOpen())
    {
        State(Controller,*Runner,Seq,false);
        return;
    }
    const FString& Phase=Parts[3];
    const bool bEquip=Phase==TEXT("equip");
    constexpr int32 Sizes[]={6,50,60,200};
    constexpr uint8 Calibres[]={PistolAmmo,SMGAmmo,RifleAmmo,RifleAmmo};
    constexpr const TCHAR* Ids[]={TEXT("R38"),TEXT("T45"),TEXT("LB6"),TEXT("G200")};
    const FString ModelId=Ids[Design-9];
    const FString Expected=FString::Printf(TEXT("/Game/Pryors/Equipment/Weapons/%s/SM_%s"),*ModelId,*ModelId);
    const int32 Slot=Design==9 ? 1 : 0;
    const int32 Size=Sizes[Design-9];
    const uint8 Calibre=Calibres[Design-9];
    const auto& Art=WeaponDesigns::Designs[Design];
    auto& Menu=Controller.AdminMenu();
    int32 Matches=0,Row=INDEX_NONE;
    bool bAction=false;
    if (bEquip && Menu.bOpen && !Menu.bHeists && !Menu.bTyping)
    {
        Menu.Tab=FMenu::Weapons;
        Menu.Query.Reset();
        Menu.Filter();
        for (int32 I=0;I<Menu.Visible.Num();++I)
        {
            const auto& Entry=Menu.Items[Menu.Visible[I]];
            if (Entry.Kind!=FMenu::WeaponDesign || (Entry.Index&255)!=Design) continue;
            ++Matches;
            if (Entry.Index==(Design|(int32(LowestRarity(Design))<<8)) &&
                Entry.Name==Art.Name && Entry.AssetPath==Expected) Row=I;
        }
        const auto Tap=[&](const FKey& Key)
        {
            SendKey(Controller,*Client->Viewport,Key,true);
            SendKey(Controller,*Client->Viewport,Key,false);
        };
        if (Matches==3 && Row!=INDEX_NONE)
        {
            Menu.Row=Row;
            Tap(EKeys::Enter);
            bAction=Runner->Ammo()==Size && Runner->Reserve()>=Size;
        }
        if (Menu.bOpen) Tap(EKeys::Escape);
    }

    // Read the actual third-person component after the rig has ticked. Never load a model in this test.
    FString Mesh;
    bool bShown=false;
    for (auto* Part:TInlineComponentArray<UStaticMeshComponent*>(Runner))
        if (Part->GetFName()==TEXT("ShipyardRemote") && Part->GetStaticMesh())
        {
            Mesh=Part->GetStaticMesh()->GetPathName();
            bShown=Part->IsRegistered() && Part->IsVisible() && !Part->bHiddenInGame &&
                Part->GetAttachParent()==Runner->GetMesh();
        }
    if (Phase==TEXT("check"))
        bAction=bShown && Mesh==Expected+TEXT(".SM_")+ModelId && Runner->EquipUntil<=Runner->Clock() &&
            Runner->ReloadUntil<=Runner->Clock();

    const auto* Worn=FPryorsFieldProbeAccess::Equipment(Controller).FindByPredicate(
        [Slot](const FPryorsFieldItem& Item){return Item.Cell==Slot;});
    const bool bTrialOk=bAction && !Menu.bOpen && ModelId==Art.Id && Runner->DesignIndex()==Design &&
        !Runner->bHolstered && !Runner->Utility && int32(Runner->bCompact)==Slot &&
        Runner->Capacity()==Size && Runner->Ammo()>=0 && Runner->Ammo()<=Size &&
        AmmoOf(Design)==AmmoBase+Calibre && Worn && Worn->Kind==WeaponBase+Design &&
        Worn->Rarity==LowestRarity(Design) && (!bEquip || Worn->Loaded==Size) &&
        FPryorsFieldProbeAccess::Keys(Controller).Contains(Worn->Id);
    UE_LOG(LogTemp,Display,TEXT("WEAPON_TRIAL seq=%d phase=%s expected=%d ok=%d matches=%d row=%d menu=%d ")
        TEXT("design=%d slot=%d kind=%d rank=%d capacity=%d ammo=%d reserve=%d shown=%d mesh=%s status=%s"),
        Seq,*Phase,Design,int32(bTrialOk),Matches,Row,int32(Menu.bOpen),Runner->DesignIndex(),int32(Runner->bCompact),
        Worn ? int32(Worn->Kind) : -1,Worn ? int32(Worn->Rarity) : -1,Runner->Capacity(),Runner->Ammo(),
        Runner->Reserve(),int32(bShown),*Mesh,*Menu.Status);
    State(Controller,*Runner,Seq,bTrialOk);
    return;
}
