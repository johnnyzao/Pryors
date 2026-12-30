"""Import only the support bank (-PryorsCocaine imports the two sniff takes). Run in UE with -PryorsVerifySupport to check disk assets."""
import json
from pathlib import Path
import tempfile
import wave
import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
BANK = ROOT / "Assets/Shared/Audio/SupportV2"
DEST = "/Game/Pryors/Audio"
NAMES = """Equip Hurt Hurt2 Hurt3 Hurt4 Step1 Step2 Step3 Step4 Jump Land GT_Crash GT_Landing
GT_Wreck GT_Glass GT_Metal GT_Skid EngineLoop Horn Siren SFX_Harbour CatchBag
SFX_CaseThrow SFX_CaseCatch SFX_CaseBounce Tap SFX_MenuMove SFX_MenuConfirm Ping Chime""".split()
LOOPS = {"GT_Skid", "EngineLoop", "SFX_Harbour"}


REPLACEMENTS = set("""GT_Crash GT_Landing GT_Skid EngineLoop Horn Siren SFX_Harbour
CatchBag SFX_CaseThrow SFX_CaseCatch SFX_CaseBounce SFX_MenuMove SFX_MenuConfirm Ping Chime""".split())


MATERIALS11 = "-pryorsmaterials11" in ue.SystemLibrary.get_command_line().lower()
V3 = "-pryorssupportv3" in ue.SystemLibrary.get_command_line().lower()
LAMPS = "-pryorscarlamps" in ue.SystemLibrary.get_command_line().lower()
TYRES = "-pryorscartyres" in ue.SystemLibrary.get_command_line().lower()
PANELS = TYRES or "-pryorscarpanels" in ue.SystemLibrary.get_command_line().lower()
BIKES = "-bikemotors" in ue.SystemLibrary.get_command_line().lower()
MOTORS = BIKES or "-fleetmotors" in ue.SystemLibrary.get_command_line().lower()
RIVET = "-pryorsrivet" in ue.SystemLibrary.get_command_line().lower()
GESTURE = "-pryorsweapongesture" in ue.SystemLibrary.get_command_line().lower()
CONSUMABLES = "-pryorsconsumables" in ue.SystemLibrary.get_command_line().lower()
COCAINE = "-pryorscocaine" in ue.SystemLibrary.get_command_line().lower()
SCREWDRIVER = "-pryorsscrewdriver" in ue.SystemLibrary.get_command_line().lower()
FURNITURE = "-pryorsfurniture" in ue.SystemLibrary.get_command_line().lower()
KNOCK_KILL = "-pryorsknockkill" in ue.SystemLibrary.get_command_line().lower()
KNOCK = "-pryorsknockcinema" in ue.SystemLibrary.get_command_line().lower()
HOUSE_SIREN = "-pryorshousesiren" in ue.SystemLibrary.get_command_line().lower()
HIT_TAKEN = "-pryorshittaken" in ue.SystemLibrary.get_command_line().lower()
FOOTSTEPS = "-pryorsfootsteps" in ue.SystemLibrary.get_command_line().lower()
MOVEMENT14 = "-pryorsmovement14" in ue.SystemLibrary.get_command_line().lower()
SWAP = "-pryorsweaponswap" in ue.SystemLibrary.get_command_line().lower()
UNLOCK = "-pryorsunlock" in ue.SystemLibrary.get_command_line().lower()
HACK = "-pryorshack" in ue.SystemLibrary.get_command_line().lower()
DOORS = "-pryorsdoors" in ue.SystemLibrary.get_command_line().lower()
LOCKER = "-pryorslockeraudio" in ue.SystemLibrary.get_command_line().lower()
GARAGE_DOORS = "-pryorsgaragedoors" in ue.SystemLibrary.get_command_line().lower()
GATE = "-pryorsgate" in ue.SystemLibrary.get_command_line().lower()
RELOAD_CONTACTS = "-pryorsreloadcontacts" in ue.SystemLibrary.get_command_line().lower().split()
PLACES_PHONE = "-pryorsplacesphone" in ue.SystemLibrary.get_command_line().lower().split()
TEAM_FLEET = "-pryorsteamfleet" in ue.SystemLibrary.get_command_line().lower().split()
FLASH_CONFIRMATION = "-pryorsflashconfirmation" in ue.SystemLibrary.get_command_line().lower().split()
FIELD_SOUNDS = "-pryorsfieldsounds" in ue.SystemLibrary.get_command_line().lower().split()
SELLER = "-pryorsseller" in ue.SystemLibrary.get_command_line().lower().split()
HEISTS = "-pryorsheists" in ue.SystemLibrary.get_command_line().lower().split()
LIFT = "-pryorslift" in ue.SystemLibrary.get_command_line().lower()
AMBIENCE = "-pryorsambience" in ue.SystemLibrary.get_command_line().lower()
LOOT_DRAG = "-pryorslootdrag" in ue.SystemLibrary.get_command_line().lower()
LOOT_TAKE = "-pryorsloottake" in ue.SystemLibrary.get_command_line().lower()
REAL_GLASS = "-pryorsrealglass" in ue.SystemLibrary.get_command_line().lower()
GLASS = "-pryorsglass" in ue.SystemLibrary.get_command_line().lower()
GRENADES = "-pryorsgrenades" in ue.SystemLibrary.get_command_line().lower()
if FOOTSTEPS:
    # Same names and take count as PryorsFootAudio.cpp.
    BANK = BANK.with_name("Movement13")
    NAMES = [f"M13_{cue}_{floor}_{i}" for cue in ("Run", "Sprint", "Crouch", "Jump", "Land", "Stop")
             for floor in ("Hard", "Sand") for i in range(1, 11)]
