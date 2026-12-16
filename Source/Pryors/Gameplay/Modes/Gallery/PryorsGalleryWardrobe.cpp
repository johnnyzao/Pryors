#include "PryorsGallery.h"
#include "PryorsPeople.h"
#include "PryorsLook.h"
#include "PryorsWardrobe.h"
#include "Components/SkeletalMeshComponent.h"

bool APryorsGallery::Customizable() const
{
    return Items.IsValidIndex(Selected) && Items[Selected].Kind == EExhibit::Person &&
        PryorsLook::Supports(Items[Selected].Name);
}

void APryorsGallery::RememberLook()
{
    TArray<int32> State=Outfit;
    State.Append(FaceDraft);
    if (!DressHistory.IsEmpty() && DressHistory.Last()==State) return;
    if (DressHistory.Num()>=24) DressHistory.RemoveAt(0);
    DressHistory.Add(MoveTemp(State));
}
void APryorsGallery::UndoLook()
{
    if (DressHistory.IsEmpty()) return;
    const auto State=DressHistory.Pop();
    Outfit.Reset();
    FaceDraft.Reset();
    Outfit.Append(State.GetData(),PryorsWardrobe::SlotCount);
    FaceDraft.Append(State.GetData()+PryorsWardrobe::SlotCount,PryorsLook::FaceSlotCount);
    Status.Reset();
    PreviewDraft();
    FrameWardrobe();
}
int32 APryorsGallery::DressValue(int32 Id) const
{
    return Id==PryorsPeople::Shoes ? FaceDraft[PryorsPeople::ShoeField] : Outfit[Id];
}
void APryorsGallery::DressCategory(int32 Id)
{
    if (bFaceMode) FaceSlot=Id;
    else Slot=Id;
    Status.Reset();
    FrameWardrobe();
}
void APryorsGallery::OpenCollection(int32 Mode)
{
    bSets=Mode==2;
    const bool Face=Mode==1;
    const bool Toggle=Face!=bFaceMode;
    bFaceMode=Face;
    if (bSets) Slot=0;
    if (Toggle) PreviewDraft();
    Status.Reset();
    FrameWardrobe();
}

void APryorsGallery::FrameWardrobe()
{
    const double Height = FMath::Max(150., Items[Selected].Height);
    if (bFaceMode)
    {
        const bool Human=PryorsPeople::Supports(Items[Selected].Name);
        Lift=Height*(Human ? .829 : .835);
        Zoom=Human ? .206 : .282;
        Yaw=Human ? -3 : 10;
        Pitch=Human ? -4.5 : 2;
        return;
    }
    const double FrameFocus[] = {.475, .827, .696, .70, .49, .113};
    const double DetailZoom[] = {.812, .365, .50, .495, .395, .335};
    static_assert(UE_ARRAY_COUNT(FrameFocus)==PryorsPeople::Shoes+1 && UE_ARRAY_COUNT(DetailZoom)==PryorsPeople::Shoes+1);
    Lift = Height * FrameFocus[Slot];
    Zoom = DetailZoom[Slot];
    Yaw = Slot == 3 ? 195. : 17.;
    if (Slot==2 && (Outfit[2]==2 || Outfit[2]==4))
    {
        Lift=Height*.865;
        Zoom=.265;
        Yaw=Outfit[2]==4 ? 65. : 40.;
    }
    Pitch = Slot == 0 ? 3. : 2.;
}

void APryorsGallery::PreviewDraft(int32 ChangedSlot)
{
    auto* Skin=Display[0]->FindComponentByClass<USkeletalMeshComponent>();
    TArray<int32> Visible=Outfit;
    if (bFaceMode)
    {
        Visible[1]=0;
        if (PryorsPeople::Supports(Items[Selected].Name)) Visible[2]=Visible[3]=0;
        else if (Visible[2]==2 || Visible[2]==4) Visible[2]=0;
    }
    if (PryorsWardrobe::ChangesBody(ChangedSlot))
        PryorsLook::PreviewFace(Skin, Items[Selected].Name, Visible, FaceDraft);
    PryorsWardrobe::Apply(Skin, Visible, ChangedSlot);
}

void APryorsGallery::ChooseFace(int32 Category,int32 Choice)
{
    if (!bFitting || !bFaceMode || Display.IsEmpty() || !FaceDraft.IsValidIndex(Category)) return;
    FaceSlot=Category;
    if (Choice<0 || Choice>=PryorsPeople::Limit(Items[Selected].Name,Category) || FaceDraft[Category]==Choice) return;
    RememberLook();
    FaceDraft[Category]=Choice;
    Status.Reset();
    PreviewDraft(0);
}

void APryorsGallery::DressChoice(int32 InSlot, int32 Choice)
{
    if (bFitting && InSlot==PryorsPeople::Shoes && PryorsPeople::Supports(Items[Selected].Name))
    {
        if (Choice<0 || Choice>=PryorsLook::FaceChoiceCount || DressValue(InSlot)==Choice) return;
        RememberLook();
        FaceDraft[PryorsPeople::ShoeField]=Choice;
        PreviewDraft(0);
        Status.Reset();
        return;
    }
    if (!bFitting || !Outfit.IsValidIndex(InSlot) || Choice < 0 || Choice >= PryorsWardrobe::Count(InSlot)) return;
    if (Slot != InSlot)
    {
        Slot = InSlot;
        FrameWardrobe();
    }
    if (Outfit[Slot] == Choice || Display.IsEmpty()) return;
    RememberLook();
    Outfit[Slot] = Choice;
    if (Slot==2) FrameWardrobe();
    Status.Reset();
    PreviewDraft(Slot);
}

