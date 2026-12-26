import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

export interface ThreeStageProps {
  ariaLabel: string;
  buildScene: (scene: THREE.Scene) => () => void;
  fallback: React.ReactNode;
  heightClass?: string;
}

function detectWebGL(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    );
  } catch {
    return false;
  }
}

export function ThreeStage({
  ariaLabel,
  buildScene,
  fallback,
  heightClass = "h-72 sm:h-80",
}: ThreeStageProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [webglAvailable] = useState<boolean>(() => detectWebGL());
  const [mode2d, setMode2d] = useState<boolean>(!webglAvailable);
  const [renderError, setRenderError] = useState(false);

  const yawRef = useRef(0.55);
  const pitchRef = useRef(0.42);
  const distanceRef = useRef(6.2);
  const renderRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (mode2d || !webglAvailable || renderError) return;
    const container = containerRef.current;
    if (!container) return;

    const width = Math.max(container.clientWidth, 280);
    const height = Math.max(container.clientHeight, 240);

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setRenderError(true);
      return;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);

    const ambient = new THREE.AmbientLight(0xffffff, 0.72);
    scene.add(ambient);
    const keyLight = new THREE.DirectionalLight(0xc4b5fd, 1.1);
    keyLight.position.set(5, 7, 6);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0x2dd4bf, 0.65);
    fillLight.position.set(-5, 3, -4);
    scene.add(fillLight);

    const cleanupScene = buildScene(scene);

    let dragging = false;
    let lastX = 0;
    let lastY = 0;

    const updateCamera = () => {
      const d = distanceRef.current;
      const pitch = pitchRef.current;
      const yaw = yawRef.current;
      camera.position.set(
        d * Math.cos(pitch) * Math.sin(yaw),
        d * Math.sin(pitch),
        d * Math.cos(pitch) * Math.cos(yaw)
      );
      camera.lookAt(0, 0, 0);
      renderer.render(scene, camera);
    };
    renderRef.current = updateCamera;

    const onPointerDown = (ev: PointerEvent) => {
      dragging = true;
      lastX = ev.clientX;
      lastY = ev.clientY;
    };
    const onPointerMove = (ev: PointerEvent) => {
      if (!dragging) return;
      yawRef.current -= (ev.clientX - lastX) * 0.01;
      pitchRef.current = Math.max(-0.9, Math.min(1.2, pitchRef.current + (ev.clientY - lastY) * 0.008));
      lastX = ev.clientX;
      lastY = ev.clientY;
      updateCamera();
    };
    const onPointerUp = () => {
      dragging = false;
    };
    const onWheel = (ev: WheelEvent) => {
      ev.preventDefault();
      distanceRef.current = Math.max(3.2, Math.min(12, distanceRef.current + ev.deltaY * 0.004));
      updateCamera();
    };

    const dom = renderer.domElement;
    dom.style.touchAction = "none";
    dom.style.cursor = "grab";
    dom.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", onPointerUp);
    dom.addEventListener("wheel", onWheel, { passive: false });

    const resizeObserver = new ResizeObserver(() => {
      const w = Math.max(container.clientWidth, 280);
      const h = Math.max(container.clientHeight, 240);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
      updateCamera();
    });
    resizeObserver.observe(container);

    // Render on demand instead of spinning a continuous idle 60fps loop.
    updateCamera();

    return () => {
      renderRef.current = null;
      resizeObserver.disconnect();
      dom.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
      dom.removeEventListener("wheel", onWheel);
      cleanupScene();
      renderer.dispose();
    };
  }, [buildScene, mode2d, renderError, webglAvailable]);

  function resetView() {
    yawRef.current = 0.55;
    pitchRef.current = 0.42;
    distanceRef.current = 6.2;
    renderRef.current?.();
  }

  function zoom(delta: number) {
    distanceRef.current = Math.max(3.2, Math.min(12, distanceRef.current + delta));
    renderRef.current?.();
  }

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setMode2d((v) => !v)}
            className="min-h-10 rounded-lg border border-slate-600 bg-slate-900 px-3 text-xs font-medium text-slate-100 hover:border-teal-400"
          >
            {mode2d ? "Switch to 3D WebGL View" : "Accessible 2D View"}
          </button>
          {!mode2d && !renderError ? (
            <>
              <button
                type="button"
                onClick={() => zoom(-0.8)}
                aria-label="Zoom in"
                className="min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs text-slate-200 hover:border-violet-400"
              >
                + Zoom
              </button>
              <button
                type="button"
                onClick={() => zoom(0.8)}
                aria-label="Zoom out"
                className="min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs text-slate-200 hover:border-violet-400"
              >
                - Zoom
              </button>
              <button
                type="button"
                onClick={resetView}
                className="min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs text-slate-200 hover:border-violet-400"
              >
                Reset View
              </button>
            </>
          ) : null}
        </div>
        <span className="text-xs text-slate-400">
          {mode2d || renderError ? "Interactive 2D SVG mode" : "Drag to rotate · Scroll to zoom"}
        </span>
      </div>

      {mode2d || renderError ? (
        <div
          role="img"
          aria-label={ariaLabel}
          className="rounded-xl border border-slate-700/80 bg-slate-950/80 p-4"
        >
          {fallback}
        </div>
      ) : (
        <div
          ref={containerRef}
          role="img"
          aria-label={ariaLabel}
          className={`w-full overflow-hidden rounded-xl border border-violet-500/30 bg-slate-950/90 ${heightClass}`}
        />
      )}
    </div>
  );
}
