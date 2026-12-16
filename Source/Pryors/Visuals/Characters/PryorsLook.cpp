#include "PryorsLook.h"
#include "PryorsPeople.h"
#include "PryorsRunnerAppearance.h"
#include "PryorsWardrobe.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"

namespace
{
    const TCHAR* const SkinTints[] = {TEXT("F0B798"), TEXT("F8D5B6"), TEXT("E9BD98"),
        TEXT("F1AEA2"), TEXT("DFA684"), TEXT("FADECF")};
    const TCHAR* const HairTints[] = {TEXT("855739"), TEXT("B5A483"), TEXT("654032"),
        TEXT("B55B38"), TEXT("DAAC60"), TEXT("A8A3A1")};
    static_assert(UE_ARRAY_COUNT(SkinTints) == PryorsLook::FaceChoiceCount);
    static_assert(UE_ARRAY_COUNT(HairTints) == PryorsLook::FaceChoiceCount);

    FString ProfileFile()
    {
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("WardrobeTest")))
        {
            FString GalleryLogFile;
            FParse::Value(FCommandLine::Get(),TEXT("abslog="),GalleryLogFile);
            return (GalleryLogFile.IsEmpty() ? FPaths::ProjectSavedDir() : FPaths::GetPath(GalleryLogFile))/TEXT("GalleryTest.ini");
        }
#endif
        return FPaths::ProjectSavedDir()/TEXT("Mostruario.ini");
    }

    bool WriteProfile(FConfigFile& Profile,const FString& File)
    {
        // Live sessions use -multiprocess, where FConfigFile::Write can report
        // success without writing. Serialize only our standalone wardrobe profile.
        FString Data;
        Profile.WriteToString(Data,File);
        return !Data.IsEmpty() && FFileHelper::SaveStringToFile(Data,*File,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }

    // Keep the old sections intact until a first save under the approved avatar.
    FString StoredSection(const FConfigFile& Profile,const FString& Name)
    {
        FString Old;
        Profile.GetString(TEXT("Avatar"), TEXT("Active"), Old);
        return PryorsPeople::Supports(Name) && (Old==TEXT("Duarte") || Old==TEXT("Leonor")) ? Old : Name;
    }

    TArray<int32> ReadOutfit(const FConfigFile& Profile, const FString& Name)
    {
        TArray<int32> Values;
        Values.Init(0, PryorsWardrobe::SlotCount);
        for (int32 Slot = 0; Slot < Values.Num(); ++Slot)
        {
            Profile.GetInt(*(Name+TEXT(".Cais")), *FString::FromInt(Slot), Values[Slot]);
            Values[Slot] = FMath::Clamp(Values[Slot], 0, PryorsWardrobe::Count(Slot) - 1);
        }
        return Values;
    }

    FString FaceSection(const FString& Name)
    {
        return Name + TEXT(".Face");
    }

    TArray<int32> ReadIdentity(const FConfigFile& Profile, const FString& Name)
    {
        const FString Section = FaceSection(StoredSection(Profile,Name));
        TArray<int32> Face;
        Face.Init(0, PryorsLook::FaceSlotCount);
        for (int32 Slot = 0; Slot < Face.Num(); ++Slot)
        {
            const bool Morph=PryorsPeople::Supports(Name) && Slot==PryorsPeople::Shape;
            if (Morph) Face[Slot]=PryorsPeople::Neutral;
            const FString Key=Morph ? FString(TEXT("Rosto")) : FString::FromInt(Slot);
            Profile.GetInt(*Section,*Key,Face[Slot]);
            Face[Slot]=FMath::Clamp(Face[Slot],0,PryorsPeople::Limit(Name,Slot)-1);
        }
        return Face;
    }

    bool SetFace(FConfigFile& Profile, const FString& Name, const TArray<int32>& Face)
    {
        if (Face.Num() != PryorsLook::FaceSlotCount) return false;
        const FString Section = FaceSection(Name);
        for (int32 Slot = 0; Slot < Face.Num(); ++Slot)
        {
            if (Face[Slot]<0 || Face[Slot]>=PryorsPeople::Limit(Name,Slot)) return false;
            const bool Morph=PryorsPeople::Supports(Name) && Slot==PryorsPeople::Shape;
            const FString Key=Morph ? FString(TEXT("Rosto")) : FString::FromInt(Slot);
            Profile.SetString(*Section,*Key,*FString::FromInt(Face[Slot]));
        }
        return true;
    }

    bool SetOutfit(FConfigFile& Profile, const FString& Name, const TArray<int32>& Values)
    {
        if (Values.Num() != PryorsWardrobe::SlotCount) return false;
        Profile.SetString(TEXT("Avatar"), TEXT("Active"), *Name);
        for (int32 Slot = 0; Slot < Values.Num(); ++Slot)
        {
            if (Values[Slot] < 0 || Values[Slot] >= PryorsWardrobe::Count(Slot)) return false;
            Profile.SetString(*(Name+TEXT(".Cais")), *FString::FromInt(Slot), *FString::FromInt(Values[Slot]));
        }
        return true;
    }
}

