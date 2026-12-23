#include "PryorsRecord.h"
#include "PryorsSavedLine.h"

namespace
{
    TPryorsSavedLine<PryorsRecord::FFile> Saved(TEXT("PoliceFile-v1.txt"),TEXT("Record"));
}

const PryorsRecord::FFile& PryorsRecord::Current() { return Saved.Get(); }
void PryorsRecord::Reload() { Saved.Reload(); }
bool PryorsRecord::Change(TFunctionRef<bool(FFile&)> Apply) { return Saved.Change(Apply); }
