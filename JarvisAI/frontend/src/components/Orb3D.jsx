import { Canvas, useFrame } from "@react-three/fiber";
import { Stars, Float } from "@react-three/drei";
import { useRef } from "react";

function Orb({ state }) {
  const mesh = useRef();

  const colors = {
    idle: "#d9a54b", // brass — waiting
    listening: "#c1573c", // rust — recording
    thinking: "#6e9bc4", // wire-blue — routing
    speaking: "#6c9a82", // verdigris — replying
  };

  useFrame(({ clock }) => {
    if (!mesh.current) return;

    const t = clock.getElapsedTime();

    // Rotation
    mesh.current.rotation.y = t * 0.4;
    mesh.current.rotation.x = Math.sin(t * 0.2) * 0.2;

    // Pulse
    const pulse = 1 + Math.sin(t * 3) * 0.05;
    mesh.current.scale.set(pulse, pulse, pulse);
  });

  return (
    <Float speed={2} rotationIntensity={1} floatIntensity={2}>
      <mesh ref={mesh}>
        <sphereGeometry args={[1, 128, 128]} />

        <meshStandardMaterial
          color={colors[state]}
          emissive={colors[state]}
          emissiveIntensity={4}
          metalness={0.4}
          roughness={0}
        />
      </mesh>
    </Float>
  );
}

export default function Orb3D({ state = "idle" }) {
  return (
    <Canvas
      camera={{
        position: [0, 0, 4],
        fov: 45,
      }}
      style={{
        width: "100%",
        height: "100%",
        background: "transparent",
      }}
    >
      <ambientLight intensity={2} />

      <pointLight position={[5, 5, 5]} intensity={8} color="#d9a54b" />

      <pointLight position={[-5, -5, 5]} intensity={3} color="#6e9bc4" />

      <Stars radius={70} depth={50} count={3000} factor={4} fade speed={1} />

      <Orb state={state} />
    </Canvas>
  );
}