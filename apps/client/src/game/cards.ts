import { pick, shuffle } from '../core/math';
import { EL, ELS, G, type El } from './ctx'; import type { Mods, Player } from './player'; import { EVO, evo, SPELLS, type Slot } from './spells';
export interface Card { id: string; name: string; text: string; rar: 0 | 1 | 2; icon: string; max: number; el?: El; f: (m: Mods, p: Player) => void; when?: (p: Player) => boolean }
const C = (id: string, name: string, text: string, rar: 0 | 1 | 2, icon: string, max: number, f: Card['f'], x: Partial<Card> = {}): Card => ({ id, name, text, rar, icon, max, f, ...x });
/** Дары. rar: 0 обычный, 1 редкий, 2 великий */
export const CARDS: Card[] = [
  C('dmg', 'Жар солнца', '+18% урона', 0, 'sun', 5, (m) => { m.dmg *= 1.18; }),
  C('rate', 'Быстрые пальцы', '+18% к скорости обычной атаки', 0, 'hand', 4, (m) => { m.rate *= 1.18; }),
  C('cdr', 'Песочные часы', 'Способности готовы на 15% быстрее', 0, 'glass', 4, (m) => { m.cdr *= 0.85; }),
  C('hp', 'Гранат', '+30 здоровья и полное лечение', 0, 'fruit', 4, (m, p) => { m.hp += 30; p.hp = m.hp; }),
  C('spd', 'Ходжа‑скороход', '+12% к скорости бега', 0, 'wind', 3, (m) => { m.spd *= 1.12; }),
  C('crit', 'Глаз сокола', '+12% шанс точного удара', 0, 'eye', 4, (m) => { m.crit += 0.12; }),
  C('area', 'Широкий узор', 'Взрывы и волны на 18% шире', 0, 'girih', 3, (m) => { m.area *= 1.18; }),
  C('orb', 'Сборщик искр', 'Искры солнца лечат вдвое сильнее и летят издалека', 0, 'spark', 2, (m) => { m.orb += 1; m.magnet += 1; }),
  C('armor', 'Кольчуга', '−14% получаемого урона', 0, 'shield', 3, (m) => { m.armor *= 0.86; }),
  C('ult', 'Зов рассвета', 'Ульта копится на 35% быстрее', 0, 'dawn', 3, (m) => { m.ult *= 1.35; }),
  C('regen', 'Зелёный чай', 'Вне боя возвращается 4 здоровья в секунду', 0, 'cup', 2, (m) => { m.regen += 4; }),
  C('dash', 'Второй рывок', '+1 заряд рывка', 1, 'dash', 2, (m) => { m.dashes++; }),
  C('jump', 'Лёгкая поступь', '+1 прыжок в воздухе и +5% скорости', 1, 'feather', 2, (m) => { m.jumps++; m.spd *= 1.05; }),
  C('nova', 'Огненный след', 'Рывок взрывается там, где ты стоял', 1, 'nova', 2, (m) => { m.dashNova++; }),
  C('boom', 'Цепная гибель', 'Убитые враги взрываются', 1, 'skull', 3, (m) => { m.killBoom++; }),
  C('vamp', 'Клык', '3% урона возвращается здоровьем', 1, 'fang', 2, (m) => { m.vamp += 0.03; }),
  C('critm', 'Острая сталь', 'Точный удар бьёт на 60% больнее', 1, 'blade', 3, (m) => { m.critMul += 0.6; m.crit += 0.04; }),
  C('thorn', 'Чертополох', 'Кто ударит тебя, получит в ответ', 1, 'thorn', 2, (m) => { m.thorns++; }),
  C('rage', 'Пляска на краю', 'До +70% урона, чем меньше здоровья', 1, 'flame', 2, (m) => { m.rage += 0.7; }),
  C('knock', 'Тяжёлая рука', 'Отбрасывание сильнее на 60%. Сбрасывай их в пропасть', 1, 'fist', 2, (m) => { m.knock *= 1.6; }),
  C('echo', 'Эхо купола', '25% шанс, что способность сработает дважды', 2, 'echo', 2, (m) => { m.echo += 0.25; }),
  C('second', 'Второе солнце', 'Один раз возродишься со взрывом', 2, 'phoenix', 2, (m) => { m.second++; }),
  C('proj', 'Двойник', '+1 снаряд к обычной атаке', 2, 'twin', 2, (m) => { m.proj++; }),
  C('fburn', 'Вечный огонь', 'Поджог жжёт на 80% сильнее', 0, 'flame', 3, (m) => { m.burn *= 1.8; }, { el: 'fire' }),
  C('wice', 'Мороз Хан‑Тенгри', 'Заморозка держится на 50% дольше, +10% урона', 0, 'flake', 2, (m) => { m.freeze *= 1.5; m.dmg *= 1.1; }, { el: 'water' }),
  C('erock', 'Сердце горы', '+20 здоровья и +12% урона', 0, 'mount', 3, (m, p) => { m.hp += 20; p.hp += 20; m.dmg *= 1.12; }, { el: 'earth' }),
  C('achain', 'Ветвистая молния', 'Молния скачет ещё по двум врагам', 0, 'bolt', 3, (m) => { m.chain += 2; }, { el: 'air' }),
];
const count = new Map<string, number>();
export const deck = { count, reset() { count.clear(); evo.clear(); } };
function swap(p: Player): Card | null { const s = pick(['q', 'e', 'c'] as const); const o = pick(ELS.filter((e) => e !== p.el)); const id = { fire: 'f', water: 'w', earth: 'e', air: 'a' }[o] + s; if (Object.values(p.slots).includes(id)) return null; const S = SPELLS[id]!; return C('swap_' + id, 'Дар: ' + S.name, `Клавиша ${s.toUpperCase()} теперь из стихии «${EL[o].name}». ${S.desc}`, 2, 'swap', 1, (_m, pl) => { pl.slots[s] = id; pl.cd[s] = 0; G.hud.slots(); }, { el: o }); }
const KEY: Record<Slot, string> = { m: 'ЛКМ', q: 'Q', e: 'E', c: 'C', x: 'X' };
/** после каких волн раздают пробуждения */
export const wakes = (wave: number) => wave === 2 || wave === 4 || wave === 7 || (wave > 10 && wave % 3 === 0);
/** пробуждения для трёх разных клавиш, которые ещё спят */
function wake(p: Player): Card[] { return shuffle((Object.keys(KEY) as Slot[]).filter((k) => EVO[p.slots[k]] && !evo.has(p.slots[k]))).slice(0, 3).map((k) => { const id = p.slots[k], l = EVO[id]!, v = (Math.random() * l.length) | 0, x = l[v]!; return C(`evo_${id}_${v + 1}`, 'Пробуждение: ' + x.name, `${KEY[k]}, «${SPELLS[id]!.name}». ${x.desc}`, 2, id, 1, (_m, pl) => { evo.set(id, v + 1); pl.cd[k] = 0; G.hud.slots(); }, { el: SPELLS[id]!.el }); }); }
export function deal(p: Player, wave: number): Card[] {
  const ok = CARDS.filter((c) => (count.get(c.id) ?? 0) < c.max && (!c.el || c.el === p.el)); const out = wakes(wave) ? wake(p) : []; const w = [1, 0.62 + wave * 0.03, 0.3 + wave * 0.03]; if (out.length < 3 && wave >= 2 && Math.random() < 0.4) { const s = swap(p); if (s) out.push(s); }
  while (out.length < 3 && ok.length) { let sum = 0; for (const c of ok) sum += w[c.rar]!; let r = Math.random() * sum; let i = 0; for (; i < ok.length - 1; i++) { r -= w[ok[i]!.rar]!; if (r <= 0) break; } out.push(ok.splice(i, 1)[0]!); } return shuffle(out);
}
export function take(c: Card, p: Player) { count.set(c.id, (count.get(c.id) ?? 0) + 1); c.f(p.mods, p); }
