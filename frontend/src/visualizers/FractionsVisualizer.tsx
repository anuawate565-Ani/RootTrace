import { useCallback, useState } from "react";
import * as THREE from "three";
import { ThreeStage } from "./ThreeStage";

function Pie2D({ num, den, color }: { num: number; den: number; color: string }) {
  const cx = 64;
  const cy = 64;
  const r = 52;
  const slices = Array.from({ length: den }, (_, i) => {
    const a1 = (i / den) * Math.PI * 2 - Math.PI / 2;
    const a2 = ((i + 1) / den) * Math.PI * 2 - Math.PI / 2;
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy + r * Math.sin(a1);
    const x2 = cx + r * Math.cos(a2);
    const y2 = cy + r * Math.sin(a2);
    const large = a2 - a1 > Math.PI ? 1 : 0;
    const d = `M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} Z`;
    return (
      <path
        key={i}
        d={d}
        fill={i < num ? color : "#1e293b"}
        stroke="#0f172a"
        strokeWidth="2"
      />
    );
  });
  return (
    <svg viewBox="0 0 128 128" className="h-32 w-32" aria-label={`${num} out of ${den}`}>
      {slices}
    </svg>
  );
}

export function FractionsVisualizer() {
  const [shapeMode, setShapeMode] = useState<"circle" | "bar">("circle");
  const [num1, setNum1] = useState(1);
  const [den1, setDen1] = useState(2);
  const [num2, setNum2] = useState(2);
  const [den2, setDen2] = useState(4);
  const [guideStep, setGuideStep] = useState(0);

  const val1 = num1 / den1;
  const val2 = num2 / den2;
  const isEquivalent = Math.abs(val1 - val2) < 1e-9;

  const buildScene = useCallback(
    (scene: THREE.Scene) => {
      const group = new THREE.Group();

      const buildPie = (num: number, den: number, xOffset: number, activeColor: number) => {
        const radius = 1.45;
        const depth = 0.42;
        for (let i = 0; i < den; i++) {
          const start = (i / den) * Math.PI * 2;
          const end = ((i + 1) / den) * Math.PI * 2;
          const shape = new THREE.Shape();
          shape.moveTo(0, 0);
          shape.absarc(0, 0, radius, start, end - 0.03, false);
          shape.lineTo(0, 0);
          const geo = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false });
          const mat = new THREE.MeshStandardMaterial({
            color: i < num ? activeColor : 0x1e293b,
            roughness: 0.4,
            metalness: 0.15,
          });
          const mesh = new THREE.Mesh(geo, mat);
          mesh.rotation.x = -Math.PI / 2;
          mesh.position.set(xOffset, i < num ? 0.12 : 0, 0);
          group.add(mesh);
        }
      };

      const buildBar = (num: number, den: number, zOffset: number, activeColor: number) => {
        const totalW = 4.2;
        const segW = totalW / den;
        for (let i = 0; i < den; i++) {
          const geo = new THREE.BoxGeometry(segW - 0.05, 0.5, 0.85);
          const mat = new THREE.MeshStandardMaterial({
            color: i < num ? activeColor : 0x1e293b,
            roughness: 0.38,
            metalness: 0.15,
          });
          const mesh = new THREE.Mesh(geo, mat);
          mesh.position.set(-totalW / 2 + segW * (i + 0.5), i < num ? 0.2 : 0, zOffset);
          group.add(mesh);
        }
      };

      if (shapeMode === "circle") {
        buildPie(num1, den1, -1.9, 0x8b5cf6);
        buildPie(num2, den2, 1.9, 0x14b8a6);
      } else {
        buildBar(num1, den1, -0.75, 0x8b5cf6);
        buildBar(num2, den2, 0.75, 0x14b8a6);
      }

      scene.add(group);
      return () => {
        scene.remove(group);
        group.traverse((obj) => {
          if (obj instanceof THREE.Mesh) {
            obj.geometry.dispose();
            if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose());
            else obj.material.dispose();
          }
        });
      };
    },
    [den1, den2, num1, num2, shapeMode]
  );

  const guideSteps = [
    "Step 1: Compare how many equal slices each whole is split into (bottom number).",
    "Step 2: Notice how shading more slices (top number) covers more of the same whole.",
    "Step 3: Try the 1/2 = 2/4 preset — the shaded area matches exactly!",
  ];

  function applyPreset(a: number, b: number, c: number, d: number) {
    setNum1(a);
    setDen1(b);
    setNum2(c);
    setDen2(d);
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setShapeMode("circle")}
            className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium ${shapeMode === "circle" ? "border-violet-400 bg-violet-600/30 text-white" : "border-slate-700 bg-slate-900 text-slate-300"}`}
          >
            3D Fraction Circles
          </button>
          <button
            type="button"
            onClick={() => setShapeMode("bar")}
            className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium ${shapeMode === "bar" ? "border-teal-400 bg-teal-600/30 text-white" : "border-slate-700 bg-slate-900 text-slate-300"}`}
          >
            3D Fraction Bars
          </button>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <button
            type="button"
            onClick={() => applyPreset(1, 2, 2, 4)}
            className="min-h-9 rounded-lg border border-slate-700 bg-slate-900 px-3 text-slate-200 hover:border-teal-400"
          >
            Explore 1/2 = 2/4
          </button>
          <button
            type="button"
            onClick={() => applyPreset(1, 8, 1, 4)}
            className="min-h-9 rounded-lg border border-slate-700 bg-slate-900 px-3 text-slate-200 hover:border-violet-400"
          >
            Compare 1/8 vs 1/4
          </button>
          <button
            type="button"
            onClick={() => applyPreset(3, 8, 2, 5)}
            className="min-h-9 rounded-lg border border-slate-700 bg-slate-900 px-3 text-slate-200 hover:border-violet-400"
          >
            Compare 3/8 vs 2/5
          </button>
        </div>
      </div>

      <ThreeStage
        ariaLabel={`Comparing ${num1}/${den1} and ${num2}/${den2}`}
        buildScene={buildScene}
        fallback={
          <div className="flex flex-wrap items-center justify-around gap-6 py-2">
            <div className="flex flex-col items-center gap-2">
              <Pie2D num={num1} den={den1} color="#8b5cf6" />
              <div className="flex h-6 w-48 overflow-hidden rounded-lg border border-slate-600">
                {Array.from({ length: den1 }, (_, i) => (
                  <div
                    key={i}
                    className={`flex-1 border-r border-slate-950 last:border-r-0 ${i < num1 ? "bg-violet-500" : "bg-slate-800"}`}
                  />
                ))}
              </div>
              <span className="font-semibold text-violet-200">
                {num1}/{den1}
              </span>
            </div>
            <div className="flex flex-col items-center gap-2">
              <Pie2D num={num2} den={den2} color="#14b8a6" />
              <div className="flex h-6 w-48 overflow-hidden rounded-lg border border-slate-600">
                {Array.from({ length: den2 }, (_, i) => (
                  <div
                    key={i}
                    className={`flex-1 border-r border-slate-950 last:border-r-0 ${i < num2 ? "bg-teal-500" : "bg-slate-800"}`}
                  />
                ))}
              </div>
              <span className="font-semibold text-teal-200">
                {num2}/{den2}
              </span>
            </div>
          </div>
        }
      />

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-violet-500/30 bg-slate-900/70 p-4 space-y-3">
          <p className="font-semibold text-violet-200">
            Fraction A: {num1}/{den1} ({(val1 * 100).toFixed(1)}%)
          </p>
          <label className="block text-xs text-slate-300">
            Shaded parts (numerator): {num1}
            <input
              type="range"
              min={0}
              max={den1}
              value={num1}
              onChange={(e) => setNum1(Number(e.target.value))}
              className="mt-1 w-full accent-violet-500"
            />
          </label>
          <label className="block text-xs text-slate-300">
            Equal parts (denominator): {den1}
            <input
              type="range"
              min={2}
              max={12}
              value={den1}
              onChange={(e) => {
                const next = Number(e.target.value);
                setDen1(next);
                if (num1 > next) setNum1(next);
              }}
              className="mt-1 w-full accent-violet-500"
            />
          </label>
        </div>

        <div className="rounded-xl border border-teal-500/30 bg-slate-900/70 p-4 space-y-3">
          <p className="font-semibold text-teal-200">
            Fraction B: {num2}/{den2} ({(val2 * 100).toFixed(1)}%)
          </p>
          <label className="block text-xs text-slate-300">
            Shaded parts (numerator): {num2}
            <input
              type="range"
              min={0}
              max={den2}
              value={num2}
              onChange={(e) => setNum2(Number(e.target.value))}
              className="mt-1 w-full accent-teal-500"
            />
          </label>
          <label className="block text-xs text-slate-300">
            Equal parts (denominator): {den2}
            <input
              type="range"
              min={2}
              max={12}
              value={den2}
              onChange={(e) => {
                const next = Number(e.target.value);
                setDen2(next);
                if (num2 > next) setNum2(next);
              }}
              className="mt-1 w-full accent-teal-500"
            />
          </label>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-700 bg-slate-900/80 p-4 text-sm">
        <p className="font-semibold text-white">
          {isEquivalent
            ? `${num1}/${den1} and ${num2}/${den2} are equivalent — they cover the exact same amount.`
            : val1 > val2
              ? `${num1}/${den1} is greater than ${num2}/${den2}.`
              : `${num2}/${den2} is greater than ${num1}/${den1}.`}
        </p>
        <div className="flex items-center gap-2">
          <span className="text-xs text-teal-200">{guideSteps[guideStep]}</span>
          <button
            type="button"
            onClick={() => setGuideStep((s) => (s + 1) % guideSteps.length)}
            className="min-h-9 rounded-lg border border-slate-600 px-2.5 text-xs text-slate-100"
          >
            Next tip
          </button>
        </div>
      </div>
    </div>
  );
}
