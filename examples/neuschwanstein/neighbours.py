"""What stands round the castle: the surveyed houses of Hohenschwangau and Schwangau, Hohenschwangau Castle, and Marienbruecke over the
Poellat gorge with its waterfall, and what moves: the Tegelberg cable car, rowing boats on the Alpsee, paragliders. The mountains come from `pf relief` (map/relief.*)."""
import sys
import pf_core as pf
sys.path.insert(0, pf.PROJECT)
import gorge
import hohenschwangau
import lodtown
import marienbruecke
import movers


def build(mp):
    lodtown.build(mp)
    hohenschwangau.build(mp)
    marienbruecke.build(mp)
    gorge.build(mp)
    movers.build(mp)
