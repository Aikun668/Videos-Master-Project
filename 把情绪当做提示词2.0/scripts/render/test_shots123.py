"""Regression checks for the seated sprite, keystrokes, and shot cuts."""
from itertools import pairwise

import numpy as np
import pytest

import actor as K
import assets as A
import film
import shot4 as S4
import shot5 as S5
import shot6 as S6
import shot7 as S7
import shots123 as SH
import study as S
from keyframes import frame_at
from subtitles import SubtitleLayer, subtitle_cues


def positions(rows: tuple[str, ...], part: str) -> set[tuple[int, int]]:
    return {(x, y) for y in range(21, 25) for x in range(23, 26) if rows[y][x] == part}


def test_typing_only_patches_the_seated_sprites_near_arm() -> None:
    original = A.sit_rows()
    assert K.seated_rows(K.Hands.REST) == original
    assert K.seated_rows(K.Hands.TENSE) == original
    for hands in (K.Hands.KEY_UP, K.Hands.KEY_DOWN, K.Hands.BACK):
        changes = {
            (x, y)
            for y, (old, new) in enumerate(zip(original, K.seated_rows(hands), strict=True))
            for x, (a, b) in enumerate(zip(old, new, strict=True))
            if a != b
        }
        assert changes
        assert all(13 <= x <= 25 and 20 <= y <= 24 for x, y in changes)


def test_keyboard_moves_to_the_sprite_and_hand_moves_one_pixel() -> None:
    down = positions(K.seated_rows(K.Hands.KEY_DOWN), 'y')
    up = positions(K.seated_rows(K.Hands.KEY_UP), 'y')
    assert len(down) == len(up) == 2
    assert up == {(x, y - 1) for x, y in down}
    x0, y0, x1, y1 = S.KEYBOARD
    assert y1 == S.DESK_Y and y1 - y0 == 2
    keycaps = range(x0, x1, 2)
    assert any(S.KUN_X + x in keycaps for x, _ in down)
    assert all(S.KUN_Y + y + 1 == y0 for _, y in down)
    assert S.KUN_Y + A.SEAT_ROW + 1 == S.SEAT_Y


def test_screen_only_changes_draft_on_keystrokes() -> None:
    tick = 1 / SH.FPS
    for idx, (previous, present) in enumerate(pairwise(SH.typed_len(i * tick) for i in range(61)), 1):
        if previous != present:
            assert idx in SH.KEY_STROKES
            assert SH.pose1(idx * tick).hands == K.Hands.KEY_DOWN
    for hit in SH.KEY_STROKES:
        assert SH.pose1(hit * tick).hands == K.Hands.KEY_DOWN
        assert SH.pose1((hit - 1) * tick).hands == K.Hands.KEY_UP
    assert SH.pose1(2.0).hands == K.Hands.REST


def test_anger_uses_only_two_short_poses_and_cuts_cleanly() -> None:
    tick = 1 / SH.FPS
    shot_two = SH.F(SH.CUT_2)
    shot_three = SH.F(SH.CUT_3)
    assert SH.pose1(shot_two - tick) == SH.pose2(shot_two)
    assert SH.pose2(shot_three - tick).hands == SH.pose3(shot_three).hands
    assert {SH.pose2(i * tick).hands for i in range(130, 276)} == {K.Hands.TENSE, K.Hands.BACK}
    for hit in SH.HITS:
        assert SH.pose2(SH.F(hit)).hands == K.Hands.BACK
    assert SH.pose3(11).hands == K.Hands.REST
    for cut, shot in ((shot_two, 2), (shot_three, 3)):
        assert SH.shot_of(cut - tick) == shot - 1
        assert SH.shot_of(cut) == shot


def test_shot3_has_an_event_on_every_spoken_phrase() -> None:
    """镜头 3 旁白进行时，相邻两个画面事件间隔不超过 1.5 秒（光标闪烁不算事件）。"""
    events = sorted({
        SH.F(SH.CUT_3), *map(SH.F, (9.45, 9.70, 9.90, 10.10, 10.45)),
        *map(SH.F, SH.CALL_OUT), *map(SH.F, SH.ANGER_AT), SH.F(SH.ANGER_OFF),
        *map(SH.F, SH.FF_STEPS), *map(SH.F, (SH.BULB_IN, SH.BULB_FLASH, SH.BULB_OUT)),
        *map(SH.F, (SH.VEIN_BACK, SH.SMOKE_AT, SH.COUGH_AT)),
    })
    spoken = [w for w in SH.WORDS if SH.CUT_3 <= w['start'] < SH.END]
    last_word = max(w['end'] for w in spoken)
    gaps = [b - a for a, b in zip(events, events[1:]) if a < last_word]
    assert max(gaps) <= 1.5