elif MOVEMENT14:
    # Same names and take count as PryorsFootAudio.cpp.
    BANK = BANK.with_name("Movement14")
    NAMES = [f"M14_{cue}_{floor}_{i}" for cue in ("Run", "Sprint", "Crouch", "Jump", "Land", "Stop")
             for floor in ("Stone", "Gravel", "Earth") for i in range(1, 11)]
elif SWAP:
    # Same names and take count as PryorsFootAudio.cpp.
    BANK = BANK.with_name("WeaponSwap")
    NAMES = [f"Swap_Key_{i}" for i in range(1, 5)]
elif UNLOCK:
    # Same names and take counts as Play in PryorsUnlock.cpp.
    BANK = BANK.with_name("Unlock")
    NAMES = [f"Unlock_{cue}_{i}" for cue, count in (("Pin", 4), ("Snap", 3), ("Open", 3)) for i in range(1, count+1)]
elif HACK:
    # Same names and take count as PryorsHackAudio.cpp.
    BANK = BANK.with_name("Hack")
    NAMES = [f"Hack_{cue}_{i}" for cue in ("Hit", "Miss", "Break") for i in (1, 2)]
elif LOCKER:
    BANK = BANK.with_name("Locker")
    NAMES = ["Locker_Open", "Locker_Close"]
elif GARAGE_DOORS:
    BANK = BANK.with_name("GarageDoors")
    NAMES = ["GarageDoor_Open", "GarageDoor_Close"]
elif DOORS:
    # Same names as Door in PryorsHomeAudio.cpp.
    BANK = BANK.with_name("Doors")
    NAMES = ["Door_Open", "Door_Close"]
elif GATE:
    # Same names as Gate in PryorsHomeAudio.cpp and Play in PryorsHackAudio.cpp.
    BANK = BANK.with_name("Gate")
    NAMES = ["Gate_Run", "Gate_Stop", "Gate_Lock", "Box_Block"] + [f"Box_{cue}_{v}" for cue in ("Hit", "Miss") for v in "ABC"]
