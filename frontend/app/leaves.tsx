"use client";

import type { CSSProperties } from "react";

type LeafSpec = {
  left: string;
  size: number;
  duration: number;
  delay: number;
  sway: number;
  rotStart: number;
  rotEnd: number;
  opacity: number;
};

const SHOWCASE_LEAVES: LeafSpec[] = [
  { left: "5%", size: 44, duration: 13.5, delay: -2.4, sway: 28, rotStart: -18, rotEnd: 108, opacity: 0.78 },
  { left: "15%", size: 30, duration: 10.8, delay: -7.1, sway: -24, rotStart: 22, rotEnd: -88, opacity: 0.62 },
  { left: "26%", size: 52, duration: 15.2, delay: -4.6, sway: 34, rotStart: 12, rotEnd: 142, opacity: 0.72 },
  { left: "37%", size: 34, duration: 11.4, delay: -9.3, sway: -30, rotStart: -30, rotEnd: 82, opacity: 0.56 },
  { left: "48%", size: 46, duration: 14.0, delay: -1.2, sway: 26, rotStart: 8, rotEnd: -116, opacity: 0.68 },
  { left: "60%", size: 32, duration: 12.2, delay: -6.0, sway: -22, rotStart: -14, rotEnd: 94, opacity: 0.6 },
  { left: "71%", size: 48, duration: 16.0, delay: -10.5, sway: 32, rotStart: 20, rotEnd: 132, opacity: 0.74 },
  { left: "82%", size: 36, duration: 11.8, delay: -3.5, sway: -28, rotStart: -22, rotEnd: -102, opacity: 0.58 },
  { left: "92%", size: 42, duration: 13.8, delay: -8.2, sway: 24, rotStart: 15, rotEnd: 120, opacity: 0.66 },
  { left: "11%", size: 26, duration: 9.8, delay: -5.4, sway: -18, rotStart: 36, rotEnd: 158, opacity: 0.48 },
  { left: "54%", size: 28, duration: 10.5, delay: -11.0, sway: 20, rotStart: -36, rotEnd: 74, opacity: 0.5 },
  { left: "78%", size: 26, duration: 10.2, delay: -4.1, sway: -16, rotStart: 10, rotEnd: -90, opacity: 0.52 },
];

const CANVAS_LEAVES: LeafSpec[] = [
  { left: "8%", size: 38, duration: 14.5, delay: -3.2, sway: 26, rotStart: -15, rotEnd: 92, opacity: 0.36 },
  { left: "22%", size: 28, duration: 12.0, delay: -8.4, sway: -22, rotStart: 20, rotEnd: -78, opacity: 0.3 },
  { left: "39%", size: 44, duration: 16.2, delay: -5.1, sway: 30, rotStart: -28, rotEnd: 106, opacity: 0.34 },
  { left: "56%", size: 30, duration: 11.6, delay: -1.8, sway: -20, rotStart: 14, rotEnd: -94, opacity: 0.28 },
  { left: "73%", size: 40, duration: 15.0, delay: -10.2, sway: 24, rotStart: -10, rotEnd: 124, opacity: 0.36 },
  { left: "88%", size: 32, duration: 13.0, delay: -6.7, sway: -26, rotStart: 28, rotEnd: -72, opacity: 0.3 },
  { left: "64%", size: 24, duration: 10.9, delay: -4.3, sway: 18, rotStart: -35, rotEnd: 86, opacity: 0.24 },
];

const AMBIENT_LEAVES: LeafSpec[] = [
  { left: "6%", size: 40, duration: 17.0, delay: -2.5, sway: 28, rotStart: -16, rotEnd: 88, opacity: 0.2 },
  { left: "24%", size: 30, duration: 14.2, delay: -9.0, sway: -24, rotStart: 18, rotEnd: -76, opacity: 0.16 },
  { left: "44%", size: 36, duration: 15.8, delay: -5.8, sway: 22, rotStart: -24, rotEnd: 94, opacity: 0.18 },
  { left: "66%", size: 42, duration: 16.5, delay: -11.4, sway: -30, rotStart: 12, rotEnd: -98, opacity: 0.2 },
  { left: "84%", size: 32, duration: 13.6, delay: -4.2, sway: 26, rotStart: -20, rotEnd: 84, opacity: 0.16 },
  { left: "94%", size: 28, duration: 14.8, delay: -7.6, sway: -18, rotStart: 25, rotEnd: -68, opacity: 0.15 },
];

