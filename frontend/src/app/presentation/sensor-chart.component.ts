import { Component, ElementRef, computed, effect, inject, input, signal, viewChild } from '@angular/core';
import { Chart } from 'chart.js/auto';
import type { ChartOptions, Plugin } from 'chart.js';
import { Appearance } from './appearance';
import { Metric, metricValue, metrics, Reading } from './dashboard-view';

export interface ChartEvent { createdAt: string; title: string; severity: string; }
type Point = { x: number; y: number | null };
const DISPLAY_GAP_MS = 25_000;

@Component({
  selector: 'antam-chart',
  standalone: true,
  templateUrl: './sensor-chart.component.html'
})
export class SensorChartComponent {
  readonly ui = inject(Appearance);
  readonly metric = input.required<Metric>();
  readonly readings = input.required<Reading[]>();
  readonly latest = input<Reading | null>(null);
  readonly events = input<ChartEvent[]>([]);
  readonly compact = input(false);
  readonly plot = viewChild<ElementRef<HTMLCanvasElement>>('plot');
  readonly cursor = signal<number | null>(null);
  readonly metricValue = metricValue;
  private readonly rateNumbers = computed(() => new Intl.NumberFormat(this.ui.locale(), { maximumFractionDigits: 4 }));

  private readonly instance = signal<Chart<'line', Point[], number> | null>(null);
  private chartLook = '';

  config() { return metrics[this.metric()]; }

  readonly samples = computed(() => {
    const metric = this.metric();
    return this.readings().flatMap(reading => {
      const x = Date.parse(reading.receivedAt);
      return Number.isFinite(x) ? [{ x, y: metricValue(reading, metric) }] : [];
    });
  });

  readonly validSamples = computed(() => this.samples()
    .filter((point): point is { x: number; y: number } => point.y !== null));

  readonly extent = computed(() => {
    const points = this.validSamples();
    if (!points.length) return null;
    const values = points.map(point => point.y);
    return {
      min: Math.min(...values),
      max: Math.max(...values),
      average: values.reduce((sum, value) => sum + value, 0) / values.length,
      count: values.length
    };
  });

  display(value: number | null): string {
    if (value === null) return '—';
    if (this.metric() === 'flameConfirmed')
      return this.ui.text(value === 2 ? 'Có lửa' : value === 1 ? 'Nghi ngờ' : 'Không phát hiện');
    return (this.metric() === 'temperatureRate' ? this.rateNumbers().format(value) : this.ui.number(value)) + (this.config().unit ? ' ' + this.config().unit : '');
  }

  sampleLabel(): string {
    const points = this.validSamples();
    const row = points[Math.min(this.cursor() ?? points.length - 1, points.length - 1)];
    return row ? this.ui.date(new Date(row.x).toISOString(), true) + ' · ' + this.display(row.y) : '—';
  }

  sampleTime(timestamp: number): string { return new Date(timestamp).toISOString(); }

  inspect(index: number): void { this.cursor.set(index); }

  constructor() {
    effect(onCleanup => {
      const canvas = this.plot()?.nativeElement;
      if (!canvas) return;
      const chart = new Chart<'line', Point[], number>(canvas, {
        type: 'line', data: { datasets: [] }, plugins: [this.eventMarkers()]
      });
      this.chartLook = '';
      this.instance.set(chart);
      onCleanup(() => {
        chart.destroy();
        this.instance.set(null);
      });
    });

    effect(() => {
      const chart = this.instance();
      const metric = this.metric();
      const palette = this.ui.palette();
      const locale = this.ui.locale();
      const points = this.samples();
      this.events();
      if (!chart) return;
      const spansDay = (points.at(-1)?.x ?? 0) - (points[0]?.x ?? 0) >= 12 * 3_600_000;
      const look = [metric, palette, locale, spansDay].join('|');
      if (this.chartLook !== look) {
        this.chartLook = look;
        const style = getComputedStyle(document.documentElement);
        const color = style.getPropertyValue(this.config().color).trim();
        const muted = style.getPropertyValue('--muted').trim();
        const grid = style.getPropertyValue('--line').trim();
        const tickTime = new Intl.DateTimeFormat(locale, spansDay
          ? { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }
          : { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        chart.data.datasets = [{
          data: [], label: this.ui.text(this.config().label),
          borderColor: color, backgroundColor: color + '20', borderWidth: 2,
          spanGaps: false, stepped: metric === 'flameConfirmed', fill: true,
          pointRadius: 0, pointHoverRadius: 5
        }];
        const options: ChartOptions<'line'> = {
          responsive: true, maintainAspectRatio: false, animation: false, parsing: false, locale,
          color: muted, interaction: { intersect: false, mode: 'nearest', axis: 'x' },
          plugins: {
            legend: { display: false },
            tooltip: {
              backgroundColor: palette === 'dark' ? '#e4f6f0' : '#163530',
              titleColor: palette === 'dark' ? '#163530' : '#fff', bodyColor: palette === 'dark' ? '#163530' : '#fff',
              displayColors: false,
              callbacks: {
                title: items => items.length ? this.ui.date(new Date(items[0].parsed.x ?? 0).toISOString(), true) : '',
                label: item => this.display(item.parsed.y)
              }
            }
          },
          scales: {
            x: { type: 'linear', bounds: 'data', ticks: { callback: value => tickTime.format(Number(value)), color: muted, maxTicksLimit: 4, maxRotation: 0 }, grid: { display: false } },
            y: {
              min: metric === 'flameConfirmed' ? 0 : undefined,
              max: metric === 'flameConfirmed' ? 2 : undefined,
              grid: { color: grid },
              ticks: { color: muted, maxTicksLimit: 4, stepSize: metric === 'flameConfirmed' ? 1 : undefined,
                callback: value => metric === 'flameConfirmed' ? this.display(Number(value))
                  : metric === 'temperatureRate' ? this.rateNumbers().format(Number(value)) : this.ui.number(Number(value)) }
            }
          }
        };
        chart.options = options;
      }
      const data: Point[] = [];
      for (const point of points) {
        const previous = data.at(-1);
        if (previous && point.x - previous.x > DISPLAY_GAP_MS) data.push({ x: previous.x + 1, y: null });
        data.push(point);
      }
      const dataset = chart.data.datasets[0];
      dataset.data = data;
      dataset.pointRadius = this.validSamples().length < 3 ? 3 : 0;
      chart.update('none');
    });
  }

  private eventMarkers(): Plugin<'line'> {
    return {
      id: 'antamEventMarkers',
      afterDatasetsDraw: chart => {
        if (this.compact()) return;
        const { ctx, chartArea, scales } = chart;
        const time = scales['x'];
        if (!time || !chartArea) return;
        for (const event of this.events()) {
          if (event.severity !== 'WARNING' && event.severity !== 'CRITICAL') continue;
          const x = time.getPixelForValue(Date.parse(event.createdAt));
          if (!Number.isFinite(x) || x < chartArea.left || x > chartArea.right) continue;
          ctx.save();
          ctx.strokeStyle = getComputedStyle(document.documentElement)
            .getPropertyValue(event.severity === 'CRITICAL' ? '--danger' : '--warning').trim();
          ctx.setLineDash([3, 4]);
          ctx.beginPath();
          ctx.moveTo(x, chartArea.top);
          ctx.lineTo(x, chartArea.bottom);
          ctx.stroke();
          ctx.restore();
        }
      }
    };
  }
}
