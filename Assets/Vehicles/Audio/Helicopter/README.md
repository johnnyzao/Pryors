# Civil helicopter rotor

This original procedural recording models the three main blades at 330 rpm, the tail and the turbine under steady load. The source is generate.py with no external samples. The private online takes were not used. Regenerate in an isolated output folder with NumPy and SciPy. Compare the PCM hash with measurements.json before reimporting.

HelicopterRotor.wav is a 12-second mono PCM16 loop at 48 kHz. Import into /Game/Pryors/Audio with looping enabled and PCM compression. The pawn drives gain and pitch from the rotor speed and reduces gain at distance. Its spatial position follows the mast.
