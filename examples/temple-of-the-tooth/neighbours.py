"""Round the temple: the cloud wall and moat walls, the island, the Queen's Bath, the audience hall, the palace and museums."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import landmark as lm


def build(mp):
    M = lm.materials_again()
    for part in (lm.lake_wall, lm.island, lm.queens_bath, lm.open_hall, lm.palace, lm.grounds):
        part(M)
    lm.forest(mp)