elif PLACES_PHONE:
    BANK = BANK.with_name("PlacesPhone")
    NAMES = [f"PP_{number:02}" for number in range(1, 11)]
    LOOPS = {"PP_04", "PP_05", "PP_06", "PP_08", "PP_10"}
elif TEAM_FLEET:
    BANK = BANK.with_name("TeamAndFleet")
    NAMES = ["TF_" + cue for cue in (
        "Mark Danger AidStart AidFinish CarHorn BikeHorn Paint Wrench Fire Stand Fall "
        "HaulerOpen HaulerClose GoliathOpen GoliathClose PoliceSiren").split()]
    LOOPS = {"TF_CarHorn", "TF_BikeHorn", "TF_Fire", "TF_PoliceSiren"}
elif RELOAD_CONTACTS:
    BANK = BANK.with_name("ReloadContacts")
    NAMES = ["Reload_" + cue for cue in "AWX MK4A KA47 PX9S MX7 R880 R880_Empty R880_Pump R38 T45 LB6 G200".split()]
    LOOPS = set()
elif FLASH_CONFIRMATION:
    BANK = BANK.with_name("FlashConfirmation")
    NAMES = ["Fibra"]
    LOOPS = set()
elif SELLER:
    BANK = BANK.with_name("Seller")
    NAMES = ["Seller_Cash", "Seller_Line1", "Seller_Line2", "Seller_Line3"]
    NAMES += [f"Seller_{event}{take}" for event in ("Open", "Leave") for take in range(1, 4)]
    LOOPS = set()
elif FIELD_SOUNDS:
    BANK = BANK.with_name("FieldSounds")
    NAMES = ["Field_" + cue for cue in "Plant Harvest Clear Press Bag Cash Weapon Object Key Cargo".split()]
    LOOPS = set()
elif HEISTS:
    BANK = BANK.with_name("Heists")
    NAMES = [f"Heist_{group}{index}" for group, count in (("A", 5), ("B", 3), ("C", 3), ("D", 3))
             for index in range(1, count + 1)]
    LOOPS = {"Heist_A2", "Heist_C1"}
elif LIFT:
    # Same names as Lift in PryorsHomeAudio.cpp.
    BANK = BANK.with_name("Lift")
    NAMES = [f"Lift_{cue}" for cue in ("Button", "DoorsShut", "Start", "Stop", "DoorsOpen")]
elif AMBIENCE:
    # Same names and take count as PryorsHomeAudio.cpp. The three loops are stereo.
    BANK = BANK.with_name("Ambience")
    LOOPS = {"Street_Breeze", "Street_Leaves", "Street_Crickets"}
    NAMES = sorted(LOOPS) + [f"Street_{animal}_{i}" for animal in ("Robin", "Blackbird", "Tit", "Sparrow", "Dove", "Owl") for i in range(1, 5)]
elif LOOT_TAKE:
    # Same names and take counts as Takes in PryorsLootGesture.cpp.
    BANK = BANK.with_name("LootTake")
    counts = {"Cash": 5, "Weapon": 4, "Metal": 4, "Valuable": 4, "Large": 4}
    NAMES = [f"LootTake_{kind}_{i}" for kind, count in counts.items() for i in range(1, count+1)]
elif LOOT_DRAG:
    # Same names as Cue in PryorsLootGesture.cpp.
    BANK = BANK.with_name("LootDrag")
    NAMES = ["LootDrag_Notes", "LootDrag_Notes_Close", "LootDrag_Gold", "LootDrag_Gold_Close"]
elif REAL_GLASS:
    BANK = BANK.with_name("GlassBreaks") / "Real"
    NAMES = ["Small1", "Small2", "Large1", "Large2", "Large3"]
elif GLASS:
    # Same names and take count as SoundGlass in PryorsFieldCache.cpp.
    BANK = BANK.with_name("Glass")
    NAMES = [f"Glass_{cue}_{i}" for cue in ("Crack", "Break") for i in range(1, 4)]
