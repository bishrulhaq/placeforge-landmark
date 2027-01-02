"""Potala Square, south of Beijing Road: the tall stone memorial at its south end, as a plain shape."""
import bmesh, os, sys
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from landmark import materials, STONE, TRIM


def square(bm):
    """The square south of Beijing Road: its paving, the tall stone memorial at its south end and two flag masts."""
    z = pf.gz(0, -470)
    box(bm, -11, -520, 11, -498, z - 0.5, z + 1.2, STONE)
    box(bm, -7, -516, 7, -502, z + 1.2, z + 2.6, TRIM)
    loft(bm, [rect(0, -509, 8.5, 5.5, z + 2.6), rect(0, -509, 5.5, 3.6, z + 26), rect(0, -509, 4.2, 2.8, z + 33)], TRIM)
    hip(bm, 0, -509, 5.0, 3.4, z + 33, z + 37, 0.6, 0.4, TRIM)

def build(mp):
    M = materials()
    b = bmesh.new()
    square(b)
    done("square_memorial", b, M)
