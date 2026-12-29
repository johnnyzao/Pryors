#pragma once

namespace PryorsMinimap
{
    struct FOptions
    {
        float Range, Scale, Opacity;
        bool Rotate, Center, Locations, Visible;
    };
    FOptions Read();
}
