"""Controlled inspection of a lower taper on the same cached frame."""
from pathlib import Path
import sys,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from grid import dom
import render
t=dom.modifiers['Thin film | display only'].node_group
blend=t.nodes['Retain rock wash']
blend.inputs[1].default_value=.08
blend.inputs[2].default_value=.5
render.main()
