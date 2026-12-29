/**
 * Procedural + spatial Web Audio API infrastructure with independent Music, SFX, and Ambient channels.
 */
export class AudioManager {
  private ctx: AudioContext | null = null;
  private musicGain: GainNode | null = null;
  private sfxGain: GainNode | null = null;
  private ambientGain: GainNode | null = null;
  private musicTimer: number | null = null;
  private ambientStarted = false;

  public musicVolume = 0.45;
  public sfxVolume = 0.72;
  public ambientVolume = 0.50;

  public unlock(): void {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') {
        void this.ctx.resume();
      }
      return;
    }
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;

    this.ctx = new AudioCtx();
    this.musicGain = this.ctx.createGain();
    this.sfxGain = this.ctx.createGain();
    this.ambientGain = this.ctx.createGain();

    this.musicGain.gain.value = this.musicVolume;
    this.sfxGain.gain.value = this.sfxVolume;
    this.ambientGain.gain.value = this.ambientVolume;

    this.musicGain.connect(this.ctx.destination);
    this.sfxGain.connect(this.ctx.destination);
    this.ambientGain.connect(this.ctx.destination);

    this.startAmbientWind();
    this.startMedievalLuteLoop();
  }

  public setVolumes(music: number, sfx: number, ambient: number): void {
    this.musicVolume = music;
    this.sfxVolume = sfx;
    this.ambientVolume = ambient;
    if (this.musicGain) this.musicGain.gain.value = music;
    if (this.sfxGain) this.sfxGain.gain.value = sfx;
    if (this.ambientGain) this.ambientGain.gain.value = ambient;
  }

  private startAmbientWind(): void {
    if (!this.ctx || !this.ambientGain || this.ambientStarted) return;
    this.ambientStarted = true;
    const bufferSize = this.ctx.sampleRate * 2;
    const buffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      data[i] = (Math.random() * 2 - 1) * 0.14;
    }
    const noise = this.ctx.createBufferSource();
    noise.buffer = buffer;
    noise.loop = true;

    const filter = this.ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.value = 340;
    filter.Q.value = 1.8;

    const g = this.ctx.createGain();
    g.gain.value = 0.22;

    noise.connect(filter);
    filter.connect(g);
    g.connect(this.ambientGain);
    noise.start();
  }

  private startMedievalLuteLoop(): void {
    if (!this.ctx || !this.musicGain || this.musicTimer !== null) return;
    // Dorian medieval modal motif (D3, F3, G3, A3, C4, D4, A3, G3)
    const freqs = [146.83, 174.61, 196.0, 220.0, 261.63, 293.66, 220.0, 196.0];
    let step = 0;
    const playNote = () => {
      if (!this.ctx || !this.musicGain || this.ctx.state !== 'running') return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const osc2 = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      const f = freqs[step % freqs.length];
      step++;

      osc.type = 'triangle';
      osc.frequency.setValueAtTime(f, now);
      osc2.type = 'sine';
      osc2.frequency.setValueAtTime(f * 2, now);

      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(0.11, now + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 1.15);

      osc.connect(gain);
      osc2.connect(gain);
      gain.connect(this.musicGain);
      osc.start(now);
      osc2.start(now);
      osc.stop(now + 1.2);
      osc2.stop(now + 1.2);
    };

    this.musicTimer = window.setInterval(playNote, 1250);
  }

  public playSfx(name: string, intensity = 1.0): void {
    if (!this.ctx || !this.sfxGain || this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime;

    if (name === 'footstep') {
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(95 + Math.random() * 25, now);
      osc.frequency.exponentialRampToValueAtTime(38, now + 0.07);
      g.gain.setValueAtTime(0.12 * intensity, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
      osc.connect(g);
      g.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.09);
      return;
    }

    if (name === 'sword_swing' || name === 'sword_hit' || name === 'shield_block') {
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = name === 'shield_block' ? 'square' : 'sawtooth';
      const base = name === 'shield_block' ? 520 : name === 'sword_hit' ? 320 : 210;
      osc.frequency.setValueAtTime(base, now);
      osc.frequency.exponentialRampToValueAtTime(base * 0.35, now + 0.16);
      g.gain.setValueAtTime(0.18 * intensity, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
      osc.connect(g);
      g.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.2);
      return;
    }

    if (name === 'door' || name === 'gate_open') {
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(72, now);
      osc.frequency.linearRampToValueAtTime(54, now + 0.65);
      g.gain.setValueAtTime(0.16, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.7);
      osc.connect(g);
      g.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.72);
      return;
    }

    if (name === 'reward' || name === 'correct') {
      const notes = name === 'reward' ? [392, 493.88, 587.33, 783.99] : [440, 554.37, 659.25];
      notes.forEach((freq, idx) => {
        if (!this.ctx || !this.sfxGain) return;
        const osc = this.ctx.createOscillator();
        const g = this.ctx.createGain();
        osc.type = 'triangle';
        const t = now + idx * 0.11;
        osc.frequency.setValueAtTime(freq, t);
        g.gain.setValueAtTime(0.001, t);
        g.gain.exponentialRampToValueAtTime(0.18, t + 0.02);
        g.gain.exponentialRampToValueAtTime(0.001, t + 0.45);
        osc.connect(g);
        g.connect(this.sfxGain);
        osc.start(t);
        osc.stop(t + 0.48);
      });
      return;
    }

    if (name === 'wrong') {
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(195, now);
      osc.frequency.linearRampToValueAtTime(135, now + 0.28);
      g.gain.setValueAtTime(0.15, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
      osc.connect(g);
      g.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.32);
    }
  }
}
