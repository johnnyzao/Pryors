#pragma once
#include "CoreMinimal.h"
#include "PryorsGuildEmblem.h"
#include "PryorsSettings.h"

class APlayerController;
class APryorsCharacter;
class APryorsPlayerState;
namespace PryorsHUDCanvas { struct FHUDShapes; }

// Street stencil nametags over the other players (approved study: .runtime/previews/pryors-nametags-02).
// Without aim each visible player shows a dot: green for a friend, red for any enemy, in the Bay too.
// The crosshair on a player stamps its guild emblem, tag and name ("Carimbo"), one name at a time.
namespace PryorsNametags
{
    enum EVision : int32 { Normal, Protanopia, Deuteranopia, Tritanopia, VisionCount };

    struct FPrefs
    {
        int32 Vision=Normal;
        FColor Friend=FColor(0xB8,0xF2,0x5A), Enemy=FColor(0xFF,0x3D,0x4D);
        bool bNames=true;
        // The player's own guild until the guild service carries the emblem (Docs/Guilds.md).
        bool bGuild=true;
        PryorsGuildEmblem::FDesign Guild;
    };

    const FPrefs& Prefs();
    void Save(const FPrefs& Next);
    // Friend and enemy colours of a colour vision preset.
    void Preset(int32 Vision,FColor& Friend,FColor& Enemy);
    const TCHAR* VisionName(int32 Vision);
    extern const FColor FriendSwatches[4], EnemySwatches[4];

    void Draw(const PryorsHUDCanvas::FHUDShapes& B,APlayerController& PC,APryorsCharacter& Self);
    // Player names: 3 to 14 letters, numbers, _ or - (the same rule as Services/Guilds validAlias).
    enum : int32 { MinName=3, MaxName=14 };
    FString CleanName(const FString& Wanted,int32 PlayerId);
    // TestZone bots: a random street name and, five times in six, a random guild (server only).
    void DressBot(APryorsPlayerState& Bot);
    // Network check driven by -PryorsNametagTest (Tests/PryorsNametagTest.cpp).
    void TestTick(APlayerController& PC,APryorsCharacter& Self);
    // What the last frame drew, read by the tests: dots per player and the stamped name.
    struct FFrame { TMap<const APryorsCharacter*,float> Dots; const APryorsCharacter* Named=nullptr; };
    extern FFrame LastFrame;

    // Rows of Settings → General → Nametags and Guild emblem (PryorsSettingsPanel).
    inline bool Owns(EPryorsSetting S) { return S>=EPryorsSetting::NametagNames && S<=EPryorsSetting::GuildColor; }
    const TCHAR* Label(EPryorsSetting S);
    bool Enabled(EPryorsSetting S);
    FString Text(EPryorsSetting S);
    bool AtLimit(EPryorsSetting S,int32 Direction);
    // Position of the value on its list and the last position. INDEX_NONE for a colour outside the list.
    bool Range(EPryorsSetting S,int32& Index,int32& Last);
    // Direction 0 on the Guild row pastes a CLA1 code from the clipboard.
    bool Step(EPryorsSetting S,int32 Direction);
    // Colour of the Friend and Enemy rows.
    FLinearColor Swatch(EPryorsSetting S);
}
