import { useCallback, useState } from "react";
import * as THREE from "three";
import { ThreeStage } from "./ThreeStage";

type ShapeKind = "cube" | "cuboid" | "prism" | "pyramid";

export function GeometryVisualizer() {
  const [shape, setShape] = useState<ShapeKind>("cuboid");
  const [length, setLength] = useState(4);
  const [width, setWidth] = useState(3);
  const [height, setHeight] = useState(5);
  const [wireframe, setWireframe] = useState(false);

  const l = length;
  const w = shape === "cube" ? length : width;
  const h = shape === "cube" ? length : height;

  const stats =
    shape === "cube"
      ? {
          faces: 6,
          edges: 12,
          vertices: 8,
          volume: l * l * l,
          surfaceArea: 6 * l * l,
        }
      : shape === "cuboid"
        ? {
            faces: 6,
            edges: 12,
            vertices: 8,
            volume: l * w * h,
            surfaceArea: 2 * (l * w + l * h + w * h),
          }
        : shape === "prism"
          ? {
              faces: 5,
              edges: 9,
              vertices: 6,
              volume: Number((0.5 * l * w * h).toFixed(2)),
              surfaceArea: Number(
                (l * w + l * h + w * h + Math.sqrt(l * l + w * w) * h).toFixed(2)
              ),
            }
          : {
              faces: 5,
              edges: 8,
              vertices: 5,
              volume: Number(((l * l * h) / 3).toFixed(2)),
              surfaceArea: Number(
                (l * l + 2 * l * Math.sqrt((l / 2) ** 2 + h * h)).toFixed(2)
              ),
            };

  const buildScene = useCallback(
    (scene: THREE.Scene) => {
      const s = 0.45;
      let geo: THREE.BufferGeometry;
      if (shape === "cube") {
        geo = new THREE.BoxGeometry(l * s, l * s, l * s);
      } else if (shape === "cuboid") {
        geo = new THREE.BoxGeometry(l * s, h * s, w * s);
      } else if (shape === "prism") {
        const tri = new THREE.Shape();
        tri.moveTo((-l * s) / 2, (-w * s) / 2);
        tri.lineTo((l * s) / 2, (-w * s) / 2);
        tri.lineTo((-l * s) / 2, (w * s) / 2);
        tri.closePath();
        geo = new THREE.ExtrudeGeometry(tri, { depth: h * s, bevelEnabled: false });
        geo.center();
      } else {
        geo = new THREE.ConeGeometry((l * s * Math.SQRT2) / 2, h * s, 4);
        geo.rotateY(Math.PI / 4);
      }
      const mat = new THREE.MeshStandardMaterial({
        color: shape === "pyramid" ? 0x14b8a6 : 0x8b5cf6,
        roughness: 0.35,
        metalness: 0.2,
        wireframe,
      });
      const mesh = new THREE.Mesh(geo, mat);
      const edgesGeo = new THREE.EdgesGeometry(geo);
      const lines = new THREE.LineSegments(
        edgesGeo,
        new THREE.LineBasicMaterial({ color: 0x99f6e4 })
      );
      scene.add(mesh);
      scene.add(lines);
      return () => {
        scene.remove(mesh);
        scene.remove(lines);
        geo.dispose();
        mat.dispose();
        edgesGeo.dispose();
        (lines.material as THREE.Material).dispose();
      };
    },
    [h, l, shape, w, wireframe]
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-2">
          {(["cube", "cuboid", "prism", "pyramid"] as ShapeKind[]).map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => setShape(k)}
              className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium capitalize ${shape === k ? "border-violet-400 bg-violet-600/30 text-white" : "border-slate-700 bg-slate-900 text-slate-300"}`}
            >
              {k === "prism" ? "Triangular Prism" : k === "pyramid" ? "Square Pyramid" : k}
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={() => setWireframe((v) => !v)}
          className="min-h-10 rounded-xl border border-slate-600 bg-slate-900 px-3 text-xs text-slate-100"
        >
          {wireframe ? "Solid View" : "Wireframe View"}
        </button>
      </div>

      <ThreeStage
        ariaLabel={`3D ${shape} model with volume ${stats.volume} and surface area ${stats.surfaceArea}`}
        buildScene={buildScene}
        fallback={
          <div className="flex flex-col items-center py-3 text-center gap-2">
            <svg viewBox="0 0 200 130" className="h-36 w-52">
              {shape === "pyramid" ? (
                <polygon points="100,15 35,105 165,105" fill="rgba(20,184,166,0.3)" stroke="#2dd4bf" strokeWidth="2.5" />
              ) : shape === "prism" ? (
                <polygon points="30,105 120,105 75,30" fill="rgba(139,92,246,0.3)" stroke="#a78bfa" strokeWidth="2.5" />
              ) : (
                <>
                  <rect x="45" y="40" width="90" height="70" fill="rgba(139,92,246,0.3)" stroke="#a78bfa" strokeWidth="2.5" />
                  <polygon points="45,40 75,20 165,20 135,40" fill="rgba(59,130,246,0.28)" stroke="#60a5fa" strokeWidth="2" />
                  <polygon points="135,40 165,20 165,90 135,110" fill="rgba(20,184,166,0.25)" stroke="#2dd4bf" strokeWidth="2" />
                </>
              )}
            </svg>
            <span className="text-xs text-slate-300 capitalize">
              2D Schematic — {shape}{" "}
              {shape === "pyramid" ? `(base ${l} × ${l}, h=${h})` : `(${l} × ${w} × ${h})`}
            </span>
          </div>
        }
      />

      <div className="grid gap-4 md:grid-cols-3 text-xs text-slate-300">
        <label className="rounded-xl border border-slate-700 bg-slate-900/70 p-3 space-y-1">
          <span>{shape === "cube" ? "Edge" : "Length / Base"}: {length} cm</span>
          <input type="range" min={1} max={8} value={length} onChange={(e) => setLength(Number(e.target.value))} className="w-full accent-violet-500" />
        </label>
        {shape !== "cube" && shape !== "pyramid" ? (
          <label className="rounded-xl border border-slate-700 bg-slate-900/70 p-3 space-y-1">
            <span>Width: {width} cm</span>
            <input type="range" min={1} max={8} value={width} onChange={(e) => setWidth(Number(e.target.value))} className="w-full accent-blue-500" />
          </label>
        ) : null}
        {shape !== "cube" ? (
          <label className="rounded-xl border border-slate-700 bg-slate-900/70 p-3 space-y-1">
            <span>Height: {height} cm</span>
            <input type="range" min={1} max={8} value={height} onChange={(e) => setHeight(Number(e.target.value))} className="w-full accent-teal-500" />
          </label>
        ) : null}
      </div>

      <div className="grid gap-3 sm:grid-cols-5 text-center">
        {[
          { label: "Volume", value: `${stats.volume} cm³` },
          { label: "Surface Area", value: `${stats.surfaceArea} cm²` },
          { label: "Faces", value: stats.faces },
          { label: "Edges", value: stats.edges },
          { label: "Vertices", value: stats.vertices },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-700/80 bg-slate-900/80 p-3">
            <p className="text-xs text-slate-400">{card.label}</p>
            <p className="text-lg font-bold text-white">{card.value}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
