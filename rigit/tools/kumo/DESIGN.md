# The Kumo in the game

- A truck file of its own, `rigit_kumo.truck`, written by `build_kumo.py` with the tools of `../truck/build_truck.py`. Sections and the config string work the same way
- Node names are the truck's wherever a script or the engine looks one up: `fr_A1..A5, B0..B3` (`fr_A3?d`, `A4?d`, `A5?d` in exactly the same spot), `fr_ST`, `fr_RT`, `h?_AI/AO/BL/BU/SA`, `ax_?I/O/U`, `ax_DB/DT`, `en_*`, `tr_*`, `cb_*`, `ex_T`, `fr_HT/HF`
- `Rig.frame` 4 = Kumo. The body (slot `cab`: `cab_kumo_sedan, _coupe, _wagon, _ute`) belongs to it like a VIN: never comes off, never swapped
- Slots both share keep their id (engine, wheels, doors ...). What differs per vehicle (place, mesh, what blocks what) comes from accessor functions that take the Rig
- Meshes: `export_kumo.py`, prefix `pickup_k_`, painted parts on `pickup_palette`, everything else on `pickup_kpal`
- Front: strut drawn, arms simulated (the upper one can't be seen). Rear: strut and links, each side on its own
- Engines per manufacturer: 224P, 256P, 306P, 214D, transverse, gearbox on the driver's side
