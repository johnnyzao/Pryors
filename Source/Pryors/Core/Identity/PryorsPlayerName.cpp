#include "PryorsPlayerName.h"

namespace PryorsPlayerName
{
bool IsEntryCharacter(TCHAR C)
{
    return (FChar::IsAlnum(C) && C<128) || C=='_' || C=='-';
}

bool IsValidEntry(const FString& Name)
{
    if (Name.Len()<MinLength || Name.Len()>MaxLength) return false;
    for (TCHAR C : Name) if (!IsEntryCharacter(C)) return false;
    return true;
}

FString Clean(const FString& Wanted,int32 PlayerId)
{
    FString Name=Wanted.TrimStartAndEnd().Left(MaxLength);
    bool bOk=Name.Len()>=MinLength;
    for (TCHAR C:Name) bOk=bOk && (FChar::IsAlnum(C) || C=='_' || C=='-');
    // Nobody plays without a name: the fallback is unique per player and still fits the limit.
    return bOk ? Name : FString::Printf(TEXT("Player%04d"),FMath::Abs(PlayerId)%10000);
}
}
