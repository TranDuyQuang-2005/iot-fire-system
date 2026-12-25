import { Injectable } from '@angular/core';
import * as signalR from '@microsoft/signalr';
import { BehaviorSubject, Subject } from 'rxjs';
import { environment } from '../../environments/environment';
import { WorkerRealtime } from './worker-realtime';

@Injectable({ providedIn: 'root' })
export class RealtimeService {
  readonly telemetry$ = new Subject<any>();
  readonly fire$ = new Subject<any>();
  readonly alert$ = new Subject<any>();
  readonly connection$ = new Subject<any>();
  readonly commandStatus$ = new Subject<any>();
  readonly connected$ = new Subject<void>();
  private readonly presentationConnection = new BehaviorSubject<'connecting' | 'live' | 'interrupted'>('connecting');
  readonly presentationConnection$ = this.presentationConnection.asObservable();
  private readonly workerEvents = new Map([
    ['TelemetryUpdated', this.telemetry$],
    ['FireDetected', this.fire$],
    ['AlertCreated', this.alert$],
    ['DeviceConnectionChanged', this.connection$],
    ['CommandStatusChanged', this.commandStatus$]
  ]);
  private readonly worker = environment.workerRealtimeUrl
    ? new WorkerRealtime(
      environment.workerRealtimeUrl,
      () => this.reportConnected(),
      () => this.reportDisconnected(),
      (type, data) => this.workerEvents.get(type)?.next(data)
    )
    : undefined;

  private connection?: signalR.HubConnection;
  private workerDeviceId = 'ESP32_001';
  private startPromise?: Promise<void>;
  private intentionallyStopped = false;
  private retryTimer?: ReturnType<typeof setTimeout>;

  async start(): Promise<void> {
    this.intentionallyStopped = false;
    if (this.worker) {
      const token = localStorage.getItem('accessToken');
      if (!token) throw new Error('Authentication required');
      try {
        return this.worker.start(this.workerDeviceId, token);
      } catch (error) {
        this.reportDisconnected();
        throw error;
      }
    }
    if (this.connection?.state === signalR.HubConnectionState.Connected ||
        this.connection?.state === signalR.HubConnectionState.Reconnecting ||
        this.connection?.state === signalR.HubConnectionState.Connecting) return;
    if (this.startPromise) return this.startPromise;

    if (!this.connection) this.connection = this.createConnection();
    this.startPromise = this.connection.start()
      .then(() => this.reportConnected())
      .catch(error => {
        this.reportDisconnected();
        throw error;
      })
      .finally(() => this.startPromise = undefined);
    return this.startPromise;
  }

  selectDevice(deviceId: string): void {
    if (!this.worker || deviceId === this.workerDeviceId) return;
    this.workerDeviceId = deviceId;
    if (this.intentionallyStopped) return;
    clearTimeout(this.retryTimer);
    this.worker.stop();
    this.presentationConnection.next('connecting');
    void this.start().catch(() => undefined);
  }

  private createConnection(): signalR.HubConnection {
    const connection = new signalR.HubConnectionBuilder()
      .withUrl(environment.signalRUrl, {
        accessTokenFactory: () => localStorage.getItem('accessToken') ?? ''
      })
      .withAutomaticReconnect([0, 2000, 5000, 10000])
      .build();

    connection.on('TelemetryUpdated', value => this.telemetry$.next(value));
    connection.on('FireDetected', value => this.fire$.next(value));
    connection.on('AlertCreated', value => this.alert$.next(value));
    connection.on('DeviceConnectionChanged', value => this.connection$.next(value));
    connection.on('CommandStatusChanged', value => this.commandStatus$.next(value));
    connection.onreconnecting(() => this.presentationConnection.next('interrupted'));
    connection.onreconnected(() => this.reportConnected());
    connection.onclose(() => this.reportDisconnected());
    return connection;
  }

  private reportConnected(): void {
    clearTimeout(this.retryTimer);
    this.presentationConnection.next('live');
    this.connected$.next();
  }

  private reportDisconnected(): void {
    this.presentationConnection.next('interrupted');
    this.scheduleRetry();
  }

  private scheduleRetry(): void {
    if (this.intentionallyStopped) return;
    clearTimeout(this.retryTimer);
    this.retryTimer = setTimeout(() => this.start().catch(() => undefined), 5000);
  }

  async stop(): Promise<void> {
    this.intentionallyStopped = true;
    clearTimeout(this.retryTimer);
    this.worker?.stop();
    if (this.connection && this.connection.state !== signalR.HubConnectionState.Disconnected)
      await this.connection.stop();
  }
}
