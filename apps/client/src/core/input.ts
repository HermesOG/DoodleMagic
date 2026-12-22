/** Клавиши и мышь. Все коды — физические, раскладка не мешает. */
export class Input {
  down = new Set<string>(); private hit = new Set<string>(); dx = 0; dy = 0; sens = 1; locked = false; onLock: (v: boolean) => void = () => {}; onKey: (c: string) => boolean = () => false; free = false;
  constructor(private el: HTMLElement) {
    addEventListener('keydown', (e) => { if (e.repeat) { if (this.locked) e.preventDefault(); return; } if (this.onKey(e.code)) { e.preventDefault(); return; } if (this.locked || this.free) { if (e.code !== 'Escape' && e.code !== 'F11' && e.code !== 'F12' && e.code !== 'F5') e.preventDefault(); this.down.add(e.code); this.hit.add(e.code); } });
    addEventListener('keyup', (e) => this.down.delete(e.code)); addEventListener('blur', () => this.down.clear());
    addEventListener('mousedown', (e) => { if (!this.locked && !this.free) return; const k = 'M' + e.button; this.down.add(k); this.hit.add(k); e.preventDefault(); }); addEventListener('mouseup', (e) => this.down.delete('M' + e.button)); addEventListener('contextmenu', (e) => { if (this.locked) e.preventDefault(); });
    addEventListener('mousemove', (e) => { if (!this.locked) return; if (Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return; this.dx += e.movementX; this.dy += e.movementY; });
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === this.el; if (!this.locked) this.down.clear(); this.onLock(this.locked); });
  }
  lock() { try { const p = this.el.requestPointerLock({ unadjustedMovement: true } as never) as unknown as Promise<void> | undefined; p?.catch?.(() => { try { void (this.el.requestPointerLock() as unknown as Promise<void> | undefined)?.catch?.(() => {}); } catch { /* браузер ещё не готов отдать мышь */ } }); } catch { /* нет поддержки */ } }
  unlock() { document.exitPointerLock?.(); }
  is(...c: string[]) { return c.some((k) => this.down.has(k)); }
  pressed(...c: string[]) { return c.some((k) => this.hit.has(k)); }
  end() { this.hit.clear(); this.dx = this.dy = 0; }
}
