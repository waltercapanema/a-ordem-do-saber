import * as THREE from 'three';
import { GLTFLoader, GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from 'three/examples/jsm/utils/SkeletonUtils.js';
import { MaterialLibrary } from '@/rendering/MaterialLibrary';

export interface LoadedAsset {
  scene: THREE.Object3D;
  animations: THREE.AnimationClip[];
}

export class AssetLoader {
  private loader = new GLTFLoader();
  private cache = new Map<string, GLTF>();
  private materialLib: MaterialLibrary;

  constructor(materialLib: MaterialLibrary) {
    this.materialLib = materialLib;
    this.loader.setMeshoptDecoder(MeshoptDecoder);
  }

  public async load(url: string, applyPBR = true, lightmapAlias?: string): Promise<LoadedAsset> {
    let gltf = this.cache.get(url);
    if (!gltf) {
      gltf = await this.loader.loadAsync(url);
      this.cache.set(url, gltf);
    }

    const cloned = SkeletonUtils.clone(gltf.scene);
    if (applyPBR) {
      this.materialLib.applyPBRToModel(cloned, lightmapAlias);
    } else {
      cloned.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.castShadow = true;
          obj.receiveShadow = true;
        }
      });
    }

    return {
      scene: cloned,
      animations: gltf.animations,
    };
  }
}
