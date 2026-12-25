// Pixi scene for one shot: plate (+depth parallax) -> grade/bloom -> optional VHS -> bursts -> film grain. All filters come from pixi-filters / pixi.js.
import { Application, Assets, ColorMatrixFilter, DisplacementFilter, NoiseFilter, Sprite, Container, Filter } from "pixi.js";
import { AdvancedBloomFilter, CRTFilter, GlitchFilter, OldFilmFilter, RGBSplitFilter, ZoomBlurFilter } from "pixi-filters";
import type { Burst } from "../types";
import { camera } from "./motion";
import type { Motion } from "../types";
export const W = 1080, H = 1920;
export type Frame = { u: number; t: number; seed: number; vhs: number; bursts: { b: Burst; k: number }[]; rgb: number; grade: Record<string, number>; grain: Record<string, number>; motion: Motion };

export async function createGfx(canvas: HTMLCanvasElement, plateUrl: string | null, depthUrl: string | null) {
  const app = new Application();
  await app.init({ canvas, width: W, height: H, preference: "webgl", background: 0x000000, preserveDrawingBuffer: true, antialias: false, resolution: 1, autoStart: false });
  const world = new Container(); app.stage.addChild(world);
  let sprite: Sprite | null = null, depth: Sprite | null = null, disp: DisplacementFilter | null = null;
  if (plateUrl) {
    const tex = await Assets.load(plateUrl); sprite = new Sprite(tex); sprite.anchor.set(0.5);
    sprite.scale.set(Math.max(W / tex.width, H / tex.height)); world.addChild(sprite);
    if (depthUrl) { const dt = await Assets.load(depthUrl); depth = new Sprite(dt); depth.anchor.set(0.5); depth.scale.copyFrom(sprite.scale); depth.alpha = 0.001; world.addChild(depth); disp = new DisplacementFilter({ sprite: depth, scale: { x: 0, y: 0 } }); }
  }
  const base = sprite ? sprite.scale.x : 1;
  const grade = new ColorMatrixFilter(), bloom = new AdvancedBloomFilter({ threshold: 0.55, bloomScale: 0.55, brightness: 1, blur: 6, quality: 4 });
  const film = new OldFilmFilter({ sepia: 0, noise: 0.28, noiseSize: 1.2, scratch: 0.1, scratchDensity: 0.25, scratchWidth: 1, vignetting: 0.08, vignettingAlpha: 0.5, vignettingBlur: 0.5 });
  const noise = new NoiseFilter({ noise: 0.06 });
  const crt = new CRTFilter({ curvature: 0, lineWidth: 3, lineContrast: 0.22, noise: 0.25, noiseSize: 1.2, vignetting: 0.08, vignettingAlpha: 0.5, vignettingBlur: 0.4 });
  const vsplit = new RGBSplitFilter({ red: { x: -4, y: 0 }, green: { x: 0, y: 0 }, blue: { x: 4, y: 0 } });
  const glitch = new GlitchFilter({ slices: 12, offset: 60, direction: 0, fillMode: 2, average: false, minSize: 12, sampleSize: 256 });
  const burstSplit = new RGBSplitFilter({ red: { x: 0, y: 0 }, green: { x: 0, y: 0 }, blue: { x: 0, y: 0 } });
  const zoom = new ZoomBlurFilter({ strength: 0, center: { x: W / 2, y: H / 2 }, innerRadius: 120 });
  return {
    app,
    draw(f: Frame) {
      const cam = camera(f.motion, f.u, f.t);
      if (sprite) {
        sprite.scale.set(base * cam.s); sprite.position.set(W / 2 + cam.x, H / 2 + cam.y); sprite.rotation = cam.rot;
        if (depth && disp) { depth.scale.copyFrom(sprite.scale); depth.position.copyFrom(sprite.position); depth.rotation = cam.rot; disp.scale.x = cam.disp; disp.scale.y = cam.disp * 0.25; world.filters = [disp]; } else world.filters = [];
      }
      const g = f.grade; grade.reset(); grade.contrast((g.contrast ?? 1.15) - 1, true); grade.brightness(g.bright ?? 1, true);   // pixi contrast(a) = 1 + a grade.saturate((g.sat ?? 0.7) - 1, true); grade.tint(0xe6eeff, true);
      bloom.bloomScale = (g.bloom ?? 0.5) * 1.0;
      const fl: Filter[] = [grade, bloom];
      if (f.vhs > 0) { crt.seed = f.seed; crt.time = f.t * 30; vsplit.red = { x: -6 * f.vhs, y: 0 }; vsplit.blue = { x: 6 * f.vhs, y: 0 }; fl.push(crt, vsplit); }
      for (const { b, k } of f.bursts) {
        const a = Math.pow(1 - k, 1.5);
        if (b.name === "glitchBurst") { glitch.seed = f.seed * 0.0173; glitch.offset = (b.offset as number ?? 60) * a; glitch.slices = b.slices as number ?? 12; fl.push(glitch); }
        if (b.name === "rgbBurst") { const p = (b.px as number ?? 22) * a; burstSplit.red = { x: -p, y: p * 0.3 }; burstSplit.blue = { x: p, y: -p * 0.3 }; fl.push(burstSplit); }
        if (b.name === "zoomBlurBurst") { zoom.strength = (b.strength as number ?? 0.18) * a; fl.push(zoom); }
      }
      if (f.rgb > 0) { const p = 26 * f.rgb; burstSplit.red = { x: -p, y: 0 }; burstSplit.blue = { x: p, y: 0 }; if (!fl.includes(burstSplit)) fl.push(burstSplit); }
      film.seed = f.seed; film.noise = f.grain.noise ?? 0.28; film.scratch = f.grain.scratch ?? 0.1; noise.seed = (f.seed * 0.37) % 1;
      fl.push(film, noise); app.stage.filters = fl;
      app.renderer.render(app.stage);
    },
    destroy() { app.destroy(false, { children: true }); },
  };
}