bool PryorsLook::Supports(const FString& Name)
{
    return PryorsPeople::Supports(Name);
}

FString PryorsLook::Active()
{
    return PryorsPeople::Avatar;
}

TArray<int32> PryorsLook::Read(const FString& Name)
{
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    return ReadOutfit(Profile, Name);
}

bool PryorsLook::Save(const FString& Name, const TArray<int32>& Values)
{
    if (!Supports(Name)) return false;
    const FString File = ProfileFile();
    FConfigFile Profile;
    Profile.Read(File);
    return SetOutfit(Profile, Name, Values) && WriteProfile(Profile,File);
}

TArray<int32> PryorsLook::ReadFace(const FString& Name)
{
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    return ReadIdentity(Profile, Name);
}

bool PryorsLook::SaveFace(const FString& Name, const TArray<int32>& Face)
{
    if (!Supports(Name)) return false;
    const FString File = ProfileFile();
    FConfigFile Profile;
    Profile.Read(File);
    return SetFace(Profile, Name, Face) && WriteProfile(Profile,File);
}

bool PryorsLook::SaveProfile(const FString& Name, const TArray<int32>& Values, const TArray<int32>& Face)
{
    if (!Supports(Name)) return false;
    const FString File = ProfileFile();
    FConfigFile Profile;
    Profile.Read(File);
    return SetOutfit(Profile, Name, Values) && SetFace(Profile, Name, Face) && WriteProfile(Profile,File);
}

FLinearColor PryorsLook::FaceColor(int32 Slot, int32 Choice)
{
    if (Choice >= 0 && Choice < FaceChoiceCount)
    {
        if (Slot == 1) return FLinearColor(FColor::FromHex(SkinTints[Choice]));
        if (Slot == 3) return FLinearColor(FColor::FromHex(HairTints[Choice]));
    }
    return FLinearColor::Transparent;
}

void PryorsLook::PreviewFace(USkeletalMeshComponent* Skin, const FString& Name, const TArray<int32>& Values,
    const TArray<int32>& Face)
{
    if (!IsValid(Skin) || !Supports(Name) || Values.Num() != PryorsWardrobe::SlotCount) return;
    PryorsRunnerAppearance::Apply(*Skin, false, false, false, 0, Values, Face);
}

void PryorsLook::Apply(USkeletalMeshComponent* Skin, const FString& Name, const TArray<int32>& Values,
    int32 ChangedSlot)
{
    if (!IsValid(Skin) || !Supports(Name) || Values.Num() != PryorsWardrobe::SlotCount) return;
    if (PryorsWardrobe::ChangesBody(ChangedSlot))
    {
        PreviewFace(Skin, Name, Values, ReadFace(Name));
    }
    PryorsWardrobe::Apply(Skin, Values, ChangedSlot);
}

void PryorsLook::Restore(USkeletalMeshComponent* Skin, const FString& Name)
{
    if (Supports(Name)) Apply(Skin, Name, Read(Name));
}

TArray<int32> PryorsLook::EquipSolo(USkeletalMeshComponent* Skin, USkeletalMeshComponent* Arms, TArray<int32>& Face)
{
    Face.Reset();
    FConfigFile Profile;
    Profile.Read(ProfileFile());
    const FString Name = Active();
    if (!Skin || !PryorsPeople::IsHuman(*Skin)) return {};
    TArray<int32> Values = ReadOutfit(Profile, Name);
    // The city grants backpacks through inventory, independently of fitting.
    if (Values.IsValidIndex(3)) Values[3]=0;
    Face = ReadIdentity(Profile, Name);
    PryorsWardrobe::Apply(Skin, Values);
    return Values;
}
