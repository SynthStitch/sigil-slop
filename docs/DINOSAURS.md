# From sigils to dinosaur variants

**Design proposal.** The current tools generate sigils. This extension would use the same repeatable inputs to art-direct fictional dinosaur models in Blender. Here “mutation” means changing a visual parameter on a digital creature.

## First prototype • One family of three

Start with an original or licensed, rigged ceratopsian mesh. Give it named anchors for the brow, nose, frill rim and flanks. Choose a family word such as BASALT, a seed of 42 and a shield style. Render the parent and two variants with identical lights, camera, scale and pose.

| Creature | Inherited traits | Change |
|---|---|---|
| BASALT-00 | Broad frill, paired horns, silver cheek mark | Parent silhouette |
| BASALT-01 | Same body, horns and cheek mark | Increase frill width by 8% with a shape key |
| BASALT-02 | Same body, frill and cheek mark | Sweep both horn tips back 12° around their anchors |

Keep the parent recognizable. In a contact sheet the viewer should be able to point to the one change in each child.

## Reuse the generator

1. Choose a body template explicitly. Use separate templates for a theropod, a ceratopsian and a stegosaur. Keep their rigs and limb counts fixed.
2. Use the word path as a family emblem. Fit its bounds into a UV patch and turn it into a mask for pigment or roughness. Keep the chrome effect optional. Avoid projecting over eyes or seams.
3. Map selected zones to a small catalog of features. For example, count repeated zones to select a plate pattern. Sample the dorsal guide curve by arc length and instance plates along its local normals in Geometry Nodes. Mirror paired features across the body plane.
4. Give each trait an independent random stream based on family seed, variant ID and trait name. Copy the parent's parameters and edit only selected traits. Record actual values so future code changes cannot silently redesign saved creatures.
5. Use shape keys for proportions, curves for horns and material masks for markings. Clamp values to the template's tested ranges. Check intersections, foot contact, deformations and silhouette across several poses.

## Example proposed record

```json
{
  "template": "ceratopsian-v1",
  "family": "BASALT",
  "seed": 42,
  "parent": "BASALT-00",
  "variant": "BASALT-02",
  "changes": {"horn_sweep_delta_degrees": 12},
  "locked": ["body", "frill", "markings", "rig"]
}
```

Build a separate Blender scene script for this. The chrome renderer clears its scene and expects 2D strokes. A creature builder should load a copy of the template, preserve the rig, apply the record and save each variant separately. With Blender MCP, work in a disposable scene and inspect front, side and three-quarter views before batch rendering.
