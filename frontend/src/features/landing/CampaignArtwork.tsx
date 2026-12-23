import { useRef } from 'react'
import type { Group } from 'three'
import { Canvas, useFrame } from '@react-three/fiber'

function CampaignSculpture({ reduceMotion }: { reduceMotion: boolean }) {
  const group = useRef<Group>(null)
  const elapsed = useRef(0)

  useFrame((state, delta) => {
    if (!group.current || reduceMotion) return
    elapsed.current += delta
    group.current.rotation.y = Math.sin(elapsed.current * 0.32) * 0.12 + state.pointer.x * 0.08
    group.current.rotation.x = state.pointer.y * 0.045
    group.current.position.y = Math.sin(elapsed.current * 0.48) * 0.08
  })

  return (
    <group ref={group}>
      <mesh position={[0, 0, -0.12]} castShadow>
        <boxGeometry args={[2.85, 3.65, 0.16]} />
        <meshStandardMaterial color="#f6f1e7" roughness={0.76} />
      </mesh>
      <mesh position={[0, 0, -0.02]}>
        <boxGeometry args={[2.57, 3.35, 0.08]} />
        <meshStandardMaterial color="#26231f" roughness={0.8} />
      </mesh>
      <mesh position={[0, 0.42, 0.18]} castShadow>
        <sphereGeometry args={[0.78, 48, 48]} />
        <meshPhysicalMaterial
          color="#a84935"
          roughness={0.28}
          metalness={0.12}
          clearcoat={0.8}
          clearcoatRoughness={0.2}
        />
      </mesh>
      <mesh position={[0, -0.18, 0.2]} rotation={[Math.PI / 2, 0, 0]} castShadow>
        <torusGeometry args={[0.94, 0.035, 16, 80]} />
        <meshStandardMaterial color="#d4af6a" metalness={0.72} roughness={0.3} />
      </mesh>
      <mesh position={[0, -1.02, 0.17]}>
        <boxGeometry args={[1.42, 0.045, 0.04]} />
        <meshStandardMaterial color="#d4af6a" />
      </mesh>
      <mesh position={[0, -1.16, 0.17]}>
        <boxGeometry args={[0.9, 0.035, 0.04]} />
        <meshStandardMaterial color="#f6f1e7" />
      </mesh>
      <mesh position={[-1.27, 1.57, 0.12]}>
        <sphereGeometry args={[0.12, 24, 24]} />
        <meshStandardMaterial color="#d4af6a" metalness={0.55} roughness={0.35} />
      </mesh>
      <mesh position={[1.2, -1.48, 0.12]}>
        <sphereGeometry args={[0.075, 24, 24]} />
        <meshStandardMaterial color="#a84935" roughness={0.4} />
      </mesh>
    </group>
  )
}

export default function CampaignArtwork({ reduceMotion }: { reduceMotion: boolean }) {
  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{ position: [0, 0, 6.4], fov: 36 }}
      gl={{ alpha: true, antialias: true }}
    >
      <ambientLight intensity={1.5} />
      <directionalLight position={[4, 5, 6]} intensity={3} />
      <pointLight position={[-4, -2, 4]} color="#d4af6a" intensity={30} />
      <CampaignSculpture reduceMotion={reduceMotion} />
    </Canvas>
  )
}
