import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';
import type { StagingDevice } from '../pages/dashboard/staging-panel';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  devices() { return this.http.get<any[]>(`${environment.apiBaseUrl}/devices`, { observe: 'response' }); }
  stagingDevices() { return this.http.get<StagingDevice[]>(`${environment.apiBaseUrl}/staging/devices`); }
  latest(deviceId: string) { return this.http.get<any>(`${environment.apiBaseUrl}/devices/${deviceId}/latest`); }
  readings(deviceId: string, pageSize = 100, options?: { from: string; to: string; page: number }) {
    const query = new URLSearchParams({ page: String(options?.page ?? 1), pageSize: String(pageSize) });
    if (options) {
      query.set('from', options.from);
      query.set('to', options.to);
    }
    return this.http.get<any>(`${environment.apiBaseUrl}/devices/${deviceId}/readings?${query}`);
  }
  events() { return this.http.get<any[]>(`${environment.apiBaseUrl}/events`); }
  alerts() { return this.http.get<any[]>(`${environment.apiBaseUrl}/alerts`); }
  command(deviceId: string, command: string) {
    return this.http.post<any>(`${environment.apiBaseUrl}/devices/${deviceId}/commands`, { command });
  }
  commandStatus(deviceId: string, commandId: string) {
    return this.http.get<import('./pending-commands').CommandResult>(
      `${environment.apiBaseUrl}/devices/${encodeURIComponent(deviceId)}/commands/${encodeURIComponent(commandId)}`);
  }
  setMode(deviceId: string, mode: 'AUTO' | 'MANUAL') {
    return this.http.put<any>(`${environment.apiBaseUrl}/devices/${deviceId}/mode`, { mode });
  }
  resetAlarm(deviceId: string) {
    return this.http.post<any>(`${environment.apiBaseUrl}/devices/${deviceId}/reset-alarm`, { verifiedOnSite: true });
  }
  registerPushToken(token: string, platform: string, deviceName: string) {
    return this.http.post(`${environment.apiBaseUrl}/push/register`, { token, platform, deviceName });
  }
  unregisterPushToken(token: string) {
    return this.http.post(`${environment.apiBaseUrl}/push/unregister`, { token });
  }
}