void APryorsGallery::DressPreset(int32 Preset)
{
    if (!bFitting || Display.IsEmpty()) return;
    TArray<int32> Values = PryorsWardrobe::Preset(Preset);
    if (Values.IsEmpty()) return;
    RememberLook();
    Outfit = MoveTemp(Values);
    Slot = 0;
    Status.Reset();
    FrameWardrobe();
    PreviewDraft();
}

void APryorsGallery::Dress(FKey Key)
{
    if (!Customizable() || Display.IsEmpty()) return;
    auto* Skin = Display[0]->FindComponentByClass<USkeletalMeshComponent>();
    if (!Skin) return;
    const FString& Name = Items[Selected].Name;
    if (!bFitting)
    {
        bFitting = true;
        bSets=false;
        DressHistory.Reset();
        bFaceMode = PryorsPeople::Supports(Name);
        FaceSlot = bFaceMode ? PryorsPeople::Shape : 0;
        FaceDraft = SavedFace = PryorsLook::ReadFace(Name);
        Slot = 0;
        Status.Reset();
        SavedOutfit = PryorsLook::Read(Name);
        EquippedAvatar = PryorsLook::Active();
        Outfit = SavedOutfit;
        if (bFaceMode) PreviewDraft();
        FrameWardrobe();
        return;
    }

    if (Key == EKeys::Enter)
    {
        if (!PryorsLook::SaveProfile(Name, Outfit, FaceDraft))
        {
            Status = TEXT("Could not save the look");
            return;
        }
        SavedOutfit = Outfit;
        SavedFace = FaceDraft;
        EquippedAvatar = Name;
        if (bFaceMode) { bFaceMode=false; PreviewDraft(1); }
        Status = TEXT("Saved · equipped in solo");
        bFitting = false;
    }
    else if (Key == EKeys::Escape || Key == EKeys::RightMouseButton || Key == EKeys::V)
    {
        Outfit = SavedOutfit;
        FaceDraft = SavedFace;
        PryorsLook::Apply(Skin, Name, Outfit);
        bFitting = false;
        Status.Reset();
    }
    else if (Key == EKeys::Tab)
    {
        OpenCollection(bFaceMode ? 0 : 1);
    }
    else if (Key==EKeys::Z) UndoLook();
    else if (Key==EKeys::C) OpenCollection(bSets ? 0 : 2);
    else if (bSets && (Key==EKeys::Right || Key==EKeys::Left))
    {
        const int32 Count=PryorsWardrobe::PresetCount();
        int32 Index=0;
        while (Index<Count && PryorsWardrobe::Preset(Index)!=Outfit) ++Index;
        DressPreset(Index==Count ? 0 : (Index+Count+(Key==EKeys::Right ? 1 : -1))%Count);
    }
    else if (bFaceMode)
    {
        const bool Human=PryorsPeople::Supports(Name);
        const int32 Rows=Human ? PryorsPeople::FaceRows : PryorsLook::FaceSlotCount;
        const int32 N=PryorsPeople::Limit(Name,FaceSlot);
        if (Key==EKeys::Up || Key==EKeys::Down)
        {
            const int32 Delta=Key==EKeys::Up ? -1 : 1;
            if (Human)
            {
                static constexpr int32 Order[]={PryorsPeople::Shape,1,0,2,3,PryorsPeople::Style};
                int32 Pos=0;
                while (Pos<5 && Order[Pos]!=FaceSlot) ++Pos;
                FaceSlot=Order[(Pos+6+Delta)%6];
            }
            else FaceSlot=(FaceSlot+Rows+Delta)%Rows;
        }
        else if (Key==EKeys::Left || Key==EKeys::Right)
            ChooseFace(FaceSlot,(FaceDraft[FaceSlot]+N+(Key==EKeys::Left ? -1 : 1))%N);
        else if (Key==EKeys::BackSpace)
        {
            RememberLook();
            for (int32 I=0;I<Rows;++I) FaceDraft[I]=0;
            if (Human) { FaceDraft[PryorsPeople::Shape]=PryorsPeople::Neutral; FaceDraft[PryorsPeople::Style]=0; }
            PreviewDraft(0);
            Status.Reset();
        }
    }
    else if (Key == EKeys::Up || Key == EKeys::Down)
    {
        const int32 N=PryorsWardrobe::SlotCount+(PryorsPeople::Supports(Name)?1:0);
        bSets=false;
        DressCategory((Slot+N+(Key==EKeys::Up?-1:1))%N);
    }
    else if (Key == EKeys::Left || Key == EKeys::Right)
    {
        const int32 Count=Slot==PryorsPeople::Shoes ? PryorsLook::FaceChoiceCount : PryorsWardrobe::Count(Slot);
        DressChoice(Slot, (DressValue(Slot) + Count + (Key == EKeys::Left ? -1 : 1)) % Count);
    }
    else if (Key == EKeys::BackSpace)
    {
        RememberLook();
        if (PryorsPeople::Supports(Name)) FaceDraft[PryorsPeople::ShoeField]=0;
        Outfit.Init(0, PryorsWardrobe::SlotCount);
        PreviewDraft();
        Status.Reset();
    }
    else if (Key == EKeys::One || Key == EKeys::Two || Key == EKeys::Three)
    {
        DressPreset(Key == EKeys::One ? 0 : Key == EKeys::Two ? 1 : 2);
    }

    if (!bFitting)
    {
        Lift = Items[Selected].Height * .5;
        Zoom = 1.;
        Pitch = 12.;
        Yaw = 0.;
    }
}
