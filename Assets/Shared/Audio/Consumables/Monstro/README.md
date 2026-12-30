# MONSTRO Direto

The three approved stereo masters are in ../../Stereo/Consumables_Monstro_32_{A,B,C}.wav. These files are local 2D only at gain 0.14. Their integer channel sum is the matching mono centre here. The tab opens at 0.65 s, followed by two swallows at 1.53 and 2.19 s. Duration is 3.2 s at 48 kHz, PCM16.

Tab takes 4, 1 and 2 come from [ElevenLabs](https://elevenlabs.io/app/flows/bIxufXFFg4SdCo9TzfPc), eleven_text_to_sound_v2. Check plan rights before distribution. The swallows reuse ../raw/glug1.mp3 through glug3.mp3. For the mono recipe, stage those three files beside the tab sources in a working copy of raw and run clean_sound.py mix with recipe.json. Keep Direto only.

The side signal is a fifth-order 350 Hz zero-phase Butterworth high-pass of the PCM16 centre, scaled by 0.12 before 1.2 s and 0.034 afterwards, gated by tanh(abs(centre)/35). Round half the centre plus side for left and subtract left from centre for right. Import with Tools/Audio/import_stereo.py -StereoPrefix=Consumables_Monstro_32_ and verify with the same prefix and -StereoVerify.
