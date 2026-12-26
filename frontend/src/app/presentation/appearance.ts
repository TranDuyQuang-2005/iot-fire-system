import { Capacitor, SystemBars, SystemBarsStyle } from '@capacitor/core';
import { Injectable, computed, effect, signal } from '@angular/core';
import { en, type Message } from './translations';

export type Language = 'vi' | 'en';
export type Theme = 'light' | 'dark' | 'system';
export type PetKind = 'dog' | 'cat';
export interface Pet { kind: PetKind; visible: boolean; }
interface Preferences { language: Language; theme: Theme; pets: Pet[]; showPets: boolean; motion: boolean; }

export const MAX_PETS = 4;
// Affects the pet and thermometer artwork only. No alert or control reads this value.
export const PET_WARMTH_C = 35;

const defaults: Preferences = {
  language: 'vi', theme: 'light', pets: [{ kind: 'dog', visible: true }, { kind: 'cat', visible: true }],
  showPets: true, motion: true
};

@Injectable({ providedIn: 'root' })
export class Appearance {
  private key = 'antam.appearance.v1';
  private readonly preferences = signal<Preferences>(this.load(this.key));
  private readonly systemDark = matchMedia('(prefers-color-scheme: dark)');
  private readonly reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  private readonly dark = signal(this.systemDark.matches);
  private readonly reduced = signal(this.reducedMotion.matches);

  readonly language = computed(() => this.preferences().language);
  readonly locale = computed(() => this.language() === 'vi' ? 'vi-VN' : 'en-GB');
  readonly theme = computed(() => this.preferences().theme);
  readonly palette = computed(() => this.theme() === 'system' ? (this.dark() ? 'dark' : 'light') : this.theme());
  readonly pets = computed(() => this.preferences().pets);
  readonly showPets = computed(() => this.preferences().showPets);
  readonly motion = computed(() => this.preferences().motion);
  readonly animate = computed(() => this.motion() && !this.reduced());
  private readonly numbers = computed(() => new Intl.NumberFormat(this.locale(), { maximumFractionDigits: 2 }));
  private readonly dates = computed(() => new Intl.DateTimeFormat(this.locale(), { dateStyle: 'short', timeStyle: 'short' }));
  private readonly timestamps = computed(() => new Intl.DateTimeFormat(this.locale(), { dateStyle: 'short', timeStyle: 'medium' }));

  constructor() {
    effect(onCleanup => {
      const onDark = (event: MediaQueryListEvent) => this.dark.set(event.matches);
      const onReduced = (event: MediaQueryListEvent) => this.reduced.set(event.matches);
      this.systemDark.addEventListener('change', onDark);
      this.reducedMotion.addEventListener('change', onReduced);
      onCleanup(() => {
        this.systemDark.removeEventListener('change', onDark);
        this.reducedMotion.removeEventListener('change', onReduced);
      });
    });
    effect(() => {
      const root = document.documentElement;
      root.lang = this.language();
      root.dataset['antamTheme'] = this.palette();
      if (Capacitor.isNativePlatform()) {
        void SystemBars.setStyle({ style: this.palette() === 'dark' ? SystemBarsStyle.Dark : SystemBarsStyle.Light })
          .catch(() => undefined);
      }
    });
    effect(() => {
      const root = document.documentElement;
      root.dataset['antamMotion'] = this.animate() ? 'on' : 'off';
    });
  }

  useAccount(username?: string | null): void {
    const key = username ? 'antam.appearance.v1.' + encodeURIComponent(username) : 'antam.appearance.v1';
    if (key === this.key) return;
    this.key = key;
    this.preferences.set(this.load(key));
  }

  text(message: Message | string): string {
    return this.language() === 'en' && Object.hasOwn(en, message) ? en[message as Message] : message;
  }

  number(value: unknown): string {
    return typeof value === 'number' && Number.isFinite(value) ? this.numbers().format(value) : '—';
  }

  date(value: string | null | undefined, seconds = false): string {
    const time = value ? Date.parse(value) : NaN;
    return Number.isFinite(time) ? (seconds ? this.timestamps() : this.dates()).format(time) : '—';
  }

  setLanguage(language: Language): void { this.update({ language }); }
  setTheme(theme: Theme): void { this.update({ theme }); }
  togglePets(): void { this.update({ showPets: !this.showPets() }); }
  setMotion(motion: boolean): void { this.update({ motion }); }

  addPet(kind: PetKind): void {
    if (this.pets().length < MAX_PETS) this.update({ pets: [...this.pets(), { kind, visible: true }] });
  }

  removePet(index: number): void {
    this.update({ pets: this.pets().filter((_, position) => position !== index) });
  }

  changePet(index: number, change: Partial<Pet>): void {
    this.update({ pets: this.pets().map((pet, position) => position === index ? { ...pet, ...change } : pet) });
  }

  private update(change: Partial<Preferences>): void {
    const next = { ...this.preferences(), ...change };
    this.preferences.set(next);
    try { localStorage.setItem(this.key, JSON.stringify(next)); } catch { /* Keep preferences for this session. */ }
  }

  private load(key: string): Preferences {
    try {
      const guest = JSON.parse(localStorage.getItem('antam.appearance.v1') ?? 'null');
      const saved = JSON.parse(localStorage.getItem(key) ?? 'null');
      const pets = Array.isArray(saved?.pets)
        ? saved.pets.filter((item: Pet | null) => item?.kind === 'dog' || item?.kind === 'cat')
          .slice(0, MAX_PETS).map((item: Pet) => ({ kind: item.kind, visible: item.visible !== false }))
        : defaults.pets;
      const theme = saved?.theme ?? guest?.theme;
      return {
        language: (saved?.language ?? guest?.language) === 'en' ? 'en' : 'vi',
        theme: theme === 'dark' || theme === 'system' ? theme : 'light',
        showPets: saved?.showPets !== false, motion: saved?.motion !== false, pets
      };
    } catch { return defaults; }
  }
}
