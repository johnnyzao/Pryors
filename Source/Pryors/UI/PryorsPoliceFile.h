#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "PryorsOnline.h"
#include "PryorsRecordRules.h"
#include "PryorsWorldMap.h"

class FSlateWindowElementList;
class UTexture;
struct FGeometry;

// POLICE FILE: a folder on its own bench, approved on 2026-12-22. The photograph and the totals are on the left and the 24
// charges on three sheets on the right. A charge that is not proven keeps its words blacked out.
// The objects are the level MenuBasement; PryorsMenuSceneFile.cpp moves the camera, the cover and the sheets.
// Here: the state of the page, what is printed on the paper and the words over the picture. The facts are Core/PryorsRecord.h.
// From the second file on, the first sheet waits for the theme the player chooses (Docs/Wipe.md). Online the folder can be
// somebody else's: whoever has it writes a note with the ransom, and the owner finds the note where the folder was.
// Each paper is printed only when something on it changes, and all of them are let go on leaving.
namespace PryorsPoliceFile
{
    // Under is the sheet below the one that is pulled away.
    enum EPicture : int32 { Left, Right, Under, Stamp, Photo, Note, PictureCount };
    // What lies on the bench: the folder to read, or the two sides of a ransom.
    enum class EBench : uint8 { File, Ask, Pay };
    // Read and Theme have the folder open. Paid follows Ask, and Home follows Pay.
    enum class EMode : uint8 { Read, Theme, Ask, Paid, Pay, Gone, Home };

    // What the scene needs. The shot keeps the times of the map.
    struct FView
    {
        bool bNewspaper=false;
        float Fly=0;    // 0 in the menu, PryorsWorldMap::Length over the folder
        float Open=0;   // cover: 0 shut, 1 open
        float Turn=0;   // top sheet: 0 in its place, 1 pulled out of the picture
        EBench Bench=EBench::File;
        // 0 out of the picture, over the near edge, and 1 in place.
        float Here=1;   // folder
        float Props=0;  // note, photograph, newspaper and scissors
        float Light=1;  // lighter
        float Sent=0;   // note of the ransom: 1 on its way to the owner
        bool There() const { return Fly>=PryorsWorldMap::Length; }
    };
    struct FCue { const TCHAR* Name; float Gain; };
    class FPad;

    struct FDossier
    {
        bool bOpen=false;
        FView View;
        TArray<PryorsOnline::FStanding> Standings;
        FString ReaderAlias,ReaderTag;
        bool bRankingAvailable=false,bWaitingForPhoto=false;
        int32 Sheet=0;
        int32 To=INDEX_NONE;    // sheet that is coming, INDEX_NONE while none moves
        bool bForward=true;     // the top sheet is pulled away, or it comes back in
        EMode Mode=EMode::Read;
        bool bSwap=false;       // everything leaves the bench before the next thing comes
        PryorsOnline::FHeld Deal;    // file and price of the ransom on the bench
        bool bSent=false;       // the note is with the owner
        int32 Gain=0;           // money of the ransoms that were paid
        int32 LastPaid=0;       // the newest of them, until the player sees it
        int32 Answers=0;        // last answer of the service this page looked at
        TSharedPtr<int32> Answer;       // request on its way: 0 waiting, 1 done, -1 refused
        bool bFailed=false;
        float Naming=-1;        // seconds of the pencil and the stamp of the theme, negative while they rest
        float Told=0;           // seconds left of a sentence
        float Coin=0;           // seconds until the folder comes back
        float Pressed=-1;       // seconds of F held down
        bool bHeld=false;       // F has not been let go yet
        bool bLeave=false;      // Esc during a turn waits for the paper
        bool bBurn=false;       // the player burns the file: the shelf opens to choose what stays
        float Rows=1;           // bar of the menu: 1 in place, 0 gone
        float Back=0;           // hints
        // What the file says now, and the charges proven since the player last read it.
        PryorsRecord::FFile File;
        uint32 Fresh=0;
        float Proving=-1;       // seconds of the typewriter on this sheet, negative while it rests
        FString Name,Contact,Car,Portrait;
        TSharedPtr<FPad> Pad;
        // Middle of the lower edge of the right side on screen. The panel fills it before painting.
        mutable FVector2D Spot;
        mutable bool bSpot=false;
        // Sounds of this frame. Whoever owns the page plays them.
        TArray<FCue,TInlineAllocator<4>> Cues;

        UTexture* Paper(EPicture Which) const;
    };

    void Open(FDossier& Page);
    void OpenNewspaper(FDossier& Page,const FString& Alias,const FString& Tag);
    void Tick(FDossier& Page,float Dt);
    int32 Paint(const FDossier& Page,const FGeometry& G,FSlateWindowElementList& Out,int32 Layer);
    void Key(FDossier& Page,const FKey& Key);
    void KeyUp(FDossier& Page,const FKey& Key);
    void MouseDown(FDossier& Page,FVector2D At);
    void Release(FDossier& Page);
}