elif GRENADES:
    # Same names and take counts as Cues in PryorsCaldera.cpp.
    BANK = ROOT / "Assets/Grenades/Caldera/Audio/Throw"
    counts = {"Pin": 3, "Throw": 3, "Mist_Bounce": 3, "Tremor_Bounce": 3, "Glare_Bounce": 3, "Kelp_Bounce": 3,
              "Mist": 2, "Tremor": 3, "Glare": 3, "Kelp": 2}
    NAMES = [f"S_{cue}_{i}" for cue, count in counts.items() for i in range(1, count+1)]
elif KNOCK:
    BANK = BANK.with_name("Knock")
    NAMES = [f"Knock_{cue}_{v}" for cue in ("Fall", "Crawl", "Damage") for v in "ABC"]
elif KNOCK_KILL:
    # Same names as PryorsHitFeedback.cpp. The only stereo bank.
    BANK = BANK.with_name("KnockKill")
    NAMES = [f"Series13_{cue}_{v}" for cue in ("Knock", "Kill") for v in "AB"]
elif HOUSE_SIREN:
    # Same name as in PryorsOwner.cpp.
    BANK = BANK.with_name("HouseSiren")
    NAMES = ["House_Siren"]
    LOOPS = set(NAMES)
elif HIT_TAKEN:
    # Same names as LoadRig in PryorsRig.cpp.
    BANK = BANK.with_name("HitTaken")
    NAMES = ["Hurt_Bone", "Hurt_Vest", "Hurt_Punch"]
elif FURNITURE:
    BANK = BANK.with_name("Furniture")
    NAMES = ["Drawer_A", "Drawer_B", "Drawer_Records"]
elif GESTURE:
    BANK = BANK.with_name("WeaponGesture")
    NAMES = [f"{item}_{v}" for item in ("RepairKit_60", "RepairKit_65", "Vest_20") for v in "ABC"] + ["Cocaine_32_A", "Cocaine_32_B"]
elif CONSUMABLES:
    BANK = BANK.with_name("Consumables")
    NAMES = [f"{item}_{v}" for item in ("Plate_20", "Kit_50", "Kit_55", "Pills_20", "Pills_25", "Drink_25", "Syringe_40") for v in "ABC"]
elif SCREWDRIVER:
    BANK = BANK.with_name("Screwdriver")
    NAMES = [f"RepairKit_{d}_{v}" for d in (60, 65) for v in "ABC"]
elif COCAINE:
    BANK = BANK.with_name("Cocaine")
    NAMES = ["Cocaine_32_A", "Cocaine_32_B"]
elif MOTORS:
    BANK = ROOT / "Assets/Vehicles/Audio" / ("Motorbikes" if BIKES else "Engines")
    models = ("Wind_RS", "Spark_600") if BIKES else ("Auroch_Sturm",)
    NAMES = [f"{model}_{cue}" for model in models for cue in ("Start", "Idle", "Torque", "Bass", "Exhaust", "Intake", "Shift")]
    LOOPS = {name for name in NAMES if not name.endswith("_Start")}
elif RIVET:
    BANK = ROOT / "Assets/Vehicles/Audio/Rivet"
    NAMES = ["Engine", "Road", "Slip"]
    LOOPS = set(NAMES)
elif MATERIALS11:
    BANK = BANK.with_name("Materials11")
    counts = {"Metal": 3, "Panel": 4, "Wood": 3, "Brick": 3, "Stone": 3, "Lamp": 4}
    NAMES = [f"{stem}{i}" for stem, count in counts.items() for i in range(1, count+1)]
elif PANELS:
    BANK = ROOT / "Assets/Vehicles/Audio/PanelsV4"
    NAMES = [f"{material}{i}" for material in (("Tyre",) if TYRES else ("Glass", "Panel")) for i in range(1, 5)]
elif LAMPS:
    BANK = ROOT / "Assets/Vehicles/Audio/HeadlightsV1"
    NAMES = [f"Lamp{i}" for i in range(1, 5)]
