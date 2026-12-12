#include "PryLook.h"
#include "PryPeople.h"
#include "PryRunnerAppearance.h"
#include "PryWardrobe.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

namespace
{
    const TCHAR* const FaceChoices[PryLook::FaceSlotCount][PryLook::FaceChoiceCount] = {
        {TEXT("Natural"), TEXT("Estreito"), TEXT("Quadrado"), TEXT("Redondo"), TEXT("Angular"), TEXT("Comprido")},
        {TEXT("Pêssego"), TEXT("Marfim"), TEXT("Areia"), TEXT("Rosado"), TEXT("Mel claro"), TEXT("Porcelana")},
        {TEXT("Original"), TEXT("Rapado"), TEXT("Curto"), TEXT("Risca ao lado"), TEXT("Coque"), TEXT("Rabo de cavalo")},
        {TEXT("Avelã"), TEXT("Louro cinza"), TEXT("Castanho"), TEXT("Cobre"), TEXT("Louro"), TEXT("Grisalho")},
        {TEXT("Barbeado"), TEXT("Por fazer"), TEXT("Bigode"), TEXT("Pêra"), TEXT("Barba curta"), TEXT("Barba cheia")},
        {TEXT("Sem marcas"), TEXT("Corte na sobrancelha"), TEXT("Cicatriz na face"), TEXT("Sinal"), TEXT("Sardas"), TEXT("Tatuagem da maré")}
    };
    const TCHAR* const SkinTints[] = {TEXT("F0B798"), TEXT("F8D5B6"), TEXT("E9BD98"),
        TEXT("F1AEA2"), TEXT("DFA684"), TEXT("FADECF")};
    const TCHAR* const HairTints[] = {TEXT("855739"), TEXT("B5A483"), TEXT("654032"),
        TEXT("B55B38"), TEXT("DAAC60"), TEXT("A8A3A1")};
    static_assert(UE_ARRAY_COUNT(SkinTints) == PryLook::FaceChoiceCount);
    static_assert(UE_ARRAY_COUNT(HairTints) == PryLook::FaceChoiceCount);

    FString ProfileFile()
    {
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("GalleryTest")))
        {
            FString GalleryLogFile;
            FParse::Value(FCommandLine::Get(),TEXT("abslog="),GalleryLogFile);
            return (GalleryLogFile.IsEmpty() ? FPaths::ProjectSavedDir() : FPaths::GetPath(GalleryLogFile))/TEXT("GalleryTest.ini");
        }
#endif
        return FPaths::ProjectSavedDir()/TEXT("Mostruario.ini");
    }

    FString ActiveAvatar(const FConfigFile& Profile)
    {
        FString Name;
        Profile.GetString(TEXT("Avatar"), TEXT("Active"), Name);
        return PryLook::Supports(Name) ? Name : FString();
    }

    TArray<int32> ReadOutfit(const FConfigFile& Profile, const FString& Name)
    {
        TArray<int32> Values;
        Values.Init(0, PryWardrobe::SlotCount);
        for (int32 Slot = 0; Slot < Values.Num(); ++Slot)
        {
            Profile.GetInt(*Name, *FString::FromInt(Slot), Values[Slot]);
            Values[Slot] = FMath::Clamp(Values[Slot], 0, PryWardrobe::Count(Slot) - 1);
        }
        return Values;
    }

    FString FaceSection(const FString& Name)
    {
        return Name + TEXT(".Face");
    }

    TArray<int32> ReadIdentity(const FConfigFile& Profile, const FString& Name)
    {
        const FString Section = FaceSection(Name);
        TArray<int32> Face;
        Face.Init(0, PryLook::FaceSlotCount);
        for (int32 Slot = 0; Slot < Face.Num(); ++Slot)
        {
            const bool Morph=PryPeople::Supports(Name) && Slot==PryPeople::Shape;
            if (Morph) Face[Slot]=PryPeople::Neutral;
            const FString Key=Morph ? FString(TEXT("Rosto")) : FString::FromInt(Slot);
            Profile.GetInt(*Section,*Key,Face[Slot]);
            Face[Slot]=FMath::Clamp(Face[Slot],0,PryPeople::Limit(Name,Slot)-1);
        }
        return Face;
    }

    bool SetFace(FConfigFile& Profile, const FString& Name, const TArray<int32>& Face)
    {
        if (Face.Num() != PryLook::FaceSlotCount) return false;
        const FString Section = FaceSection(Name);
        for (int32 Slot = 0; Slot < Face.Num(); ++Slot)
        {
            if (Face[Slot]<0 || Face[Slot]>=PryPeople::Limit(Name,Slot)) return false;
            const bool Morph=PryPeople::Supports(Name) && Slot==PryPeople::Shape;
            const FString Key=Morph ? FString(TEXT("Rosto")) : FString::FromInt(Slot);
            Profile.SetString(*Section,*Key,*FString::FromInt(Face[Slot]));
        }
        return true;
    }

    bool SetOutfit(FConfigFile& Profile, const FString& Name, const TArray<int32>& Values)
    {
        if (Values.Num() != PryWardrobe::SlotCount) return false;
        Profile.SetString(TEXT("Avatar"), TEXT("Active"), *Name);
        for (int32 Slot = 0; Slot < Values.Num(); ++Slot)
        {
            if (Values[Slot] < 0 || Values[Slot] >= PryWardrobe::Count(Slot)) return false;
            Profile.SetString(*Name, *FString::FromInt(Slot), *FString::FromInt(Values[Slot]));
        }
        return true;
    }
}

