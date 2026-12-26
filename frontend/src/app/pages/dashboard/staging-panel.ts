import { Component, EventEmitter, Input, Output, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Appearance } from '../../presentation/appearance';

export interface StagingDevice {
  code: string;
  roomId: string;
  room: string;
  homeId: string;
  home: string;
  origin: 'SIMULATED' | 'REAL_DEVICE';
  role: 'Owner' | 'Operator' | 'Viewer';
}

interface TraceRow {
  atMs: number;
  before: string;
  after: string;
  ruleId: string | null;
  output: object;
}

@Component({
  selector: 'app-staging-panel',
  imports: [FormsModule],
  template: `
    @if (directory.length > 1) {
      <div class="selectors">
        <label>{{ ui.text('Nhà') }} <select [(ngModel)]="home" (ngModelChange)="room = ''">
          <option value="">{{ ui.text('Tất cả') }}</option>
          @for (item of homes; track item[0]) { <option [value]="item[0]">{{ item[1] }}</option> }
        </select></label>
        <label>{{ ui.text('Phòng') }} <select [(ngModel)]="room">
          <option value="">{{ ui.text('Tất cả') }}</option>
          @for (item of rooms; track item[0]) { <option [value]="item[0]">{{ item[1] }}</option> }
        </select></label>
        <label>{{ ui.text('Thiết bị') }} <select [ngModel]="selected" (ngModelChange)="selection.emit($event)">
          <option value="" disabled>{{ ui.text('Thiết bị') }}</option>
          @for (item of visible; track item.code) {
            <option [value]="item.code">{{ item.code }} · {{ state(item.code) }} · {{ item.origin }}</option>
          }
        </select></label>
      </div>
    }
    @if (active; as item) {
      <p>{{ item.home }} / {{ item.room }} · {{ item.origin }} · {{ state(item.code) }}
        @if (health) { · Outbox {{ health }} }
      </p>
    }
    @if (showTwin) {
      <details>
        <summary>Digital Twin</summary>
        <label>{{ ui.text('Mở timeline mô phỏng') }} <input type="file" accept=".json,application/json" (change)="open($event)"></label>
        @if (fileError) { <p role="status">{{ ui.text('Tệp mô phỏng không hợp lệ') }}</p> }
        @if (trace.length) {
          <p>{{ traceDevice }} · SIMULATED · {{ trace.length }}</p>
          <div class="timeline"><table>
            <thead><tr><th>ms</th><th>{{ ui.text('Trạng thái') }}</th><th>Rule</th><th>Output</th></tr></thead>
            <tbody>@for (row of trace; track $index) {
              <tr><td>{{ row.atMs }}</td><td>{{ row.before }} → {{ row.after }}</td><td>{{ row.ruleId }}</td>
                <td>{{ outputLabel(row.output) }}</td></tr>
            }</tbody>
          </table></div>
        }
      </details>
    }
  `,
  styles: [`
    :host { display: block; margin-block: .5rem 1rem; }
    .selectors { display: flex; flex-wrap: wrap; gap: .75rem; }
    label { display: flex; gap: .35rem; align-items: center; flex-wrap: wrap; }
    select, input { color: inherit; background: var(--surface, Canvas); border: 1px solid currentColor; border-radius: .4rem; padding: .3rem; max-width: 100%; }
    details { margin-block: .5rem; } summary { cursor: pointer; } .timeline { overflow: auto; max-height: 20rem; }
    table { border-collapse: collapse; } th, td { text-align: start; padding: .25rem .55rem; white-space: nowrap; }
  `],
})
export class StagingPanel {
  readonly ui = inject(Appearance);
  @Input() directory: StagingDevice[] = [];
  @Input() selected = '';
  @Input() showTwin = false;
  @Input() referenceTime = Date.now();
  @Input() health?: string;
  @Input() deviceStatuses: { deviceCode: string; status: string; lastSeen?: string }[] = [];
  @Output() selection = new EventEmitter<string>();
  home = '';
  room = '';
  trace: TraceRow[] = [];
  traceDevice = '';
  fileError = false;

  get homes() { return [...new Map(this.directory.map(d => [d.homeId, d.home]))]; }
  get rooms() { return [...new Map(this.directory.filter(d => !this.home || d.homeId === this.home).map(d => [d.roomId, d.room]))]; }
  get visible() { return this.directory.filter(d => (!this.home || d.homeId === this.home) && (!this.room || d.roomId === this.room)); }
  get active() { return this.directory.find(d => d.code === this.selected); }
  state(id: string) {
    const item = this.deviceStatuses.find(d => d.deviceCode === id);
    if (!item || item.status !== 'ONLINE') return 'OFFLINE';
    return this.referenceTime - Date.parse(item.lastSeen ?? '') <= 10_000 ? 'ONLINE' : 'STALE';
  }

  outputLabel(output: object): string {
    return Object.entries(output).filter(([, value]) => value === true).map(([key]) => key).join(', ');
  }

  async open(event: Event) {
    const file = (event.target as HTMLInputElement).files?.[0];
    this.trace = [];
    this.fileError = false;
    if (!file) return;
    try {
      if (file.size > 5_000_000) throw new Error();
      const trace = JSON.parse(await file.text());
      if (trace.source !== 'SIMULATED' || !/^SIM-[\w-]+$/.test(trace.deviceId) || !Array.isArray(trace.timeline)) throw new Error();
      this.trace = trace.timeline.filter((row: TraceRow) => Number.isFinite(row?.atMs) &&
        typeof row.before === 'string' && typeof row.after === 'string' && row.output && typeof row.output === 'object').slice(0, 2000);
      this.traceDevice = trace.deviceId;
    } catch {
      this.fileError = true;
    }
  }
}
