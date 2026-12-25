import { Component, ElementRef, HostListener, computed, effect, inject, input, signal, viewChild } from '@angular/core';
import { Appearance } from './appearance';
import { PetMood } from './dashboard-view';

export interface SensorView {
  icon: string;
  label: string;
  value: string;
  detail: string;
  tone: string;
  humidityFill?: number;
  alert?: boolean;
}

@Component({
  selector: 'antam-house',
  standalone: true,
  templateUrl: './house.component.html'
})
export class HouseComponent {
  readonly ui = inject(Appearance);
  readonly sensors = input.required<SensorView[]>();
  readonly mood = input.required<PetMood>();
  readonly pumping = input(false);
  readonly hazard = input(false);
  readonly compact = input(false);
  readonly smoky = input(false);
  readonly burning = input(false);
  readonly variations = Array.from({ length: 4 }, () => (Math.random() - .5).toFixed(2) + 's');
  readonly visiblePets = computed(() => this.ui.pets().filter(pet => pet.visible));
  readonly railInView = signal(false);
  readonly inView = signal(true);
  private readonly petTrack = viewChild<ElementRef<HTMLElement>>('petTrack');
  readonly selected = signal(0);
  readonly hidden = signal(document.hidden);

  constructor() {
    const element = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
    effect(onCleanup => {
      const observer = new IntersectionObserver(([entry]) => this.inView.set(entry.isIntersecting), { rootMargin: '40px' });
      observer.observe(element);
      onCleanup(() => observer.disconnect());
    });
    effect(onCleanup => {
      const track = this.petTrack()?.nativeElement;
      if (!track) return;
      this.railInView.set(false);
      const observer = new IntersectionObserver(([entry]) => this.railInView.set(entry.isIntersecting));
      observer.observe(track);
      onCleanup(() => observer.disconnect());
    });
  }

  @HostListener('document:visibilitychange')
  onVisibility(): void { this.hidden.set(document.hidden); }
}
