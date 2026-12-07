import unittest
from unittest import mock

import main
import steamweb


def layout(url, title, official=False, recommended=False, playtime=0, deck=False, subs=None, pid=""):
    c = {"title": title, "url": url, "playtime": playtime, "official": official, "recommended": recommended,
         "id": pid, "deck": deck}
    if subs is not None:
        c["subs"] = subs
    return c


WASD = layout("template://controller_neptune_wasd.vdf", "Клавиатура (WASD) и мышь", official=True, recommended=True)
RAIRU = layout("workshop://2794322445", "RaiRu's Steam Deck Layout", deck=True, subs=200)
EMPTY_DECK = layout("workshop://3798246510", "DaHerv scrap mech", deck=True, subs=0)
ESSENTIAL = layout("workshop://1240024167", "Scrap Mechanic Essential", playtime=64493, subs=2068)
OWN = layout("workshop://111", "Official Steam Deck", official=True, recommended=True)


class ChooseLayout(unittest.TestCase):
    def test_template_marked_official_gives_way_to_most_popular_deck_layout(self):
        # Arrange
        layouts = {"official": [WASD], "workshop": [ESSENTIAL, EMPTY_DECK, RAIRU]}

        # Act
        url, _, _ = main.choose_layout(layouts, "none")

        # Assert
        self.assertEqual("workshop://2794322445", url)

    def test_without_subscribed_deck_layouts_the_most_subscribed_wins(self):
        # Arrange
        long_played = layout("workshop://1", "Long played", playtime=90000, subs=10)
        subscribed = layout("workshop://2", "Subscribed", playtime=100, subs=500)
        layouts = {"official": [], "workshop": [EMPTY_DECK, long_played, subscribed]}

        # Act
        url, _, _ = main.choose_layout(layouts, "none")

        # Assert
        self.assertEqual("workshop://2", url)

    def test_template_marked_official_is_kept_when_community_has_nothing(self):
        # Arrange
        layouts = {"official": [WASD], "workshop": []}

        # Act
        url, _, _ = main.choose_layout(layouts, "none")

        # Assert
        self.assertEqual("template://controller_neptune_wasd.vdf", url)

    def test_developer_own_layout_beats_community(self):
        # Arrange
        layouts = {"official": [WASD, OWN], "workshop": [RAIRU]}

        # Act
        url, _, _ = main.choose_layout(layouts, "full")

        # Assert
        self.assertEqual("workshop://111", url)


class LayoutSubscriptions(unittest.TestCase):
    def test_community_layouts_get_their_subscriptions(self):
        # Arrange
        layouts = {"official": [WASD], "workshop": [layout("workshop://5", "A", pid="5"),
                                                   layout("workshop://6", "B", pid="6")]}

        # Act
        with mock.patch.object(main.steamweb, "layout_subscriptions", return_value={"5": 200}) as fetch:
            got = main.with_subscriptions(layouts)

        # Assert
        fetch.assert_called_once_with(["5", "6"])
        self.assertEqual([200, 0], [c["subs"] for c in got["workshop"]])

    def test_subscriptions_are_read_from_steam_answer(self):
        # Arrange
        answer = {"response": {"publishedfiledetails": [
            {"publishedfileid": "2794322445", "lifetime_subscriptions": 200},
            {"publishedfileid": "9", "result": 9}]}}

        # Act
        with mock.patch.object(steamweb, "get_json", return_value=answer):
            subs = steamweb.layout_subscriptions(["2794322445", "9"])

        # Assert
        self.assertEqual({"2794322445": 200}, subs)

    def test_steam_unreachable_means_no_subscriptions(self):
        # Arrange
        broken = mock.Mock(side_effect=OSError("offline"))

        # Act
        with mock.patch.object(steamweb, "get_json", broken):
            subs = steamweb.layout_subscriptions(["1"])

        # Assert
        self.assertEqual({}, subs)


if __name__ == "__main__":
    unittest.main()
