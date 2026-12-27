# Map Object List Template (required per map)

Fill this for each of the 8 maps. This is the exact format to keep map assembly auditable.

## Map: <Name>
- Scene: `Assets/_Project/Scenes/Maps/Match_<Name>.unity`
- Size: <W x D meters>
- Theme: <short>
- Lighting: <URP settings / skybox / fog>
- NavMesh: baked (Y/N)
- Occlusion: baked (Y/N)

## Zones
| Zone | Purpose | Bounds (min/max) | Notes |
|---|---|---|---|
| A Site | Bomb plant |  |  |
| B Site | Bomb plant |  |  |
| CT Spawn | Spawn |  |  |
| T Spawn | Spawn |  |  |

## Object list
| Object ID | Prefab/Model | Category | X | Y | Z | RotX | RotY | RotZ | ScaleX | ScaleY | ScaleZ | Material | Collider | Notes |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| DT_BLD_001 | Building_Shop_01 | Building | 0 | 0 | 0 | 0 | 90 | 0 | 1 | 1 | 1 | M_Concrete | Box |  |

## Required per map
- CT/T/FFA spawn points (empties with `SpawnPoint` component)
- A/B bomb site volumes (`BombSite`)
- Cover props with colliders
- Navigation mesh
- Audio ambience zones
- Minimap bounds object
