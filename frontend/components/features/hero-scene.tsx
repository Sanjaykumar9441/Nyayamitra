"use client";

import { Float } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

type ScenePalette = {
  base: string;
  accent: string;
  backdrop: string;
  keyLight: string;
  fillLight: string;
};

function FloatingForms({ palette }: { palette: ScenePalette }) {
  const group = useRef<THREE.Group>(null);
  const pointer = useRef(new THREE.Vector2());
  const deviceTilt = useRef(false);

  useEffect(() => {
    const updateTilt = (event: DeviceOrientationEvent) => {
      if (event.gamma === null || event.beta === null) return;
      deviceTilt.current = true;
      pointer.current.set(
        THREE.MathUtils.clamp(event.gamma / 40, -1, 1),
        THREE.MathUtils.clamp(event.beta / 60, -1, 1),
      );
    };
    const resetTilt = () => {
      deviceTilt.current = false;
    };
    window.addEventListener("deviceorientation", updateTilt, { passive: true });
    window.addEventListener("pointermove", resetTilt, { passive: true });
    return () => {
      window.removeEventListener("deviceorientation", updateTilt);
      window.removeEventListener("pointermove", resetTilt);
    };
  }, []);

  useFrame((state, delta) => {
    if (!deviceTilt.current) pointer.current.lerp(state.pointer, 1 - Math.exp(-delta * 2));
    if (group.current) {
      group.current.rotation.y += (pointer.current.x * 0.18 - group.current.rotation.y) * delta;
      group.current.rotation.x += (-pointer.current.y * 0.12 - group.current.rotation.x) * delta;
      group.current.rotation.y += delta * 0.055;
    }
  });

  return (
    <group ref={group} position={[0.1, 0, 0]}>
      <Float speed={0.7} rotationIntensity={0.12} floatIntensity={0.22}>
        <mesh>
          <icosahedronGeometry args={[1.25, 2]} />
          <meshPhysicalMaterial
            color={palette.base}
            roughness={0.2}
            metalness={0.16}
            transparent
            opacity={0.72}
            clearcoat={0.85}
            clearcoatRoughness={0.12}
          />
        </mesh>
      </Float>
      <Float speed={0.9} rotationIntensity={0.2} floatIntensity={0.3}>
        <mesh position={[0.82, -0.5, 0.7]} scale={0.33}>
          <icosahedronGeometry args={[1, 1]} />
          <meshStandardMaterial color={palette.accent} roughness={0.24} metalness={0.3} />
        </mesh>
      </Float>
      <mesh position={[-0.86, 0.68, -0.35]} rotation={[0.5, 0.2, -0.5]} scale={0.31}>
        <torusGeometry args={[1, 0.075, 12, 72]} />
        <meshStandardMaterial color={palette.accent} roughness={0.25} metalness={0.5} />
      </mesh>
    </group>
  );
}

export default function HeroScene({ theme }: { theme: "light" | "dark" }) {
  const [palette, setPalette] = useState<ScenePalette | null>(null);

  useEffect(() => {
    const styles = getComputedStyle(document.documentElement);
    setPalette({
      base: styles.getPropertyValue("--scene-base").trim(),
      accent: styles.getPropertyValue("--scene-accent").trim(),
      backdrop: styles.getPropertyValue("--scene-backdrop").trim(),
      keyLight: styles.getPropertyValue("--scene-key-light").trim(),
      fillLight: styles.getPropertyValue("--scene-fill-light").trim(),
    });
  }, [theme]);

  if (!palette) return null;

  return (
    <Canvas
      camera={{ position: [0, 0, 4.8], fov: 36 }}
      className="hero-canvas"
      dpr={[1, 1.25]}
      gl={{ alpha: true, antialias: false, powerPreference: "low-power" }}
      onPointerMove={() => {}}
      performance={{ min: 0.65 }}
    >
      <color attach="background" args={[palette.backdrop]} />
      <ambientLight intensity={theme === "dark" ? 1.05 : 1.3} />
      <directionalLight position={[3, 4, 5]} intensity={theme === "dark" ? 2.2 : 1.7} color={palette.keyLight} />
      <pointLight position={[-3, -2, 2]} intensity={1.2} color={palette.fillLight} />
      <FloatingForms palette={palette} />
    </Canvas>
  );
}
