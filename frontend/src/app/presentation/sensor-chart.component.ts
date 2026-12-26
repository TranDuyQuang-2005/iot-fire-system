import { Component, ElementRef, computed, effect, inject, input, signal, viewChild } from '@angular/core';
import { Chart } from 'chart.js/auto';
import type { Plugin } from 'chart.js';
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

  private chart?: Chart<'line', Point[], number>;
  private chartLook = '';

  config() { return metrics[this.metric()]; }

  readonly extent = computed(() => {
    const metric = this.metric();
    const values = this.readings().map(reading => metricValue(reading, metric)).filter(value => value !== null);
    return values.length ? { min: Math.min(...values), max: Math.max(...values) } : null;
  });

  display(value: number | null): string {
    if (value === null) return '—';
    if (this.metric() === 'flameConfirmed')
      return this.ui.text(value === 2 ? 'Có lửa' : value === 1 ? 'Nghi ngờ' : 'Không phát hiện');
    return (this.metric() === 'temperatureRate' ? this.rateNumbers().format(value) : this.ui.number(value)) + (this.config().unit ? ' ' + this.config().unit : '');
  }

  sampleLabel(): string {
    const index = Math.min(this.cursor() ?? this.readings().length - 1, this.readings().length - 1);
    const row = this.readings()[index];
    return row ? this.ui.date(row.receivedAt, true) + ' · ' + this.display(metricValue(row, this.metric())) : '—';
  }

  inspect(index: number): void { this.cursor.set(index); }

  constructor() {
    effect(onCleanup => {
      const canvas = this.plot()?.nativeElement;
      if (!canvas) return;
      this.chartLook = '';
      this.chart = new Chart<'line', Point[], number>(canvas, {
        type: 'line',
        data: { datasets: [] },
        options: { responsive: true, maintainAspectRatio: false, animation: false, parsing: false },
        plugins: [this.eventMarkers()]
      });
      onCleanup(() => {
        this.chart?.destroy();
        this.chart = undefined;
      });
    });
    effect(() => {
      const canvas = this.plot()?.nativeElement;
      const metric = this.metric();
      const palette = this.ui.palette();
      const locale = this.ui.locale();
      const data: Point[] = [];
      for (const reading of this.readings()) {
        const x = Date.parse(reading.receivedAt);
        const previous = data.at(-1);
        if (previous && x - previous.x > DISPLAY_GAP_MS) data.push({ x: previous.x + 1, y: null });
        data.push({ x, y: metricValue(reading, metric) });
      }
      this.events();
      if (!canvas || !this.chart) return;
      const look = [metric, palette, locale].join('|');
      if (this.chartLook !== look) {
        this.chartLook = look;
        const style = getComputedStyle(document.documentElement);
        const color = style.getPropertyValue(this.config().color).trim();
        const muted = style.getPropertyValue('--muted').trim();
        const grid = style.getPropertyValue('--line').trim();
        const tickTime = new Intl.DateTimeFormat(locale, { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        this.chart.data.datasets = [{
          data: [], label: this.ui.text(this.config().label),
          borderColor: color, backgroundColor: color + '20', borderWidth: 2,
          spanGaps: false, stepped: metric === 'flameConfirmed', fill: true,
          pointRadius: 0, pointHoverRadius: 4
        }];
        this.chart.options = {
          ...this.chart.options, locale, color: muted, interaction: { intersect: false, mode: 'nearest', axis: 'x' },
          plugins: {
            legend: { display: false },
            tooltip: {
              backgroundColor: palette === 'dark' ? '#e4f6f0' : '#163530',
              titleColor: palette === 'dark' ? '#163530' : '#fff', bodyColor: palette === 'dark' ? '#163530' : '#fff',
              displayColors: false,
              callbacks: {
                title: items => this.ui.date(new Date(items[0].parsed.x ?? 0).toISOString(), true),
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
      }
      const dataset = this.chart.data.datasets[0];
      dataset.data = data;
      dataset.pointRadius = data.filter(point => point.y !== null).length < 3 ? 3 : 0;
      this.chart.update('none');
    });
  }

  private eventMarkers(): Plugin<'line'> {
    return {
      id: 'antamEventMarkers',
      afterDatasetsDraw: chart => {
        if (this.compact()) return;
        const { ctx, chartArea, scales } = chart;
        for (const event of this.events()) {
          if (event.severity !== 'WARNING' && event.severity !== 'CRITICAL') continue;
          const x = scales['x'].getPixelForValue(Date.parse(event.createdAt));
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
