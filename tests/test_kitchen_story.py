"""The kitchen's lines: every one formats for both fishers, and the hints
follow the evening."""

import unittest
from types import SimpleNamespace

from game.locations.kitchen import story

PLAYERS = (SimpleNamespace(character="female"), SimpleNamespace(character="male"))


def every_line():
    lines = [line for _speaker, line in story.HINTS.values()]
    lines += [line for _speaker, line in story.LID_BAIT.values()]
    lines += [story.LID_LIFTED[1], story.CHARRED[1], *story.ITADAKIMASU, *story.GOCHISOSAMA]
    lines += [line for by_stars in story.FEAST_REACTIONS.values()
              for _speaker, line in by_stars.values()]
    lines += [line for _speaker, line in story.RANK_LINES.values()]
    lines += [line for _speaker, line in story.LEAVING + story.LEAVING_WITH_FOOD_READY]
    return lines


class StoryTest(unittest.TestCase):
    def test_every_line_formats_for_both_fishers(self):
        for state in PLAYERS:
            for line in every_line():
                text = story.say(line, state)
                self.assertNotIn("{", text, line)

    def test_names_voices_and_pronouns(self):
        female, male = PLAYERS
        self.assertEqual(story.player_name(female), "Shōtei")
        self.assertEqual(story.player_name(male), "Iketei")
        self.assertEqual(story.player_voice_key(female), "shotei")
        self.assertEqual(story.player_voice_key(male), "player_male")
        self.assertEqual(story.pronouns(female), ("she", "her", "her"))
        self.assertEqual(story.pronouns(male), ("he", "him", "his"))
        self.assertIn("Iketei", story.say(story.RANK_LINES["legendary"][1], male))

    def test_every_speaker_has_a_voice(self):
        speakers = {speaker for speaker, _line in story.HINTS.values()}
        speakers |= {speaker for speaker, _line in story.LID_BAIT.values()}
        speakers |= {story.LID_LIFTED[0], story.CHARRED[0]}
        speakers |= {speaker for speaker, _line in story.LEAVING + story.LEAVING_WITH_FOOD_READY}
        self.assertEqual(speakers - set(story.VOICE_PITCHES), set())

    def test_hints_follow_the_evening(self):
        self.assertEqual(story.hint("rice_kama")[0], story.MUM)
        self.assertEqual(story.hint("rice_hangiri")[0], story.DAD)
        self.assertEqual(story.hint("serve"), story.HINTS["serve"])
        self.assertIsNone(story.hint("feast"))

    def test_trying_to_leave_gets_a_new_line_each_time(self):
        lines = [story.leaving_line("dishes", tries) for tries in range(len(story.LEAVING) + 1)]
        self.assertEqual(lines[:-1], list(story.LEAVING))
        self.assertEqual(lines[-1], story.LEAVING[0])                   # then round again
        self.assertEqual(story.leaving_line("serve", 0), story.LEAVING_WITH_FOOD_READY[0])
        self.assertIn("Iketei", story.say(story.leaving_line("rice_kama", 0)[1], PLAYERS[1]))

    def test_the_dishes_hint_names_only_what_is_left(self):
        _mum, text = story.hint("dishes", ["nigiri", "gyudon", "fried_rice"])
        self.assertEqual(text, "Nigiri at the counter, gyudon and fried rice at the stove - "
                               "any order you like!")
        _mum, text = story.hint("dishes", ["gyudon", "fried_rice"])
        self.assertEqual(text, "Gyudon and fried rice at the stove - any order you like!")
        _mum, text = story.hint("dishes", ["nigiri"])
        self.assertEqual(text, "Only the nigiri left - it's at the counter!")


if __name__ == "__main__":
    unittest.main()
