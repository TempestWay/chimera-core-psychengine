package;

import flixel.FlxG;
import backend.Conductor;
import states.PlayState;

@:cppFileCode('extern "C" void chimera_game_state(double, double, int, double, int, int, int, double, int, int);')
class PsychState {
    public static function sample():Void {
        var p = PlayState.instance;
        var playing = p != null && FlxG.state == p;
        var time = playing ? Conductor.songPosition : 0.0;
        var step = playing ? Conductor.getStep(time) : 0.0;
        var seed:Int = FlxG.random.currentSeed;
        untyped __cpp__('chimera_game_state({0},{1},{2},{3},{4},{5},{6},{7},{8},{9})',
            time, step / 4, Math.floor(step), playing ? p.health : 0.0,
            playing ? p.songScore : 0, playing ? p.songMisses : 0,
            playing ? p.combo : 0, playing ? p.ratingPercent : -1.0,
            playing ? 1 : 0, seed);
    }
}
