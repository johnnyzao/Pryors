#pragma once

#include "CoreMinimal.h"

class UTexture;
class UWorld;

// Portrait of the owner of a police file, taken from their own character: face, hair, beard, colours and marks.
// It goes on the inventory picture and on the cover of the folder in the world. Each machine takes its own, once for
// each look and name, from the list the server keeps in APryorsGameState::Folders.
namespace PryorsMugshot
{
    // Null when nobody knows whose file it is, or without rendering. The plain picture with a silhouette stays then.
    // The picture comes back at once with the silhouette and gets the portrait a few frames later.
    // Unframed portrait for the newspaper. Null while waiting or when no appearance is known.
    UTexture* Newspaper(const TArray<uint8>& Street);
    UTexture* Icon(const UWorld* World,int32 Item);
    // Sheet of the cover of SM_PoliceFile: the page with the stamp on top and the photograph below.
    UTexture* Cover(const UWorld* World,int32 Item);
}
