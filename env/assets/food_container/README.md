# Food container

The four visual meshes come from the [grab_container training assets on dev](https://github.com/rammp-org/rammp-kitchen-capability-engines/tree/dev/capabilities/grab_container/training). Their radial profiles are in `mesh.py` and the measurement notes are in `reports/table.md` there. The source OBJs already use +Z up. These copies use metres, with a common origin at the centre of the jar base. The lid is seated 85.3 mm above the base. Coincident vertices were welded and the faces triangulated for MuJoCo.

The measured dimensions are the **84.3 mm maximum brim radius** and **55 mm brim height** above the support. The mesh profiles estimate a 47 mm flat base radius, 55 mm maximum glass radius, 86.5 mm glass height, 53.3 mm brim inner radius, 4 mm brim thickness, and 101.1 mm total height with the lid. Sleeve profile, material appearance and lid fit are also estimates.

Collision uses a base disc, 24 boxes each for the hollow wall and brim, and an optional lid disc. The brim box corners trace the measured outer radius. The sleeve is visual only. The empty container mass (0.30 kg), cylinder-based inertia, and MuJoCo sliding, torsional and rolling friction values (0.75, 0.005, 0.0001) are assumed. Set mass, friction and lid presence in `env/kitchen.yaml`.

Placements change the station's colliders only when the container is enabled. `microwave` replaces the shell's solid box collider with the five cavity panels and a turntable disc, so the jar can stand inside. `fridge` adds a box collider to the lower shelf. The default build has neither change.
