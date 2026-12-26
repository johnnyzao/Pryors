#pragma once
#include "CoreMinimal.h"

namespace PryorsFilm
{
    void SetSpeed(UWorld* World,float Rate);
    void Project(AActor& Owner,const FTransform& Transform);
}

// Source for Tools/pipas_film.py. Frame offsets at 18 fps, including fades.
namespace PryorsFilm
{
    struct FTitle { int32 First, End; const TCHAR* Text; };
    inline constexpr FTitle Titles[]={
        {63,102,TEXT("Everyone in Porto/Gaia\nhas priors.")},
        {202,244,TEXT("Raven.\nOne lie, eleven years.")},
        {262,294,TEXT("Hush.\nOne lie, thirteen years.")},
        {301,330,TEXT("So they pry.")},
        {559,602,TEXT("Everything you take,\nsomebody wants back.")},
        {696,724,TEXT("Burn the file.\nStart another.")},
    };
}
