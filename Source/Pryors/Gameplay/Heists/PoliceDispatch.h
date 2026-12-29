#pragma once

#include "CoreMinimal.h"
#include <algorithm>
#include <vector>

namespace BayHeists
{
    // Server-only snapshots. Only the current point and its original deadline
    // are sent to the officer. A report never follows a moving suspect.
    class PoliceDispatch
    {
        struct Incident
        {
            int32 Site, Suspect;
            FVector Point;
            double Until;
        };
        std::vector<Incident> Calls;

        template<class Officer, class Predicate>
        void Remove(Officer& PC,double Now,Predicate Matches)
        {
            std::erase_if(Calls,[&](const Incident& Call){ return Call.Until<=Now || Matches(Call); });
            Publish(PC);
        }

        template<class Officer>
        void Publish(Officer& PC) const
        {
            const double Until=Calls.empty() ? 0. : Calls.back().Until;
            const FVector Point=Calls.empty() ? FVector(0,0,0) : Calls.back().Point;
            if (PC.ReportUntil==Until && FVector::DistSquared(PC.Report,Point)==0.) return;
            PC.Report=Point;
            PC.ReportUntil=Until;
            PC.ForceNetUpdate();
        }

    public:
        bool Identified(int32 Suspect,double Now) const
        {
            if (Suspect<0) return false;
            for (const Incident& Call:Calls)
                if (Call.Suspect==Suspect && Call.Until>Now) return true;
            return false;
        }

        template<class Officer>
        void Record(Officer& PC,double Now,int32 Site,int32 Suspect,const FVector& Point)
        {
            if (!PC.HasAuthority() || (Site<0 && Suspect<0)) return;
            // Keep the camera fix when its own alarm arrives a moment later.
            if (Site>=0 && Suspect<0)
                for (const auto& Call:Calls)
                    if (Call.Site==Site && Call.Suspect>=0 && Call.Until>Now) return;
            std::erase_if(Calls,[&](const Incident& Call)
            {
                return Call.Until<=Now || (Site>=0 ? Call.Site==Site : Call.Site<0 && Call.Suspect==Suspect);
            });
            Calls.push_back({Site,Suspect,Point,Now+30.});
            Publish(PC);
        }

        template<class Officer>
        void CloseSite(Officer& PC,double Now,int32 Site)
        {
            if (PC.HasAuthority() && Site>=0 && !Calls.empty())
                Remove(PC,Now,[Site](const Incident& Call){ return Call.Site==Site; });
        }

        template<class Officer>
        void CloseSuspect(Officer& PC,double Now,int32 Suspect)
        {
            if (PC.HasAuthority() && Suspect>=0 && !Calls.empty())
                Remove(PC,Now,[Suspect](const Incident& Call){ return Call.Suspect==Suspect; });
        }

        template<class Officer>
        void Step(Officer& PC,double Now,bool OnDuty)
        {
            if (!PC.HasAuthority() || Calls.empty()) return;
            if (!OnDuty) Calls.clear();
            else if (Calls.front().Until>Now) return;
            Remove(PC,Now,[](const Incident&){ return false; });
        }
    };
}
