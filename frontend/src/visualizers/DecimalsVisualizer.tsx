import { useCallback, useState } from "react";
import * as THREE from "three";
import { ThreeStage } from "./ThreeStage";

export function DecimalsVisualizer() {
  const [hundredths, setHundredths] = useState(40);
  const [compareHundredths, setCompareHundredths] = useState(38);

  const valA = hundredths / 100;
  const valB = compareHundredths / 100;
  const tenthsA = Math.floor(hundredths / 10);
  const remA = hundredths % 10;

  const buildScene = useCallback(
    (scene: THREE.Scene) => {
      const group = new THREE.Group();
      const renderGrid = (count: number, xOffset: number, activeColor: number) => {
        const size = 0.24;
        const gap = 0.27;
        for (let i = 0; i < 100; i++) {
          const row = Math.floor(i / 10);
          const col = i % 10;
          const active = i < count;
          const geo = new THREE.BoxGeometry(size, active ? 0.35 : 0.08, size);
          const mat = new THREE.MeshStandardMaterial({
            color: active ? activeColor : 0x1e293b,
            roughness: 0.4,
          });
          const mesh = new THREE.Mesh(geo, mat);
          mesh.position.set(xOffset + (col - 4.5) * gap, active ? 0.14 : 0, (row - 4.5) * gap);
          group.add(mesh);
        }
      };
      renderGrid(hundredths, -1.8, 0x8b5cf6);
      renderGrid(compareHundredths, 1.8, 0x14b8a6);
      scene.add(group);
      return () => {
        scene.remove(group);
        group.traverse((o) => {
          if (o instanceof THREE.Mesh) {
            o.geometry.dispose();
            if (Array.isArray(o.material)) o.material.forEach((m) => m.dispose());
            else o.material.dispose();
          }
        });
      };
    },
    [compareHundredths, hundredths]
  );

  return (
    <div className="space-y-5">
      <ThreeStage
        ariaLabel={`Decimal place value blocks comparing ${valA.toFixed(2)} and ${valB.toFixed(2)}`}
        buildScene={buildScene}
        fallback={
          <div className="flex flex-wrap justify-around gap-6 py-2">
            {[
              { id: "A", label: valA.toFixed(2), count: hundredths, cls: "bg-violet-500" },
              { id: "B", label: valB.toFixed(2), count: compareHundredths, cls: "bg-teal-500" },
            ].map((item) => (
              <div key={item.id} className="space-y-2 text-center">
                <div className="grid grid-cols-10 gap-0.5 border border-slate-700 p-1 bg-slate-900 rounded-lg">
                  {Array.from({ length: 100 }, (_, i) => (
                    <div
                      key={i}
                      className={`h-3 w-3 rounded-[1px] ${i < item.count ? item.cls : "bg-slate-800"}`}
                    />
                  ))}
                </div>
                <span className="text-sm font-semibold text-white">{item.label}</span>
              </div>
            ))}
          </div>
        }
      />

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-violet-500/30 bg-slate-900/70 p-4 space-y-2">
          <p className="font-semibold text-violet-200">
            Decimal A: {valA.toFixed(2)} ({tenthsA} tenths, {remA} hundredths = {hundredths}/100)
          </p>
          <input
            aria-label="Decimal A hundredths"
            type="range"
            min={0}
            max={100}
            value={hundredths}
            onChange={(e) => setHundredths(Number(e.target.value))}
            className="w-full accent-violet-500"
          />
        </div>
        <div className="rounded-xl border border-teal-500/30 bg-slate-900/70 p-4 space-y-2">
          <p className="font-semibold text-teal-200">
            Decimal B: {valB.toFixed(2)} ({Math.floor(compareHundredths / 10)} tenths,{" "}
            {compareHundredths % 10} hundredths = {compareHundredths}/100)
          </p>
          <input
            aria-label="Decimal B hundredths"
            type="range"
            min={0}
            max={100}
            value={compareHundredths}
            onChange={(e) => setCompareHundredths(Number(e.target.value))}
            className="w-full accent-teal-500"
          />
        </div>
      </div>

      <div className="rounded-xl border border-slate-700 bg-slate-900/80 p-4 space-y-3">
        <p className="text-sm font-semibold text-white">
          {valA === valB
            ? `${valA.toFixed(2)} = ${valB.toFixed(2)}`
            : valA > valB
              ? `${valA.toFixed(2)} is greater than ${valB.toFixed(2)} because ${hundredths} hundredths > ${compareHundredths} hundredths.`
              : `${valB.toFixed(2)} is greater than ${valA.toFixed(2)} because ${compareHundredths} hundredths > ${hundredths} hundredths.`}
        </p>
        <div className="relative h-8 flex items-center">
          <div className="h-1 w-full rounded bg-slate-700" />
          <div
            className="absolute h-4 w-4 -ml-2 rounded-full bg-violet-500 border-2 border-white"
            style={{ left: `${hundredths}%` }}
            title={`A: ${valA.toFixed(2)}`}
          />
          <div
            className="absolute h-4 w-4 -ml-2 rounded-full bg-teal-400 border-2 border-slate-950"
            style={{ left: `${compareHundredths}%` }}
            title={`B: ${valB.toFixed(2)}`}
          />
        </div>
        <div className="flex justify-between text-xs text-slate-400">
          <span>0.00</span>
          <span>0.25 (1/4)</span>
          <span>0.50 (1/2)</span>
          <span>0.75 (3/4)</span>
          <span>1.00</span>
        </div>
      </div>
    </div>
  );
}
