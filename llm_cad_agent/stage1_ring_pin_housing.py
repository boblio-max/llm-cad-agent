#!/usr/bin/env python3
"""
Stage 1 fixed ring pin housing (3D-printable, PETG recommended for wear)
- Cylindrical stator ring: ~50 mm OD x 38 mm ID x 12 mm tall
- 11 equally spaced internal semicircular pin pockets for 3 mm steel dowel roller pins
  (forms a 10:1 cycloidal stage: i = N_r - 1)
- Integrated mounting flange with standoff/mounting holes to mate to PART 1
- Central opening for the eccentric/cycloid assembly

Units: mm (CadQuery default)
"""

import math
import cadquery as cq


# -----------------------------
# Dimensions (top-level vars)
# -----------------------------
# Main ring body
OD = 50.0                # Outer diameter of stator ring (mm)
ID = 38.0                # Inner diameter / central bore (mm) for eccentric/cycloid assembly
RING_HEIGHT = 12.0       # Ring height (mm)

# Pin pockets (11x for 3 mm steel dowel roller pins)
NUM_PINS = 11
PIN_DIAMETER = 3.0
PIN_RADIUS = PIN_DIAMETER / 2.0  # 1.5 mm
POCKETS_EQUAL_SPACING_DEG = 360.0 / NUM_PINS  # ~32.727 deg

# Approximate pocket placement (TODO: verify exact pitch/shape per final cycloid design)
# Place pocket centers in the mid-wall region of the ring.
POCKET_CENTER_RADIUS = (OD / 2.0 + ID / 2.0) / 2.0  # 22.0 mm
POCKET_CUT_DEPTH = RING_HEIGHT  # through cut for simplicity; TODO: refine to true semicircular recess if needed
POCKET_FEATURE_RADIUS = PIN_RADIUS  # 1.5 mm

# Integrated mounting flange (to mate to PART 1)
FLANGE_ENABLED = True
FLANGE_OD = 62.0         # Outer diameter of flange (mm)  # TODO: verify from PART 1 mating
FLANGE_THICKNESS = 3.0   # Flange thickness added below/around ring base (mm)  # TODO: verify
FLANGE_Z_OFFSET = 0.0    # Place flange at bottom (Z=0 base) extending downward? Or as an added ring at bottom.
                         # Here we model flange as an added annular plate under the main ring: total base at Z=0.

# Mounting / standoff holes in flange (pattern)
NUM_MOUNT_HOLES = 4
MOUNT_HOLE_DIAMETER = 3.2  # clearance for M3 (common)  # TODO: verify fastener
MOUNT_HOLE_PCD = 56.0      # Pitch circle diameter for mounting holes (mm)  # TODO: verify from PART 1
MOUNT_HOLE_COUNTERBORE_DIA = 6.0   # optional counterbore  # TODO: verify
MOUNT_HOLE_COUNTERBORE_DEPTH = 1.5  # optional  # TODO: verify
USE_COUNTERBORE = False  # set True if desired

# Central opening note: ID defines the central bore for eccentric/cycloid assembly (already in ring)


# -----------------------------
# Helper functions
# -----------------------------
def add_pin_pockets(base_solid: cq.Workplane, height: float) -> cq.Workplane:
    """
    Cut NUM_PINS equally spaced pocket features into the ring.
    Implemented as circular through-cuts at POCKET_CENTER_RADIUS for manufacturability clarity.
    TODO: Replace with true semicircular internal pockets if required by design.
    """
    result = base_solid
    # Work on the top face to cut down through the height
    result = (
        result.faces(">Z")
        .workplane()
        .polarArray(
            radius=POCKET_CENTER_RADIUS,
            startAngle=0.0,
            angle=360.0,
            count=NUM_PINS,
            fill=True,
        )
        .circle(POCKET_FEATURE_RADIUS)
        .cutThruAll()
    )
    return result


def add_mounting_flange_and_holes(ring_solid: cq.Workplane) -> cq.Workplane:
    """
    Add an integrated mounting flange under the main ring and cut mounting holes.
    Flange is an annular disk from FLANGE_OD down to inner support near OD of ring.
    """
    if not FLANGE_ENABLED:
        return ring_solid

    # Build flange as a new solid positioned below Z=0? Or add to the same part.
    # Easier: create flange plate at Z = -FLANGE_THICKNESS .. 0, outer FLANGE_OD, inner = OD (or slightly less)
    flange = (
        cq.Workplane("XY")
        .workplane(offset=-FLANGE_THICKNESS)
        .circle(FLANGE_OD / 2.0)
        .circle(OD / 2.0)  # match ring outer diameter interface
        .extrude(FLANGE_THICKNESS)
    )

    # Union flange with ring (ring currently spans Z=0..RING_HEIGHT)
    combined = ring_solid.union(flange)

    # Cut mounting holes through flange (and into ring area if desired) — through flange thickness
    combined = (
        combined.faces("<Z")
        .workplane(offset=FLANGE_THICKNESS)  # move to flange bottom face context
        .polarArray(
            radius=MOUNT_HOLE_PCD / 2.0,
            startAngle=0.0,
            angle=360.0,
            count=NUM_MOUNT_HOLES,
            fill=True,
        )
    )

    if USE_COUNTERBORE:
        combined = (
            combined.cboreHole(
                MOUNT_HOLE_DIAMETER,
                MOUNT_HOLE_COUNTERBORE_DIA,
                MOUNT_HOLE_COUNTERBORE_DEPTH,
                depth=FLANGE_THICKNESS + 0.5,  # through flange
            )
        )
    else:
        combined = combined.hole(MOUNT_HOLE_DIAMETER, depth=FLANGE_THICKNESS)

    return combined


# -----------------------------
# Build the part
# -----------------------------
def build_stage1_ring_housing() -> cq.Workplane:
    """
    Build Stage 1 fixed ring pin housing:
    - Main cylindrical ring: OD 50, ID 38, height 12
    - 11 internal pocket cuts for 3 mm pins
    - Integrated mounting flange with mounting holes
    """
    # Main ring: outer cylinder minus inner bore
    ring = (
        cq.Workplane("XY")
        .circle(OD / 2.0)
        .circle(ID / 2.0)
        .extrude(RING_HEIGHT)
    )

    # Add 11 equally spaced pin pockets
    ring = add_pin_pockets(ring, RING_HEIGHT)

    # Add mounting flange and holes
    ring = add_mounting_flange_and_holes(ring)

    return ring


# -----------------------------
# Export
# -----------------------------
if __name__ == "__main__":
    result = build_stage1_ring_housing()
    cq.exporters.export(result, "STEP", "part.step")