#include "PryorsRecord.h"
#include "PryorsOnline.h"
#include "PryorsSavedLine.h"

namespace
{
    TPryorsSavedLine<PryorsRecord::FFile> Practice(TEXT("PoliceFile-v1.txt"),TEXT("Record"));
    // Copy of the last answer of the service, so the pages have something to show while it answers.
    TPryorsSavedLine<PryorsRecord::FFile> Online(TEXT("PoliceFile-online-v1.txt"),TEXT("RecordOnline"));
    TPryorsSavedLine<PryorsRecord::FFile>& Saved() { return PryorsOnline::On() ? Online : Practice; }
}

const PryorsRecord::FFile& PryorsRecord::Current() { return Saved().Get(); }
void PryorsRecord::Reload() { Saved().Reload(); }
bool PryorsRecord::Change(TFunctionRef<bool(FFile&)> Apply) { return Saved().Change(Apply); }
