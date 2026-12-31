import * as THREE from "three";

// 爆発などの短い演出の担当。Pythonの events(出来事)を受け取って、光る球や輪を出す。
const sphereGeometry = new THREE.SphereGeometry(1, 16, 12);
const ringGeometry = new THREE.RingGeometry(0.85, 1, 40);

export function createEffects(scene) {
  const effects = []; // { mesh, age, life, maxScale }

  function add(mesh, life, maxScale) {
    scene.add(mesh);
    effects.push({ mesh, age: 0, life, maxScale });
  }

  function makeMaterial(color) {
    return new THREE.MeshBasicMaterial({
      color,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.DoubleSide,
    });
  }

  function explosion(x, y, z, size, color = 0xffa14a) {
    const mesh = new THREE.Mesh(sphereGeometry, makeMaterial(color));
    mesh.position.set(x, y, z);
    add(mesh, 0.45, size * 1.8);
  }

  function shockwave(x, y, z, maxScale, color) {
    const mesh = new THREE.Mesh(ringGeometry, makeMaterial(color));
    mesh.position.set(x, y, z);
    add(mesh, 0.6, maxScale);
  }

  return {
    // Pythonが「こんなことが起きた」と知らせてきた出来事を、演出に変える
    play(events) {
      for (const e of events) {
        if (e.type === "enemy_destroyed") explosion(e.x, e.y, e.z, e.boss ? 3 : e.size);
        else if (e.type === "shield_block") explosion(e.x, e.y, e.z, 0.4, 0x6fd4ff);
        else if (e.type === "player_hit") explosion(e.x, e.y, e.z, 0.9, 0xff4a4a);
        else if (e.type === "special") shockwave(e.x, e.y, e.z, 30, 0xffe08a);
      }
    },

    update(deltaTime) {
      for (let i = effects.length - 1; i >= 0; i -= 1) {
        const effect = effects[i];
        effect.age += deltaTime;
        const t = effect.age / effect.life;
        if (t >= 1) {
          scene.remove(effect.mesh);
          effect.mesh.material.dispose(); // 素材はこの演出専用なので捨てる
          effects.splice(i, 1);
          continue;
        }
        effect.mesh.scale.setScalar(0.2 + effect.maxScale * t);
        effect.mesh.material.opacity = 0.9 * (1 - t);
      }
    },

    clear() {
      for (const effect of effects) {
        scene.remove(effect.mesh);
        effect.mesh.material.dispose();
      }
      effects.length = 0;
    },
  };
}
