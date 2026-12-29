import { defineConfig, Plugin } from 'vite';
import path from 'path';
import fs from 'fs';

/**
 * Serves root-level `assets/` and `data/` during dev and copies them into `dist/` on build,
 * keeping Section 17's clean directory layout 100% cross-platform (Windows/macOS/Linux) with no symlinks.
 */
function staticRootDirs(dirs: string[]): Plugin {
  const mimeTypes: Record<string, string> = {
    '.glb': 'model/gltf-binary',
    '.gltf': 'model/gltf+json',
    '.bin': 'application/octet-stream',
    '.hdr': 'application/octet-stream',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.json': 'application/json',
    '.ply': 'application/octet-stream',
    '.spz': 'application/octet-stream',
  };

  return {
    name: 'static-root-dirs',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const urlPath = (req.url || '').split('?')[0];
        const matchDir = dirs.find((d) => urlPath.startsWith(`/${d}/`));
        if (!matchDir) return next();
        const filePath = path.resolve(__dirname, `.${urlPath}`);
        if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
          const ext = path.extname(filePath).toLowerCase();
          res.setHeader('Content-Type', mimeTypes[ext] || 'application/octet-stream');
          fs.createReadStream(filePath).pipe(res);
          return;
        }
        next();
      });
    },
    closeBundle() {
      const distDir = path.resolve(__dirname, 'dist');
      for (const d of dirs) {
        const src = path.resolve(__dirname, d);
        const dest = path.join(distDir, d);
        if (fs.existsSync(src)) {
          fs.cpSync(src, dest, { recursive: true });
        }
      }
    },
  };
}

export default defineConfig({
  plugins: [staticRootDirs(['assets', 'data'])],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  publicDir: 'public',
  server: {
    port: 5173,
    host: '0.0.0.0',
    fs: {
      allow: ['.'],
    },
  },
  build: {
    target: 'es2022',
    sourcemap: true,
    chunkSizeWarningLimit: 1200,
  },
  optimizeDeps: {
    exclude: ['@dimforge/rapier3d-compat'],
  },
});
