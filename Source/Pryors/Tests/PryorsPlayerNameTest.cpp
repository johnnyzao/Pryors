#if !UE_BUILD_SHIPPING
#include "Identity/PryorsPlayerName.h"
#include "PryorsInventoryTypes.h"
#include "HAL/IConsoleManager.h"

namespace
{
    using PryorsInventory::EMode;
    using PryorsInventory::EZone;
    static_assert(uint8(EMode::Closed)==0 && uint8(EMode::Player)==1 && uint8(EMode::Loot)==2 &&
        uint8(EMode::Vehicle)==3 && uint8(EMode::Home)==4 && uint8(EMode::Fence)==5 && uint8(EMode::ArenaSafe)==6);
    static_assert(uint8(EZone::None)==0 && uint8(EZone::Pack)==1 && uint8(EZone::External)==2 &&
        uint8(EZone::Equipment)==3 && uint8(EZone::Hotbar)==4 && uint8(EZone::Action)==5 &&
        uint8(EZone::Pouch)==6 && uint8(EZone::Ground)==7 && uint8(EZone::Store)==8 && uint8(EZone::Card)==9);

    FAutoConsoleCommand PlayerNameTest(TEXT("Pryors.TestPlayerName"),TEXT("Check entry and network name rules."),
        FConsoleCommandDelegate::CreateLambda([]()
        {
            struct FCase { const TCHAR* Input; bool Entry; const TCHAR* Network; };
            const FCase Cases[]={
                {TEXT("Johnny"),true,TEXT("Johnny")},
                {TEXT("Jo"),false,TEXT("Player0042")},
                {TEXT("ABC"),true,TEXT("ABC")},
                {TEXT("ABCDEFGHIJKLMN"),true,TEXT("ABCDEFGHIJKLMN")},
                {TEXT("ABCDEFGHIJKLMNO"),false,TEXT("ABCDEFGHIJKLMN")},
                {TEXT("Johnny_01"),true,TEXT("Johnny_01")},
                {TEXT("Johnny-01"),true,TEXT("Johnny-01")},
                {TEXT("Johnny 01"),false,TEXT("Player0042")},
                {TEXT("  Jo_42  "),false,TEXT("Jo_42")},
                {TEXT(""),false,TEXT("Player0042")},
                {TEXT("Jos\u00e9"),false,FChar::IsAlnum(TCHAR(0xe9)) ? TEXT("Jos\u00e9") : TEXT("Player0042")},
                {TEXT(" Jo\u00e3o "),false,FChar::IsAlnum(TCHAR(0xe3)) ? TEXT("Jo\u00e3o") : TEXT("Player0042")},
                {TEXT("\u73a9\u5bb6"),false,TEXT("Player0042")}
            };
            for (const FCase& Example:Cases)
            {
                if (PryorsPlayerName::IsValidEntry(Example.Input)!=Example.Entry ||
                    PryorsPlayerName::Clean(Example.Input,42)!=Example.Network)
                {
                    UE_LOG(LogTemp,Error,TEXT("PRYORS_PLAYER_NAME FAIL input=[%s]"),Example.Input);
                    return;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("PRYORS_PLAYER_NAME PASS cases=%d"),int32(UE_ARRAY_COUNT(Cases)));
        }));
}
#endif
