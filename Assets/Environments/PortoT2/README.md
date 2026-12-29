# T2 hotel on Rua de Rocha Leao

[Graded.blend](Graded.blend) is the source for the fitted hotel. Keep the ten [sections](sections.json) together. The structure, approach and furniture use complex collision. The three detail sections do not block movement. The approach is asymmetric and fixes the orientation of the hotel on the slope.

The Porto T2 subsystem places the ten assets from `Content/Pryors/Environments/Porto/T2` and removes the matching placeholder pieces when the world starts. The entrance is on the street side. No rear access was added.

The Development test ran 21 routes at each of 250 and 600 cm/s with a connected client. The server measured the paths and camera clearance. The client log confirmed the absence of unresolved movement bases. This check does not evaluate rendering.
