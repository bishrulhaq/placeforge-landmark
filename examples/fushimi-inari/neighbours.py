"""Everything round the gate: shrine yards, halls, the torii paths and the forest (the code is in landmark.py)."""
import bpy


def build(mp):
    bpy.app.driver_namespace["fushimi"]["around"](mp)
