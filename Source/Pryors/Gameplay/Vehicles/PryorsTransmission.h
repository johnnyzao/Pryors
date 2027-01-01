#pragma once

namespace PryorsDriving
{
    struct Ratio
    {
        float Pull, Down, Up;
    };

    // SI units. Each gear multiplies engine acceleration. Shift gates use
    // fractions of forward speed and retain the current gear between gates.
    struct Transmission
    {
        float Top, Reverse, Kg, FrontDrive, FrontBrake, Engine, Back, Brake;
        float Shift, Cooldown, Lock, Rate, Base, Track;
        float FrontGrip, RearGrip, LockedFront, LockedRear, Aero;
        int Count;
        Ratio Gears[5];
    };

    inline constexpr Transmission RoadCars[]={
        // Sturm and Rennard
        {32.0f, 10.0f, 1500.0f, 0.4f, 0.6f, 11.6f, 10.0f, 28.0f,
         0.05f, 0.09f, 0.4363f, 1.5359f, 2.78f, 1.6892f,
         2.52f, 2.63f, 2.52f, 2.49f, 0.075f, 3,
         {{1.17f, 0.0f, 0.24f}, {0.88f, 0.13f, 0.63f}, {0.44f, 0.4645f, 1.1f}}},
        // Koloss
        {24.9f, 10.0f, 2100.0f, 0.4f, 0.64f, 11.0f, 9.5f, 24.0f,
         0.11f, 0.17f, 0.4625f, 1.5708f, 3.02f, 1.56f,
         2.4f, 2.53f, 2.4f, 2.35f, 0.065f, 3,
         {{1.26f, 0.0f, 0.39f}, {0.78f, 0.23f, 0.71f}, {0.42f, 0.51f, 1.1f}}},
        // Tartan
        {21.0f, 10.0f, 1000.0f, 1.0f, 0.66f, 10.2f, 7.0f, 20.0f,
         0.15f, 0.25f, 0.4538f, 1.5882f, 2.62f, 1.31f,
         2.22f, 2.33f, 2.22f, 2.25f, 0.06f, 4,
         {{0.9f, 0.0f, 0.36f}, {0.81f, 0.21f, 0.61f}, {0.52f, 0.44f, 0.82f}, {0.3f, 0.64f, 1.1f}}},
        // Stern
        {25.4f, 10.0f, 1900.0f, 0.37f, 0.64f, 10.7f, 9.5f, 25.0f,
         0.1f, 0.15f, 0.4538f, 1.5359f, 3.02f, 1.6f,
         2.35f, 2.48f, 2.35f, 2.15f, 0.065f, 4,
         {{1.22f, 0.0f, 0.35f}, {0.86f, 0.2f, 0.61f}, {0.58f, 0.44f, 0.83f}, {0.37f, 0.65f, 1.1f}}},
        // Nightline and Sopra
        {29.4f, 10.0f, 1700.0f, 0.0f, 0.62f, 12.0f, 10.5f, 24.0f,
         0.12f, 0.17f, 0.4712f, 1.6755f, 3.0f, 1.51f,
         2.31f, 2.38f, 2.31f, 2.1f, 0.065f, 3,
         {{1.77f, 0.0f, 0.2983f}, {0.79f, 0.1732f, 0.6447f}, {0.42f, 0.4619f, 1.1f}}},
        // Kouki
        {23.25f, 10.0f, 1350.0f, 1.0f, 0.65f, 8.2f, 8.0f, 21.0f,
         0.1f, 0.2f, 0.4538f, 1.6057f, 2.92f, 1.47f,
         2.34f, 2.46f, 2.34f, 2.5f, 0.06f, 3,
         {{1.12f, 0.0f, 0.44f}, {0.71f, 0.27f, 0.75f}, {0.33f, 0.55f, 1.1f}}},
        // Proxity
        {21.0f, 10.0f, 2450.0f, 0.16f, 0.62f, 10.5f, 7.5f, 18.0f,
         0.2f, 0.3f, 0.4974f, 1.4312f, 3.71f, 1.6f,
         1.84f, 1.93f, 1.84f, 1.71f, 0.05f, 4,
         {{1.06f, 0.0f, 0.34f}, {0.76f, 0.2f, 0.58f}, {0.47f, 0.42f, 0.8f}, {0.29f, 0.62f, 1.1f}}},
        // Ironhorn
        {24.5f, 10.0f, 2200.0f, 0.44f, 0.64f, 12.4f, 9.0f, 20.0f,
         0.15f, 0.25f, 0.4887f, 1.4312f, 3.8f, 1.5f,
         2.14f, 2.23f, 2.14f, 2.15f, 0.055f, 5,
         {{1.12f, 0.0f, 0.29f}, {0.88f, 0.16f, 0.48f}, {0.65f, 0.33f, 0.66f}, {0.47f, 0.5f, 0.83f}, {0.32f, 0.67f, 1.1f}}},
        // Karsen
        {28.05f, 10.0f, 1400.0f, 0.4f, 0.68f, 11.2f, 10.5f, 24.0f,
         0.1f, 0.2f, 0.4451f, 1.5359f, 3.04f, 1.49f,
         2.35f, 2.44f, 2.35f, 2.3f, 0.065f, 4,
         {{0.9f, 0.0f, 0.39f}, {0.61f, 0.21f, 0.62f}, {0.7f, 0.45f, 0.9f}, {0.51f, 0.66f, 1.1f}}},
        // Adler
        {28.5f, 10.0f, 2300.0f, 0.52f, 0.66f, 11.6f, 10.0f, 23.0f,
         0.1f, 0.22f, 0.4887f, 1.4661f, 2.9197f, 1.6443f,
         2.42f, 2.52f, 2.42f, 2.5704f, 0.06f, 5,
         {{1.01f, 0.0f, 0.34f}, {0.84f, 0.16f, 0.47f}, {0.72f, 0.35f, 0.66f}, {0.48f, 0.5f, 0.83f}, {0.3f, 0.67f, 1.1f}}},
        // Stahl
        {32.0f, 10.0f, 1700.0f, 0.0f, 0.62f, 12.0f, 10.5f, 24.0f,
         0.05f, 0.17f, 0.4712f, 1.6755f, 3.0f, 1.51f,
         2.31f, 2.38f, 2.31f, 2.1f, 0.065f, 3,
         {{1.3f, 0.0f, 0.3f}, {0.59f, 0.16f, 0.62f}, {0.58f, 0.44f, 1.1f}}},
    };

    constexpr const Transmission& RoadCar(int id)
    {
        constexpr int index[]={0,0,0,1,2,3,4,5,4,0,6,7,8,9,10};
        return RoadCars[id>=7 && id<=21 ? index[id-7] : 0];
    }
}
