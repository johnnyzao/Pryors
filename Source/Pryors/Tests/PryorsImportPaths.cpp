#if WITH_EDITOR
#include "EditorFramework/AssetImportData.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/Package.h"
#include "UObject/UObjectHash.h"

// The Python import API also replaces the recorded hash and timestamp. Only
// normalize the path here. The caller owns backup, saving and verification.
namespace
{
    void NormalizeImportPaths(const TArray<FString>& Args)
    {
        if (Args.Num() != 1 || !Args[0].StartsWith(TEXT("/Game/Pryors/"))) return;
        UPackage* Package = FindPackage(nullptr, *Args[0]);
        if (!Package) return;
        const FString Assets = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Assets/"));
        TArray<UObject*> Objects;
        GetObjectsWithOuter(Package, Objects, true);
        for (UObject* Object : Objects)
        {
            UAssetImportData* Data = Cast<UAssetImportData>(Object);
            if (!Data) continue;
            const auto& Files = Data->GetSourceData().SourceFiles;
            for (int32 Index = 0; Index < Files.Num(); ++Index)
            {
                FString Path = Files[Index].RelativeFilename;
                FPaths::NormalizeFilename(Path);
                if (FPaths::IsRelative(Path)) continue;
                FPaths::RemoveDuplicateSlashes(Path);
                if (!FPaths::CollapseRelativeDirectories(Path) || !FPaths::FileExists(Path)) continue;
                if (!FPaths::IsUnderDirectory(Path, Assets))
                {
                    const FString Output = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("output/"));
                    FString Prefix, Suffix;
                    if (!FPaths::IsUnderDirectory(Path, Output)
                        || !Path.Split(TEXT("/Assets/"), &Prefix, &Suffix, ESearchCase::IgnoreCase, ESearchDir::FromEnd)) continue;
                    const FString Source = Assets / Suffix;
                    TArray<uint8> StagedBytes, SourceBytes;
                    if (!FPaths::IsUnderDirectory(Source, Assets)
                        || !FFileHelper::LoadFileToArray(StagedBytes, *Path) || StagedBytes.IsEmpty()
                        || !FFileHelper::LoadFileToArray(SourceBytes, *Source) || SourceBytes != StagedBytes) continue;
                    Path = Source;
                }
                Data->Modify();
                Data->UpdateFilenameOnly(Path, Index);
                Package->MarkPackageDirty();
                UE_LOG(LogTemp, Display, TEXT("PRYORS_IMPORT %s -> %s"), *Args[0], *Files[Index].RelativeFilename);
            }
        }
    }

    FAutoConsoleCommand NormalizeImports(TEXT("Pryors.NormalizeImportPaths"),
        TEXT("Normalize local source paths in a loaded project package without reimporting."),
        FConsoleCommandWithArgsDelegate::CreateStatic(&NormalizeImportPaths));
}
#endif