bool PryLook::Supports(const FString& Name)
{
    return Name == TEXT("Manny") || Name == TEXT("Quinn") || PryPeople::Supports(Name);
}

FString PryLook::Active()
{
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    return ActiveAvatar(Profile);
}

TArray<int32> PryLook::Read(const FString& Name)
{
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    return ReadOutfit(Profile, Name);
}

bool PryLook::Save(const FString& Name, const TArray<int32>& Values)
{
    if (!Supports(Name)) return false;
    const FString File = ProfileFile();
    FConfigFile Profile;
    Profile.Read(File);
    return SetOutfit(Profile, Name, Values) && Profile.Write(File);
}

TArray<int32> PryLook::ReadFace(const FString& Name)
{
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    return ReadIdentity(Profile, Name);
}

bool PryLook::SaveFace(const FString& Name, const TArray<int32>& Face)
{
    if (!Supports(Name)) return false;
    const FString File = ProfileFile();
    FConfigFile Profile;
    Profile.Read(File);
    return SetFace(Profile, Name, Face) && Profile.Write(File);
}

bool PryLook::SaveProfile(const FString& Name, const TArray<int32>& Values, const TArray<int32>& Face)
{
    if (!Supports(Name)) return false;
    const FString File = ProfileFile();
    FConfigFile Profile;
    Profile.Read(File);
    return SetOutfit(Profile, Name, Values) && SetFace(Profile, Name, Face) && Profile.Write(File);
}

FString PryLook::FaceChoice(int32 Slot, int32 Choice)
{
    return Slot >= 0 && Slot < FaceSlotCount && Choice >= 0 && Choice < FaceChoiceCount
        ? FString(FaceChoices[Slot][Choice]) : FString();
}

FLinearColor PryLook::FaceColor(int32 Slot, int32 Choice)
{
    if (Choice >= 0 && Choice < FaceChoiceCount)
    {
        if (Slot == 1) return FLinearColor(FColor::FromHex(SkinTints[Choice]));
        if (Slot == 3) return FLinearColor(FColor::FromHex(HairTints[Choice]));
    }
    return FLinearColor::Transparent;
}

void PryLook::PreviewFace(USkeletalMeshComponent* Skin, const FString& Name, const TArray<int32>& Values,
    const TArray<int32>& Face)
{
    if (!IsValid(Skin) || !Supports(Name) || Values.Num() != PryWardrobe::SlotCount) return;
    const bool bQuinn = Name == TEXT("Quinn");
    PryRunnerAppearance::Apply(*Skin, false, false, bQuinn, bQuinn ? 1 : 0, Values, Face);
}

void PryLook::Apply(USkeletalMeshComponent* Skin, const FString& Name, const TArray<int32>& Values,
    int32 ChangedSlot)
{
    if (!IsValid(Skin) || !Supports(Name) || Values.Num() != PryWardrobe::SlotCount) return;
    if (PryWardrobe::ChangesBody(ChangedSlot))
    {
        PreviewFace(Skin, Name, Values, ReadFace(Name));
    }
    PryWardrobe::Apply(Skin, Values, ChangedSlot);
}

void PryLook::Restore(USkeletalMeshComponent* Skin, const FString& Name)
{
    if (Supports(Name)) Apply(Skin, Name, Read(Name));
}

TArray<int32> PryLook::EquipSolo(USkeletalMeshComponent* Skin, USkeletalMeshComponent* Arms, TArray<int32>& Face)
{
    Face.Reset();
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    const FString Name = ActiveAvatar(Profile);
    if (Name.IsEmpty()) return {};
    if (PryPeople::Supports(Name))
    {
        auto* Human=LoadObject<USkeletalMesh>(nullptr,*PryPeople::Path(Name));
        if (!Human) return {};
        auto* const Physics=Skin->GetPhysicsAsset();
        Skin->SetSkeletalMesh(Human);
        if (Physics) Skin->SetPhysicsAsset(Physics,true);
    }
    else if (Name == TEXT("Quinn"))
    {
        auto* Mesh = LoadObject<USkeletalMesh>(nullptr,
            TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"));
        if (!Mesh) return {};
        Skin->SetSkeletalMesh(Mesh);
        Arms->SetSkeletalMesh(Mesh);
        Arms->HideBoneByName(TEXT("neck_01"), PBO_None);
        Arms->HideBoneByName(TEXT("thigh_l"), PBO_None);
        Arms->HideBoneByName(TEXT("thigh_r"), PBO_None);
    }
    TArray<int32> Values = ReadOutfit(Profile, Name);
    // The legacy mannequin fitting room does not grant equipment in the city.
    if (Values.IsValidIndex(3)) Values[3]=0;
    Face = ReadIdentity(Profile, Name);
    PryWardrobe::Apply(Skin, Values);
    return Values;
}