function SketchChinarLeafSvg({ size }: { size: number }) {
  return (
    <svg
      viewBox="0 0 80 80"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {/* 5-lobed serrated Chinar/maple silhouette matching reference artwork with curved right stem */}
      <path
        d="M36 9.5 L39.8 18.8 L46.2 15.6 L44.2 22.8 L49.4 20.6 C48.2 27.4 45.8 33.4 44 37.8 C47.6 34.4 51.6 30.2 55.2 26.8 L56.8 31.4 L63.5 28.4 L60.2 35.8 L67.6 37.8 L60.8 42.6 L64.8 46.2 L56.6 46.8 L58.4 51.2 C52.8 49.4 48.2 48.6 45 48.8 C48.2 51.6 52.2 53.8 55.4 54.4 L49.4 56.8 L50.6 60.4 C46.4 59.2 43.2 57.6 40.6 55.6 C42.8 60.8 46.8 64.8 52.4 66.8 C53.4 67.2 52.6 68.8 51.4 68.4 C45.2 66.2 40.8 61.6 38.2 55.8 C35.4 58.6 32.8 61.8 31.6 64.6 L28.4 61.4 L22.6 64.6 L24.8 58.2 L16.8 57.8 L22.2 52.6 L14.4 49.4 L21.6 46.8 L12.8 40.8 L19.8 39.2 L14.2 32.2 L22.4 33.6 L20.4 26.6 L28.2 31.2 C29.8 34.2 31.8 36.8 33.4 38.4 C31.4 32.6 29.4 26.6 28.6 20.6 L33.6 22.8 L31.8 15.8 Z"
        strokeWidth="1.6"
      />
      {/* Primary radiating palmate veins */}
      <path d="M39.2 54.6 C38.8 41.5 37.6 26.5 36 12.2" strokeWidth="1.25" />
      <path d="M39.2 54.6 C32.6 47.4 24.4 39.6 15.8 33.8" strokeWidth="1.15" />
      <path d="M39.2 54.6 C46.4 47.2 54.6 38.8 62.2 30.2" strokeWidth="1.15" />
      <path d="M39.2 54.6 C31.2 55.8 24.6 58.8 18.8 57.2" strokeWidth="1.05" />
      <path d="M39.2 54.6 C46.4 54.2 52.8 54.2 57.2 51.2" strokeWidth="1.05" />
      {/* Delicate wispy secondary vein hatch strokes */}
      <path
        d="M36.8 24.5 L31.4 20.4 M37.6 25.5 L42.8 21.8 M38 33.4 L32.2 28.2 M38.2 34.2 L44.6 29.6 M27.5 41.2 L23.4 36.2 M26.2 42.6 L19.8 41.8 M50.2 40.4 L54.6 35.2 M51.8 41.6 L58.4 40.2 M28.8 53.8 L24.6 51.4 M48.8 53.4 L53.4 51.8"
        strokeWidth="0.85"
        opacity="0.82"
      />
    </svg>
  );
}

export function FallingLeaves({
  variant = "showcase",
}: {
  variant?: "showcase" | "canvas" | "ambient";
}) {
  const items =
    variant === "showcase"
      ? SHOWCASE_LEAVES
      : variant === "canvas"
        ? CANVAS_LEAVES
        : AMBIENT_LEAVES;

  return (
    <div className={`falling-leaves falling-leaves--${variant}`} aria-hidden="true">
      {items.map((leaf, idx) => {
        const style = {
          left: leaf.left,
          animationDuration: `${leaf.duration}s`,
          animationDelay: `${leaf.delay}s`,
          "--leaf-sway": `${leaf.sway}px`,
          "--leaf-rot-start": `${leaf.rotStart}deg`,
          "--leaf-rot-end": `${leaf.rotEnd}deg`,
          "--leaf-opacity": leaf.opacity,
        } as CSSProperties;
        return (
          <span key={idx} className="falling-leaf" style={style}>
            <SketchChinarLeafSvg size={leaf.size} />
          </span>
        );
      })}
    </div>
  );
}
