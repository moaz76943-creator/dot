# Generic cyclorama geometry
Optional continuous camera-facing studio sweep: a planar floor, sampled quarter-circle and tall rear wall. Use with the existing Three.js and PBR-studio-lab lighting rig, not as a replacement renderer or a forced visual template. Width/front/curveStart/radius/height/segments are scene units, all bounded. Floor y=0; extend from z=front towards negative z; position support below the subject. Normal smoothing is delegated to the render adapter. One default mesh has 70 vertices and 68 triangles.

Example for an existing trusted Three scene:
```js
const {positions,indices}=cycloramaGrid();
const g=new T.BufferGeometry();
g.setAttribute('position',new T.BufferAttribute(positions,3));
g.setIndex(new T.BufferAttribute(indices,1));g.computeVertexNormals();
const backdrop=new T.Mesh(g,new T.MeshStandardMaterial({color:0x31404b,roughness:.87}));
scene.add(backdrop);
```
Check framing of the actual subject and backdrop under the chosen camera; the helper does not promise every camera avoids seeing edges. A continuous environment avoids a straight seam but cannot guarantee photoreal material, contact shadows, measured performance, or cinematic composition. A light with actual shadow casting and deliberately chosen fill/reflectors is still needed; no fake baked highlight or empirical physical claim. Tests are synthetic geometry-only, no native media or production evidence included.
```sh
node --test cyclorama.test.mjs
```
