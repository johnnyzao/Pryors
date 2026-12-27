# Moving targets

Use the [preparation sheet](preparation.md) for every handoff. Record the driver, follower, reference frame, active interval, weight curve and release event per phase. Split independent hands into separate chains. Example for a transferable item:

| Phase | Driver | Follower | Check |
|---|---|---|---|
| Approach | Item on support | Palm and fingers | Approach normal and reach |
| Grip and transport | Hand | Item | Preserve world pose at pickup and local grip afterwards |
| Insertion | Moving opening | Hand carrying item | Follow the local path without driving the opening back |
| Release | Receiving support or physics | Item | Preserve pose and relevant velocity at transfer |
| Exit | Opening until clear, then gesture | Empty hand | Clear rim before fading correction |

Preserve the project's weapon rules. Do not infer the driver from proximity. Resolve upstream body layers and target motion at the same timestamp before solving the dependent limb. Recheck after late layers. Avoid feedback through a shared torso or an item attached to the solving hand.

Try FK for unconstrained motion. Bake authoring IK when the relative geometry repeats. Compare the baked result across body proportions, independent target movement and additive layers. If these disturb contact, test runtime IK over the base motion, easing in before precision is needed and out after release or clearance. Record why the simplest passing method works. Fix reach, timing or the base pose when the solver has to rescue the gesture.