elif V3:
    BANK = BANK.with_name("SupportV3")
    NAMES = "Step1 Step2 Step3 Step4 Hard1 Hard2 Hard3 Hard4 Purchase".split()


def destination(name):
    if FOOTSTEPS:
        return DEST + "/Movement13"
    if MOVEMENT14:
        return DEST + "/Movement14"
    if SWAP:
        return DEST + "/WeaponSwap"
    if UNLOCK:
        return DEST + "/Unlock"
    if HACK:
        return DEST + "/Hack"
    if LOCKER:
        return DEST + "/Locker"
    if GARAGE_DOORS:
        return DEST + "/GarageDoors"
    if DOORS:
        return DEST + "/Doors"
    if GATE:
        return DEST + "/Gate"
    if PLACES_PHONE:
        return DEST + "/PlacesPhone"
    if TEAM_FLEET:
        return DEST + "/TeamAndFleet"
    if RELOAD_CONTACTS:
        return DEST + "/ReloadContacts"
    if FLASH_CONFIRMATION:
        return DEST + "/FlashConfirmation"
    if SELLER:
        return DEST + "/Seller"
    if FIELD_SOUNDS:
        return DEST + "/FieldSounds"
    if HEISTS:
        return DEST + "/Heists"
    if LIFT:
        return DEST + "/Lift"
    if AMBIENCE:
        return DEST + "/Ambience"
    if LOOT_TAKE:
        return DEST + "/LootTake"
    if LOOT_DRAG:
        return DEST + "/LootDrag"
    if REAL_GLASS:
        return DEST + "/GlassBreaks/Real"
    if GLASS:
        return DEST + "/Glass"
    if GRENADES:
        return "/Game/Pryors/Caldera"
    if KNOCK:
        return DEST + "/Knock"
    if KNOCK_KILL:
        return DEST + '/KnockKill'
    if HOUSE_SIREN:
        return DEST + '/House'
    if HIT_TAKEN:
        return DEST + '/HitTaken'
    if FURNITURE:
        return DEST + '/Furniture'
    if GESTURE:
        return DEST + '/WeaponGesture'
    if CONSUMABLES:
        return DEST + '/Consumables'
    if SCREWDRIVER:
        return DEST + '/Screwdriver'
    if COCAINE:
        return DEST + "/Cocaine"
    if MOTORS:
        return DEST + "/Engines"
    if RIVET:
        return DEST + "/Rivet"
    if MATERIALS11:
        return DEST + "/Materials11"
    if LAMPS:
        return DEST + "/HeadlightsV1"
    if PANELS:
        return DEST + "/PanelsV4"
    if V3:
        return DEST + "/SupportV3"
    # Keep old packages available to running sessions. Tap is referenced directly by MS_Pulse.
    return DEST + "/SupportV2" if name in REPLACEMENTS else DEST


# The game plays the files of import_stereo.py in these packages. The mono files here stay as their approved centre.
STEREO = {entry["package"] for entry in json.loads((ROOT / "Assets/Shared/Audio/Stereo/bank.json").read_text(encoding="utf-8")).values()}


def pcm(path):
    with wave.open(str(path), "rb") as stream:
        channels = 2 if KNOCK_KILL or (AMBIENCE and Path(path).stem in LOOPS) else 1
        if stream.getparams()[:3] != (channels, 2, 48000) or not stream.getnframes():
            raise ValueError(f"Expected {channels} channel PCM16/48 kHz: {path}")
        data = stream.readframes(stream.getnframes())
        if len(data) != 2 * channels * stream.getnframes() or not any(data):
            raise ValueError(f"Truncated or empty: {path}")
        return memoryview(data).cast("h")


