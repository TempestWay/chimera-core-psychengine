package;

import backend.Difficulty;
import backend.ClientPrefs;
import backend.Highscore;
import backend.Mods;
import backend.MusicBeatState;
import backend.Paths;
import backend.Song;
import backend.WeekData;
import flixel.FlxG;
import states.LoadingState;
import states.PlayState;
import sys.FileSystem;

// Compatibility with the desktop release. Never select a menu for unrelated mods.
class PsychMenu {
    public static function detected():Bool {
        if (Mods.currentModDirectory != "SonicTheFunk") return false;
        var root = "mods/SonicTheFunk/";
        for (file in ["weeks/weekStar.json", "data/menu/menu.json", "data/menu/menu.lua"])
            if (!FileSystem.exists(root + file)) return false;
        return true;
    }

    // Sonic's options.lua resets these bindings to 32 and 114 respectively.
    // Register them before the engine snapshots defaults and reads user prefs.
    public static function configureControls():Void {
        if (!detected()) return;
        ClientPrefs.keyBinds.set("jump", [SPACE, SPACE]);
        ClientPrefs.keyBinds.set("togglefps", [F3, F3]);
        ClientPrefs.gamepadBinds.set("jump", [A]);
    }

    public static function startMenu(song:String, week:String):Void {
        var index = WeekData.weeksList.indexOf(week);
        if (index < 0) throw "Missing menu week " + week;
        PlayState.storyWeek = index;
        WeekData.setDirectoryFromWeek(WeekData.weeksLoaded.get(week));
        Difficulty.loadFromWeek();
        var name = Paths.formatToSongPath(song);
        var chart = Highscore.formatSong(name, 1);
        PlayState.SONG = Song.loadFromJson(chart, name);
        PlayState.storyDifficulty = 0;
        PlayState.isStoryMode = false;
        LoadingState.loadAndSwitchState(new PlayState());
        if (FlxG.sound.music != null) FlxG.sound.music.stop();
    }
}
