#pragma once

#include "CoreMinimal.h"
#include "PryorsKeys.h"
#include "PryorsSettings.h"
#include "PryorsCrosshairPage.h"
#include "PryorsSettingsPlane.h"

// The Settings page shared by the main menu and the match (Esc): what is chosen and what the keys and the mouse do.
// Positions are units of the panel (PryorsSettingsPlane). PryorsSettingsBoard draws it.
namespace PryorsSettingsPanel
{
    using PryorsSettingsPlane::FControl;

    enum class EContext : uint8 { Menu, Match };
    enum class EResult : uint8 { None, Moved, Changed, Slid, Back, ExitToMenu };

    inline constexpr int32 SettingCount=PryorsSettings::Count;
    inline constexpr EPryorsSetting General[SettingCount]={
        EPryorsSetting::Volume,EPryorsSetting::Sensitivity,EPryorsSetting::Fov,
        EPryorsSetting::Confirmation,EPryorsSetting::AimBehavior,
        EPryorsSetting::Environment,EPryorsSetting::Weapons,EPryorsSetting::Impacts,
        EPryorsSetting::Eliminations,EPryorsSetting::Effects,EPryorsSetting::Interface,EPryorsSetting::Shoulder,
        EPryorsSetting::Resolution,EPryorsSetting::Borderless,
        EPryorsSetting::VSync,
        EPryorsSetting::FrameCap,
        EPryorsSetting::RenderScale,
        EPryorsSetting::HudScale,
        EPryorsSetting::Preset,
        EPryorsSetting::Texture,
        EPryorsSetting::Shadow,
        EPryorsSetting::ViewDistance,
        EPryorsSetting::Reflection,
        EPryorsSetting::Shading,
        EPryorsSetting::VisualEffect,
        EPryorsSetting::Foliage,
        EPryorsSetting::PostProcessing,
        EPryorsSetting::AntiAliasing,
        EPryorsSetting::Method,
        EPryorsSetting::Sharpness,
        EPryorsSetting::Blur,
        EPryorsSetting::Bloom,
        EPryorsSetting::Dof,
        EPryorsSetting::Anisotropy,
        EPryorsSetting::AutoReload,
        EPryorsSetting::Language,
        EPryorsSetting::NametagNames,
        EPryorsSetting::ColorVision,
        EPryorsSetting::FriendColor,
        EPryorsSetting::EnemyColor,
        EPryorsSetting::Guild,
        EPryorsSetting::GuildShape,
        EPryorsSetting::GuildSymbol,
        EPryorsSetting::GuildAccent,
        EPryorsSetting::GuildColor,
        EPryorsSetting::ScopeSensitivity,EPryorsSetting::ConfirmDelete,
        EPryorsSetting::Statistics,EPryorsSetting::Music,
        EPryorsSetting::DrivingCrosshair,EPryorsSetting::AdsSensitivity,
        EPryorsSetting::VisualSoundEffects,
        EPryorsSetting::MapRange, EPryorsSetting::MapSize, EPryorsSetting::MapOpacity, EPryorsSetting::MapRotation, EPryorsSetting::MapCenter, EPryorsSetting::MapLocations, EPryorsSetting::MapVisible, EPryorsSetting::MapReset, EPryorsSetting::CustomCursor
    };

    enum class EPage : uint8 { General, Graphics, Controls, Audio, Keys, Crosshair, Count };
    inline FBox2D SectionArea(EPage Page)
    {
        using namespace PryorsSettingsPlane;
        return Box(186,BreakerTop+BreakerStep*int32(Page)-52,290,104);
    }
    const TCHAR* SectionName(EPage Page);

    // The sheet of the keys: four parts, two at a time in the menu and one in the match.
    // First..Last index into the display order (KeyAction / KeyOrder), not EPryorsAction directly.
    struct FKeyPart { const TCHAR* Name; int32 First,Last; };
    inline constexpr int32 KeyParts=4;
    const FKeyPart& KeyPart(int32 Part);
    EPryorsAction KeyAction(int32 OrderIndex);
    int32 KeyOrder(EPryorsAction Action);

