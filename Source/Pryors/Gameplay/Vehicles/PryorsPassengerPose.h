#pragma once
#include "PryorsDrivingPose.h"

namespace PryorsPassengerPose
{
    // Cars with a back seat somebody fits in. APryorsCar::SeatCount follows it.
    // In the Nightline, the Kouki, the Sopra and the Rennard a tall haircut goes through the roof, so their benches stay empty. The van has a bulkhead.
    constexpr bool HasBackSeat(int32 Model) { return Model!=7 && Model!=13 && Model!=14 && Model!=15 && Model!=16 && Model!=17; }

    constexpr bool HasSeat(int32 Model,int32 Seat)
    {
        return PryorsDrivingPose::HasProfile(Model) && !PryorsDrivingPose::IsRider(Model) && (Seat==1 || (Seat==2 && HasBackSeat(Model)));
    }

    constexpr PryorsDrivingPose::FFit Fit(int32 Model,int32 Seat)
    {
        auto Pose=PryorsDrivingPose::Fit(Model);
        if (Seat==1)
            Pose.Y=-Pose.Y;
        else if (HasSeat(Model,Seat))
        {
            struct FRear { double X,Y,Z,Forward,Height; };
            constexpr FRear Rear[]={
                {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {-97,39,61,49,-36},
                {-92,34,52.6,49,-28}, {-92,39,48,49,-36}, {}, {}, {}, {}, {}, {-42,43,85,49,-36},
                {-82,34,52.6,49,-28}, {-92,39,48,49,-36}, {-84,34,52.6,49,-28}
            };
            const auto& R=Rear[Model];
            Pose.X=R.X;
            Pose.Y=R.Y;
            Pose.Z=R.Z-PryorsDrivingPose::TorsoDrop(Model);
            Pose.FootForward=R.Forward;
            Pose.FootHeight=R.Height;
        }
        return Pose;
    }

    // The rear leg angle changes the trouser contact patch. These are
    // independent of the front buckets and of the 1.2 cm test tolerance.
    constexpr double RearTop(int32 Model)
    {
        constexpr double Drop[]={0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,14.6,14.6,14.6,0.,0.,0.,0.,0.,13.,14.6,14.6,14.6};
        return Fit(Model,2).Z+PryorsDrivingPose::TorsoDrop(Model)-Drop[Model];
    }
}