def verify(sound, expected, folder):
    name = sound.get_name()
    task = ue.AssetExportTask()
    task.object = sound
    task.exporter = ue.SoundExporterWAV()
    path = folder / (name + ".wav")
    task.filename = str(path)
    task.automated = True
    task.prompt = False
    if not ue.Exporter.run_asset_export_task(task):
        raise RuntimeError(f"Export failed: {name}")
    actual = pcm(path)
    # UE 5.9 converts through float on WAV export.
    if len(actual) != len(expected) or any(abs(a-b) > 1 for a,b in zip(actual, expected)):
        raise ValueError(f"PCM mismatch: {name}")
    if (PLACES_PHONE or TEAM_FLEET or RELOAD_CONTACTS or FLASH_CONFIRMATION or SELLER) and (
        sound.get_sound_asset_compression_type() != ue.SoundAssetCompressionType.PCM or
        sound.get_editor_property("loading_behavior") != ue.SoundWaveLoadingBehavior.FORCE_INLINE
    ):
        raise ValueError(f"Expected inline PCM: {name}")
    if sound.get_editor_property("looping") != (name in LOOPS):
        raise ValueError(f"Loop mismatch: {name}")
    if any(sound.get_editor_property(key) != 1.0 for key in ("pitch", "volume")):
        raise ValueError(f"Unexpected gain or pitch: {name}")


def run():
    verify_only = "-pryorsverifysupport" in ue.SystemLibrary.get_command_line().lower()
    files = {path.stem: path for path in BANK.glob("*.wav") if not (MOTORS and path.stem.endswith("_Power"))}
    if PANELS and not MATERIALS11:
        files = {k: v for k, v in files.items() if k.startswith("Tyre") == TYRES}
    if set(files) != set(NAMES):
        raise ValueError(f"Unexpected or missing cues: {set(files) ^ set(NAMES)}")
    expected = {name: pcm(path) for name, path in files.items()}
    (ROOT / "output").mkdir(exist_ok=True)
    pending = []
    if not verify_only:
        with tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="apoio-existing-") as temp:
            for name in NAMES:
                path = f"{destination(name)}/{name}"
                if path in STEREO:
                    continue
                if ue.EditorAssetLibrary.does_asset_exist(path):
                    try:
                        verify(ue.EditorAssetLibrary.load_asset(path), expected[name], Path(temp))
                        continue
                    except ValueError:
                        pass
                pending.append(name)
        tasks = []
        for name in pending:
            task = ue.AssetImportTask()
            task.filename = str(files[name])
            task.destination_path = destination(name)
            task.automated = task.replace_existing = True
            task.save = False
            tasks.append(task)
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
        for task, name in zip(tasks, pending):
            if f"{destination(name)}/{name}.{name}" not in task.imported_object_paths:
                raise RuntimeError(f"Import failed: {name}")
    assets = []
    with tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="apoio-pcm-") as temp:
        for name in NAMES:
            if f"{destination(name)}/{name}" in STEREO:
                continue
            sound = ue.EditorAssetLibrary.load_asset(f"{destination(name)}/{name}")
            if not isinstance(sound, ue.SoundWave):
                raise TypeError(name)
            if name in pending:
                sound.set_editor_property("looping", name in LOOPS)
                sound.set_editor_property("volume", 1.0)
                sound.set_editor_property("pitch", 1.0)
                if MOTORS or RIVET or HEISTS or TEAM_FLEET or PLACES_PHONE or name not in LOOPS:
                    sound.set_sound_asset_compression_type(ue.SoundAssetCompressionType.PCM)
                    sound.set_editor_property("loading_behavior", ue.SoundWaveLoadingBehavior.FORCE_INLINE)
            verify(sound, expected[name], Path(temp))
            assets.append(sound)
    if not verify_only:
        for sound in assets:
            if sound.get_name() in pending and not ue.EditorAssetLibrary.save_loaded_asset(sound, only_if_is_dirty=False):
                raise RuntimeError(sound.get_name())
    ue.log(f"APOIO_PCM PASS count={len(assets)} verify_only={verify_only}")


run()
