# Atlas tool reference

[Português](FERRAMENTAS.md)

| Tool | Source artwork | Editor behavior |
|---|---|---|
| Objects | One image, optionally transparent | Individual movable, scalable props |
| Paths | Horizontal strip | Repeated along straight and curved paths |
| Patterns | Seamless texture | Repeated inside a shape |
| Terrain | Seamless image, converted to PNG | Brush painting and blending |
| Simple floors | Square sheet of 4 × 4 cells, resized to 1024 × 1024 | Grid-based floor tiles |
| Walls | Horizontal body and end cap (`end.png`) | Repeats along segments and fits caps to their height |
| Doors and windows | 200 × 200 or 256 × 256 image | One-cell opening normalized to 256 × 256 |
| Roofs | Opaque square tiles and continuous horizontal edge, ridge and hip strips | Faces, eaves, ridge and diagonal joints. Transparent margins above and below the edge allow centering. |
| Materials | Opaque square fill and horizontal border | Painted region with a matching outline |
| Caves | Opaque square floor and continuous wall strip | Floor and enclosing cave wall |
| Lights | Opaque square grayscale mask with tonal variation | 1024 × 1024 mask. Bright areas emit more light. The editor controls color and range. |

Top-level folders `paths`, `patterns` and `terrain` suggest basic tools. New images under `tilesets`, `walls`, `portals`, `roofs`, `materials`, `caves` and `lights` await individual review. Other images default to objects unless manual review is enabled. Multi-part styles use distinct images. Suggestions look for matching stems such as `end`, `edge`, `ridge`, `hip`, `border` and `wall` in the same folder.
