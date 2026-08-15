"""
EXERCISE 2 — The options that make dataclasses actually useful
==============================================================

GOAL
    frozen=True, order=True, __post_init__ validation, field(compare=False,
    repr=False), nested dataclasses, and asdict().

HOW TO RUN
    python -m unittest exercise_2_playlist.py -v

    Work top to bottom. Run the tests after each task — later tasks depend
    on earlier ones, so expect errors from tasks you haven't reached yet.
"""

from dataclasses import dataclass, field, asdict
import unittest


# ---------------------------------------------------------------------------
# YOUR CODE HERE
# ---------------------------------------------------------------------------
# TASK 2a. Make Track a FROZEN dataclass (immutable) with ORDERING enabled.
#          Fields, in this exact order — order matters for sorting:
#            duration_seconds: int
#            title: str
#            artist: str
#            play_count: int = 0
#
#          With order=True, Python compares fields top to bottom like a
#          tuple, so tracks sort by duration first. Frozen means assigning
#          to a field raises FrozenInstanceError — and it also makes the
#          object hashable, so it can go in a set or be a dict key.
#
#          Make play_count invisible to both comparison and repr:
#            play_count: int = field(default=0, compare=False, repr=False)
#          Think about why: two tracks are "the same song" regardless of
#          how many times you played each copy.
#
# TASK 2b. Add a __post_init__ to Track that raises
#          ValueError("duration must be positive") when duration_seconds <= 0.
#          __post_init__ runs right after the generated __init__ — it's where
#          validation and derived values go.
#
# TASK 2c. Add a read-only property `minutes` returning duration_seconds / 60.
#          A property is NOT a field: no annotation, so the dataclass ignores
#          it. It won't appear in __init__, __repr__, or asdict().

@dataclass(frozen=True, order=True)
class Track:
    duration_seconds: int
    title: str
    artist: str
    play_count: int = field(default=0, compare=False, repr=False)

    def __post_init__(self):
        if self.duration_seconds <= 0:
            raise ValueError("duration must be positive")

    @property
    def minutes(self) -> float:
        return self.duration_seconds / 60

# TASK 2d. Make Playlist a plain (mutable) dataclass holding other dataclasses:
#            name: str
#            tracks: list[Track]  -> defaults to empty list via default_factory
#
#          Add these methods:
#            add(self, track)          -> append and return None
#            total_seconds(self)       -> sum of every track's duration
#            longest(self)             -> the longest Track, or None if empty
#                                         (max() works because order=True)
#            sorted_tracks(self)       -> new list sorted shortest -> longest
#                                         (sorted() works for the same reason)

@dataclass
class Playlist:
    name: str
    tracks: list[Track] = field(default_factory=list)

    def add(self, track: Track) -> None:
        self.tracks.append(track)

    def total_seconds(self) -> int:
        return sum(t.duration_seconds for t in self.tracks)

    def longest(self) -> Track | None:
        return max(self.tracks) if self.tracks else None

    def sorted_tracks(self) -> list[Track]:
        return sorted(self.tracks)

# ---------------------------------------------------------------------------
# TESTS — do not edit.
# ---------------------------------------------------------------------------
def sample():
    return [
        Track(210, "Blue", "Artist A"),
        Track(180, "Red", "Artist B"),
        Track(300, "Green", "Artist C"),
    ]


class TestTrack(unittest.TestCase):

    def test_frozen_blocks_assignment(self):
        t = Track(200, "Blue", "Artist A")
        with self.assertRaises(Exception):
            t.duration_seconds = 999

    def test_frozen_makes_it_hashable(self):
        a = Track(200, "Blue", "Artist A")
        b = Track(200, "Blue", "Artist A")
        self.assertEqual(len({a, b}), 1, "equal tracks should hash the same")

    def test_ordering_by_first_field(self):
        self.assertLess(Track(100, "Z", "Z"), Track(200, "A", "A"))

    def test_play_count_excluded_from_compare_and_repr(self):
        a = Track(200, "Blue", "Artist A", play_count=0)
        b = Track(200, "Blue", "Artist A", play_count=57)
        self.assertEqual(a, b, "play_count should not affect equality")
        self.assertNotIn("play_count", repr(a))

    def test_post_init_validation(self):
        with self.assertRaises(ValueError):
            Track(0, "Bad", "Artist")
        with self.assertRaises(ValueError):
            Track(-5, "Bad", "Artist")

    def test_minutes_property_is_not_a_field(self):
        t = Track(90, "Blue", "Artist A")
        self.assertAlmostEqual(t.minutes, 1.5)
        self.assertNotIn("minutes", asdict(t))


class TestPlaylist(unittest.TestCase):

    def test_defaults_to_empty(self):
        self.assertEqual(Playlist("Chill").tracks, [])

    def test_add_and_totals(self):
        p = Playlist("Chill")
        for t in sample():
            p.add(t)
        self.assertEqual(len(p.tracks), 3)
        self.assertEqual(p.total_seconds(), 690)

    def test_longest(self):
        self.assertIsNone(Playlist("Empty").longest())
        self.assertEqual(Playlist("Chill", sample()).longest().title, "Green")

    def test_sorted_tracks(self):
        titles = [t.title for t in Playlist("Chill", sample()).sorted_tracks()]
        self.assertEqual(titles, ["Red", "Blue", "Green"])

    def test_asdict_walks_nested_dataclasses(self):
        """asdict() recurses: nested Tracks become plain dicts. Handy for JSON."""
        data = asdict(Playlist("Chill", sample()))
        self.assertEqual(data["name"], "Chill")
        self.assertIsInstance(data["tracks"][0], dict)
        self.assertEqual(data["tracks"][0]["title"], "Blue")

    def test_equality_is_structural(self):
        self.assertEqual(Playlist("Chill", sample()), Playlist("Chill", sample()))


if __name__ == "__main__":
    unittest.main(verbosity=2)