    // A key and what it does, written at the foot of the sheet. It also answers to the mouse.
    struct FPrompt { FString Key,Text; FKey Does; FBox2D Area=FBox2D(ForceInit); };
    struct FFooter
    {
        FString Line;
        float Px=19.5f;
        FVector2D At=FVector2D::ZeroVector;     // left end, on the middle of the capitals
        TArray<FPrompt> Prompts;
    };

    struct FPanel
    {
        EContext Context=EContext::Menu;
        EPage Page=EPage::General;
        uint8 VideoGroup=0;             // group of the page, on any page that has them
        int32 Row=0;
        bool bQuit=false;               // the breaker that leaves the match is selected
        bool bLeaving=false;            // and it has been switched off
        PryorsKeys::FEditor Keys;
        int32 KeyPage=0;
        bool bResetPrompt=false;
        PryorsCrosshairPage::FEditor Crosshair;

        bool InMatch() const { return Context==EContext::Match; }
        bool OnKeys() const { return Page==EPage::Keys; }
        bool OnCrosshair() const { return Page==EPage::Crosshair; }
        void Select(EPage InPage);
        void Open(EContext InContext);
        int32 Count() const;
        bool ExitSelected() const { return bQuit; }

        // Applies a general preference: the rows follow General. Direction 0 on Guild pastes a code.
        using FStep=TFunctionRef<bool(int32 Row,int32 Direction)>;
        // Sets a continuous value to a 0..1 position along its range.
        using FSlide=TFunctionRef<bool(int32 Row,float Fraction)>;
        int32 DragRow=INDEX_NONE;
        bool Dragging() const { return DragRow!=INDEX_NONE || Crosshair.Drag!=INDEX_NONE; }
        // Ends the drag and writes the value to the settings file.
        EResult Release();
        EResult Input(const FKey& Key,bool bRepeat,const PryorsSettings::FValues& Prefs,FStep Step);
        EResult Point(FVector2D P,bool bClick,const PryorsSettings::FValues& Prefs,FStep Step,FSlide Slide);

        // What is on the panel now.
        int32 GroupCount() const;
        FString GroupName(int32 Group) const;
        FBox2D GroupArea(int32 Group) const;
        void SetGroup(int32 Group);
        TArray<FControl> Controls(const PryorsSettings::FValues& Prefs) const;
        // Index in General of a row of the page, or INDEX_NONE.
        int32 Setting(int32 Index) const;
        bool Selected(int32 Index,const FControl& Control) const;
        float RowStep() const;
        float RowY(int32 Index) const;
        // The note of the selected row, in English.
        const TCHAR* Note() const;

        int32 KeyColumns() const { return InMatch() ? 1 : 2; }
        int32 KeyPages() const { return KeyParts/KeyColumns(); }
        FBox2D KeySheet() const;
        float KeyColumnWide() const;
        // Left end of a column and middle of a line of the sheet.
        FVector2D KeyAt(int32 Action) const;
        FBox2D KeyArea(int32 Action,bool bAlt) const;
        FBox2D RestoreArea() const;
        FBox2D FlipArea() const;
        FFooter Footer() const;

    private:
        EResult MoveKey(int32 Across,int32 Along);
        EResult FlipKeys(int32 Direction);
        bool Jump(int32 Id,int32 Target,const PryorsSettings::FValues& Prefs,FStep Step);
        EResult Nudge(int32 Id,int32 Direction,const PryorsSettings::FValues& Prefs,FStep Step);
        uint8 GroupOf[int32(EPage::Count)]={},RowOf[int32(EPage::Count)]={};
        double Flipped=0;

        // State at the last sound, to know which part of the panel moved.
        friend void Sound(const UObject* Owner,FPanel& Panel,EResult Result);
        struct FHeard { EPage Page=EPage::General; uint8 Group=0; int32 KeyPage=0; bool bPicking=false; } Heard;
    };

    // Sound of an answer: breaker, button, lever, click, tape or paper.
    void Sound(const UObject* Owner,FPanel& Panel,EResult Result);
    // Plays one sound of the panel by its name, without the Cave_Panel prefix.
    void Play(const UObject* Owner,const TCHAR* Name,float Volume,int32 Takes=1);
}