def test_shot3_time_passes_on_the_words_that_say_so() -> None:
    tick = 1 / SH.FPS
    clocks = [SH.screen(SH.F(SH.CUT_3) + i * tick).clock for i in range(round((SH.END - SH.CUT_3) * SH.FPS))]
    changes = [i for i, (a, b) in enumerate(zip(clocks, clocks[1:]), 1) if a != b]
    assert clocks[0] == '21:30' and clocks[-1] == '02:47'
    assert [SH.F(SH.CUT_3) + i * tick for i in changes] == pytest.approx([SH.F(s) for s in SH.FF_STEPS])
    lit = [SH.far_windows(SH.F(SH.CUT_3) + i * tick)[0] for i in range(len(clocks))]
    for a, b in zip(lit, lit[1:]):
        assert all(x or not y for x, y in zip(a, b))   # 灭了不再亮
    assert lit[-1] == (False, False, False)
    assert SH.F(SH.COUGH_AT) + 0.3 <= SH.END


@pytest.mark.parametrize('mod', (S4, S5, S6, S7), ids=('shot4', 'shot5', 'shot6', 'shot7'))
def test_later_shots_never_stall_while_narration_speaks(mod) -> None:
    """镜头 4–7 同样守「画面不断档」：旁白进行时，相邻事件间隔不超过 1.5 秒。"""
    events = sorted(SH.F(e) for e in mod.EVENTS)
    spoken = [w for w in SH.WORDS if mod.T0 <= w['start'] < mod.T1]
    last_word = max(w['end'] for w in spoken)
    gaps = [b - a for a, b in zip(events, events[1:]) if a < last_word]
    assert max(gaps) <= 1.5
    for e in mod.EVENTS:                             # 每个拍点都落在这一镜之内
        assert SH.F(mod.T0) - 1e-6 <= SH.F(e) < SH.F(mod.T1)


def test_every_beat_is_a_real_word_start() -> None:
    """拍点必须是逐字时间里某个字的开始时刻（切镜点和拍点表外的延时除外）。"""
    starts = {round(w['start'], 2) for w in SH.WORDS}
    skip = {S4.T0, S5.T0, S6.T0, S7.T0}
    for mod in (S4, S5, S6, S7):
        for e in mod.EVENTS:
            if e not in skip:
                assert round(e, 2) in starts, f'{mod.__name__}: {e} 不是某个字的开始'


def test_film_timeline_is_contiguous_and_cuts_after_words() -> None:
    for a, b in zip(film.SHOTS, film.SHOTS[1:]):
        assert a[2] == b[1]
    for cut in film.CUTS:                            # 切镜点都落在句后停顿里，不切在字中间
        assert not any(w['start'] < cut < w['end'] for w in SH.WORDS)
    assert film.END == S7.T1


def test_shot4_daylight_arrives_on_the_word_and_kun_sits_before_screen_on() -> None:
    assert not S4.is_day(SH.F(S4.DAY) - 1 / SH.FPS) and S4.is_day(SH.F(S4.DAY))
    assert S4.screen_state(SH.F(S4.SCREEN_ON) - 1 / SH.FPS) is None
    assert S4.seated(SH.F(S4.SCREEN_ON))
    assert not S4.seated(SH.F(S4.WALK_IN))
    for k in S4.KEYS:                                # 每次拆卡、打勾都和一次落键同帧
        assert S4.seated_pose(SH.F(k)).hands == K.Hands.KEY_DOWN


def test_shot7_box_opens_only_on_dao_and_card_goes_back_inside() -> None:
    assert S7._card(SH.F(S7.LID_OFF)) == 0
    assert S7._lid(SH.F(S7.LID_OFF) - 1 / SH.FPS) == (0.0, 0.0, 0)
    assert S7._card(SH.F(S7.CARD_DOWN) + 5 / SH.FPS) == 0
    assert S7._lid(SH.F(S7.LID_BACK) + 5 / SH.FPS)[0] == pytest.approx(0.0)


@pytest.mark.parametrize('t', (17.40, 18.55, 22.20, 24.00, 27.50, 32.60, 35.50, 39.25, 41.90, 43.75,
                               47.60, 55.00, 61.10, 62.66, 64.55))
def test_later_frames_render(t: float) -> None:
    frame = film.render(SH.F(t))
    assert frame.shape == (1080, 1920, 3) and frame.dtype == np.uint8
    assert int(frame.max()) - int(frame.min()) > 75


@pytest.mark.parametrize('t', (0.08, 0.95, 4.36, 5.24, 8.12, 9.20, 11.00, 13.54, 16.26, 16.86))
def test_keyframe_renders_with_subtitles(t: float) -> None:
    subs = SubtitleLayer(subtitle_cues(SH.END, (SH.CUT_2, SH.CUT_3)))
    frame = frame_at(t, subs)
    assert frame.shape == (1080, 1920, 3)
    assert frame.dtype == np.uint8
    assert int(frame.max()) - int(frame.min()) > 75
