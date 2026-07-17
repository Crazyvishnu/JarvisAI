import { Canvas, useFrame } from "@react-three/fiber";
import { Sphere } from "@react-three/drei";
import { useRef } from "react";

function AnimatedSphere() {

    const mesh = useRef();

    useFrame(({ clock }) => {

        mesh.current.rotation.y += 0.005;

        mesh.current.scale.setScalar(
            1 + Math.sin(clock.elapsedTime * 3) * 0.05
        );

    });

    return (

        <Sphere ref={mesh} args={[1, 128, 128]}>

            <meshStandardMaterial

                color="#00ffff"

                emissive="#00ffff"

                emissiveIntensity={2}

                metalness={0.9}

                roughness={0.1}

            />

        </Sphere>

    );

}

export default function Orb() {

    return (

        <Canvas camera={{ position: [0, 0, 3] }}>

            <ambientLight intensity={1} />

            <pointLight position={[3, 3, 3]} intensity={10} />

            <AnimatedSphere />

        </Canvas>

    );

}