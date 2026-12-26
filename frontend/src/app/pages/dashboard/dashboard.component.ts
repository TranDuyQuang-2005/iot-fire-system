import { Component, HostListener, OnDestroy, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { NavigationEnd, Router } from '@angular/router';
import { Capacitor } from '@capacitor/core';
import { Appearance } from '../../presentation/appearance';
import { HouseComponent, SensorView } from '../../presentation/house.component';
import { SensorChartComponent } from '../../presentation/sensor-chart.component';
import { chartMetrics, commandReasonLabel, mergeReadings, metrics, Metric, petMood, Reading } from '../../presentation/dashboard-view';
import { Observable, Subscription, timeout } from 'rxjs';
import { CommandRequest, CommandResult, PendingCommands } from '../../core/pending-commands';
import { environment } from '../../../environments/environment';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { RealtimeService } from '../../core/realtime.service';
import { PushNotificationService } from '../../core/push-notification.service';
import { StagingDevice, StagingPanel } from './staging-panel';

type Page = 'home' | 'charts' | 'devices' | 'history' | 'notifications' | 'appearance';
type HistoryRange = 'recent' | '1h' | '24h' | '7d';
const HOUR_MS = 3_600_000;
const COMMAND_WAIT_MS = 18_000;
const historyHours = { recent: 0, '1h': 1, '24h': 24, '7d': 168 };
type ToastMessage = string | { command: string; status: string };
type ActivityType = 'ALL' | 'ALERT' | 'SYSTEM' | 'CONTROL';
type ActivitySeverity = 'ALL' | 'NORMAL' | 'INFO' | 'WARNING' | 'CRITICAL';
type ActivitySort = 'NEWEST' | 'OLDEST' | 'SEVERITY';

interface CommandView {
  command: string;
  status: string;
  reason?: string;
}

interface ActivityItem {
  id: string;
  category: Exclude<ActivityType, 'ALL'>;
  severity: Exclude<ActivitySeverity, 'ALL'>;
  title: string;
  message: string;
  createdAt: string;
  deviceName: string;
  deviceCode?: string;
  expanded?: boolean;
}

interface NotificationItem extends ActivityItem { read: boolean; }
interface ToastItem {
  id: number;
  title: string;
  message: ToastMessage;
  severity: Exclude<ActivitySeverity, 'ALL'>;
}

function loadReadNotificationIds(): string[] {
  try {
    const value = JSON.parse(localStorage.getItem('iot-fire-read-notifications') ?? '[]');
    return Array.isArray(value) ? value.filter(item => typeof item === 'string') : [];
  } catch {
    return [];
  }
}

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, HouseComponent, SensorChartComponent, StagingPanel],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.css']
})
export class DashboardComponent implements OnInit, OnDestroy {
  readonly ui = inject(Appearance);
  readonly native = Capacitor.isNativePlatform();
  readonly metrics = metrics;
  readonly chartMetrics = chartMetrics;
  readonly ranges: HistoryRange[] = ['recent', '1h', '24h', '7d'];
  readonly languages = ['vi', 'en'] as const;
  readonly themes = ['light', 'dark', 'system'] as const;
  readonly petKinds = ['dog', 'cat'] as const;
  readonly navigation = [
    { page: 'home', icon: 'home', label: 'Trang chủ' },
    { page: 'charts', icon: 'trend', label: 'Biểu đồ' },
    { page: 'devices', icon: 'device', label: 'Thiết bị' },
    { page: 'history', icon: 'history', label: 'Lịch sử' },
    { page: 'notifications', icon: 'bell', label: 'Thông báo' }
  ] as const;
  compactLayout = this.native || matchMedia('(max-width: 767px)').matches;
  @HostListener('window:resize')
  onResize(): void { this.compactLayout = this.native || matchMedia('(max-width: 767px)').matches; }

  page: Page = 'home';
  historyRange: HistoryRange = 'recent';
  historyLoading = false;
  historyError = false;
  historyTotal = 0;
  historyPage = 1;
  readonly historyPageSize = 500;
  private historyAnchor = Date.now();
  transport: 'connecting' | 'live' | 'interrupted' = 'connecting';
  private historyRequest?: Subscription;
  private activitiesRequest?: Subscription;
  private hasConnected = false;
  private latestRequest?: Subscription;
  private latestUnavailable = false;
  private liveReadings: Reading[] = [];
  private historyRows: Reading[] = [];
  private overviewRows: Reading[] = [];
  private readonly pageFromLocation = () => this.page = this.urlPage();

  private api = inject(ApiService);
  private auth = inject(AuthService);
  private realtime = inject(RealtimeService);
  private push = inject(PushNotificationService);
  private router = inject(Router);
  private subs: Subscription[] = [];
  private toastSequence = 0;
  private readonly toastTimers = new Map<number, ReturnType<typeof setTimeout>>();
  private readonly readNotificationIds = new Set<string>(loadReadNotificationIds());
  private readonly recentEventIds = new Set<string>();
  private readonly pendingCommands = new PendingCommands();
  private readonly commandTimers = new Map<CommandRequest, ReturnType<typeof setTimeout>>();
  private currentTime = Date.now();
  private freshnessTimer?: ReturnType<typeof setInterval>;

  devices: any[] = [];
  selectedDevice = 'ESP32_001';
  stagingDirectory: StagingDevice[] = [];
  private stagingClockOffset = 0;
  get stagingNow(): number { return this.currentTime + this.stagingClockOffset; }
  activityDevice = '';
  latest: any = null;
  readings: Reading[] = [];
  overviewReadings: Reading[] = [];
  chartEvents: ActivityItem[] = [];
  recentActivities: ActivityItem[] = [];
  alerts: any[] = [];
  activities: ActivityItem[] = [];
  notifications: NotificationItem[] = [];
  toasts: ToastItem[] = [];
  fireAlert: any = null;
  lastCommand: CommandView | null = null;
  apiError = '';
  realtimeError = '';
  loading = true;
  get commandBusy(): boolean { return this.pendingCommands.waiting(this.selectedDevice); }
  notificationPermissionDenied = false;
  importantNotificationsOnly = false;
  chartMetric: Metric = 'temperature';
  activityType: ActivityType = 'ALL';
  activitySeverity: ActivitySeverity = 'ALL';
  activitySort: ActivitySort = 'NEWEST';
  activitySearch = '';
  activityPage = 1;
  readonly activityPageSize = 5;
  role = this.auth.role();
  username = localStorage.getItem('username') ?? 'Người dùng';

  get device(): any | undefined {
    return this.devices.find(d => d.deviceCode === this.selectedDevice);
  }

  get isOnline(): boolean {
    return this.device?.status === 'ONLINE';
  }

  get selectedDeviceName(): string {
    return this.friendlyDeviceName(this.device ?? { deviceCode: this.selectedDevice });
  }

  get lastSeen(): string | null {
    return this.device?.lastSeen ?? this.latest?.lastSeen ?? this.latest?.receivedAt ?? null;
  }

  get currentState(): string {
    return this.latest?.systemState ?? this.latest?.state ?? this.device?.currentState ?? 'UNKNOWN';
  }

  get currentMode(): string {
    return this.latest?.mode ?? this.device?.currentMode ?? 'UNKNOWN';
  }

  stateLabel(state: string): string {
    const labels: Record<string, string> = {
      NORMAL: 'Bình thường', HOT: 'Nhiệt độ cao', WARNING: 'Cảnh báo',
      HIGH_RISK: 'Nguy cơ cao', FIRE: 'Phát hiện cháy',
      SUPPRESSING: 'Đang xử lý', POST_FIRE: 'Sau sự cố', UNKNOWN: 'Chưa xác định', OFFLINE: 'Mất kết nối'
    };
    return this.ui.text(labels[state] ?? labels['UNKNOWN']);
  }

  get modeLabel(): string {
    return this.currentMode === 'AUTO' ? 'Tự động' : this.currentMode === 'MANUAL' ? 'Thủ công' : 'Chưa xác định';
  }

  get isCriticalState(): boolean {
    return ['HIGH_RISK', 'FIRE', 'SUPPRESSING'].includes(this.currentState);
  }

  stateDescription(state: string): string {
    const descriptions: Record<string, string> = {
      NORMAL: 'Chưa phát hiện cảnh báo từ thiết bị.',
      HOT: 'Nhiệt độ cao hơn bình thường, hãy tiếp tục theo dõi.',
      WARNING: 'Hệ thống phát hiện dấu hiệu bất thường cần chú ý.',
      HIGH_RISK: 'Hệ thống ghi nhận nguy cơ cháy ở mức cao.',
      FIRE: 'Đã phát hiện cháy. Hệ thống đang ưu tiên các biện pháp an toàn.',
      SUPPRESSING: 'Hệ thống đang thực hiện quy trình xử lý cháy.',
      POST_FIRE: 'Sự cố đã giảm, cần kiểm tra trước khi đặt lại cảnh báo.',
      UNKNOWN: 'Chưa nhận được dữ liệu trạng thái mới.',
      OFFLINE: 'Không nhận được dữ liệu mới từ thiết bị giám sát.'
    };
    return this.ui.text(descriptions[state] ?? descriptions['UNKNOWN']);
  }

  get isSafetyState(): boolean {
    return ['WARNING', 'HIGH_RISK', 'FIRE', 'SUPPRESSING'].includes(this.currentState);
  }

  get buzzerSafetyMessage(): string {
    if (this.currentState === 'HIGH_RISK')
      return 'Còi bắt buộc hoạt động khi hệ thống ở mức nguy cơ cao.';
    if (this.currentState === 'FIRE')
      return 'Không thể tắt còi khi đã xác nhận cháy.';
    if (this.currentState === 'SUPPRESSING')
      return 'Không thể tắt còi trong quá trình xử lý cháy.';
    if (this.currentState === 'POST_FIRE')
      return 'Cảnh báo sau sự cố được duy trì cho đến khi đặt lại an toàn.';
    if (this.currentState === 'WARNING' && this.currentMode === 'MANUAL')
      return 'Ở chế độ Thủ công, bạn có thể tắt còi nhưng trạng thái Cảnh báo vẫn được duy trì.';
    return '';
  }

  get controlsDisabled(): boolean {
    return !this.isOnline || this.commandBusy || this.stagingDirectory.find(d => d.code === this.selectedDevice)?.role === 'Viewer';
  }

  get userInitial(): string {
    return this.username.trim().charAt(0).toUpperCase() || 'U';
  }

  get telemetryLive(): boolean {
    const timestamp = Date.parse(this.latest?.receivedAt ?? '');
    const limit = environment.workerRealtimeUrl ? 15_000 : 10_000;
    return this.isOnline && this.transport === 'live' && !this.latestUnavailable &&
      Number.isFinite(timestamp) && this.stagingNow - timestamp < limit;
  }

  get visibleState(): string {
    if (this.telemetryLive) return this.currentState;
    return !this.device || this.isOnline ? 'UNKNOWN' : 'OFFLINE';
  }

  get dangerVisible(): boolean {
    return this.isCriticalState || this.currentState === 'WARNING' || this.hasNewFireEvent;
  }

  get hasNewFireEvent(): boolean {
    if (!this.fireAlert || this.fireAlert.historical) return false;
    const eventTime = Date.parse(this.fireAlert.createdAt ?? '');
    const readingTime = Date.parse(this.latest?.receivedAt ?? '');
    return !Number.isFinite(readingTime) || eventTime >= readingTime;
  }

  get bannerState(): string {
    if (this.hasNewFireEvent && !this.isCriticalState) return 'FIRE';
    return this.dangerVisible ? this.currentState : this.visibleState;
  }

  get bannerTone(): string {
    if (['HIGH_RISK', 'FIRE', 'SUPPRESSING'].includes(this.bannerState)) return 'state-danger';
    if (this.bannerState === 'WARNING') return 'state-warning';
    if (this.bannerState === 'POST_FIRE' || this.bannerState === 'HOT') return 'state-caution';
    return this.bannerState === 'NORMAL' ? 'state-normal' : 'state-offline';
  }

  get visualMood() {
    return petMood(this.bannerState, this.telemetryLive, this.latest?.dhtOk === false ? null : this.latest?.temperature);
  }

  get temperatureRate(): string {
    const rate = this.latest?.temperatureRate;
    return this.latest?.dhtOk !== false && (!this.latest?.dhtQuality || this.latest.dhtQuality === 'OK') &&
      typeof rate === 'number' && Number.isFinite(rate)
      ? (rate > 0 ? '+' : '') + this.ui.number(rate) + ' °C/s' : '—';
  }

  get sensors(): SensorView[] {
    const data = this.latest;
    const missing = this.ui.text('Chưa có dữ liệu');
    const stale = data && !this.telemetryLive ? this.ui.text('Dữ liệu cũ') + ' · ' + this.ui.date(data.receivedAt, true) + ' · ' : '';
    const historical = stale ? this.ui.text('Lần đo trước') + ' · ' : '';
    const smokeLabel = { NORMAL: 'Bình thường', WARNING: 'Cần chú ý', CRITICAL: 'Nguy hiểm' }[String(data?.smokeLevel)] ?? 'Chưa có dữ liệu';
    const flameLabel = data?.flameConfirmed === true ? 'Có lửa' : data?.flameDetected === true ? 'Nghi ngờ'
      : data?.flameConfirmed === false && data?.flameDetected === false ? 'Không phát hiện' : 'Chưa có dữ liệu';
    const quality = data?.dhtQuality ?? (data?.dhtOk === false ? 'INVALID' : undefined);
    const failed = !!quality && quality !== 'OK';
    const qualityLabel = quality === 'STALE' ? 'Dữ liệu cảm biến đã cũ'
      : quality === 'INVALID' ? 'Lỗi cảm biến' : 'Chưa có dữ liệu';
    const dhtDetail = failed ? this.ui.text(qualityLabel) : missing;
    const temperature = failed ? null : data?.temperature;
    const humidity = failed ? null : data?.humidity;
    const format = (value: unknown, unit: string) => Number.isFinite(value) ? this.ui.number(value) + unit : '—';
    return [
      { icon: 'temp', label: 'Nhiệt độ', value: format(temperature, '°C'), tone: 'temperature',
        detail: stale + (this.temperatureRate === '—' ? dhtDetail : this.temperatureRate) },
      { icon: 'drop', label: 'Độ ẩm', value: format(humidity, '%'), tone: 'humidity',
        humidityFill: Number.isFinite(humidity) && humidity >= 0 && humidity <= 100 ? humidity : undefined,
        detail: stale + (Number.isFinite(humidity) ? this.ui.text('Độ ẩm không khí') : dhtDetail) },
      { icon: 'smoke', label: 'Khói / khí', value: (smokeLabel === 'Chưa có dữ liệu' ? '' : historical) + this.ui.text(smokeLabel), tone: 'smoke',
        alert: this.telemetryLive && (data?.smokeLevel === 'CRITICAL' || data?.smokeLevel === 'WARNING'),
        detail: stale + (Number.isFinite(data?.smokeRaw) ? this.ui.number(data.smokeRaw) + ' ADC' : missing) },
      { icon: 'flame', label: 'Cảm biến lửa', value: (flameLabel === 'Chưa có dữ liệu' ? '' : historical) + this.ui.text(flameLabel), tone: 'flame',
        alert: this.telemetryLive && (data?.flameDetected === true || data?.flameConfirmed === true),
        detail: stale + (flameLabel === 'Chưa có dữ liệu' ? missing : this.ui.text('Theo cảm biến')) }
    ];
  }

  actuatorLabel(value: unknown, equipment?: string): string {
    if (equipment === 'pumpOn' && this.telemetryLive && value === false && this.latest?.pumpLimited === true)
      return this.ui.text(this.latest.pumpLimitReason === 'PUMP_REBOOT_HOLD'
        ? 'Bơm đang khóa sau khi khởi động lại'
        : this.latest.pumpLimitReason === 'PUMP_STORAGE_UNAVAILABLE'
          ? 'Bơm đang khóa vì lỗi lưu trữ' : 'Bơm đã đạt giới hạn vận hành');
    if (typeof value !== 'boolean') return this.ui.text('Chưa xác định');
    const label = this.ui.text(value ? 'Đang bật' : 'Đang tắt');
    return this.telemetryLive ? label : this.ui.text('Lần đo trước') + ' · ' + label;
  }

  readonly equipment = [
    { key: 'fanOn', icon: 'fan', label: 'Quạt thông gió' },
    { key: 'pumpOn', icon: 'pump', label: 'Bơm chữa cháy' },
    { key: 'buzzerOn', icon: 'bell', label: 'Còi cảnh báo' }
  ] as const;

  private urlPage(): Page {
    const section = new URLSearchParams(location.search).get('view') as Page | null;
    if (section === 'appearance' || this.navigation.some(item => item.page === section)) return section!;
    return 'home';
  }

  navigate(page: Page, moveFocus = false): void {
    if (page === this.page) return;
    this.page = page;
    const url = new URL(location.href);
    if (page === 'home') url.searchParams.delete('view');
    else url.searchParams.set('view', page);
    history.pushState(history.state, '', url);
    window.scrollTo({ top: 0 });
    if (moveFocus) requestAnimationFrame(() => document.getElementById('main-heading')?.focus());
  }

  showStatusDetails(): void {
    if (this.dangerVisible) this.navigate('notifications', true);
    else this.navigate('devices', true);
  }

  get unreadNotificationCount(): number {
    return this.notifications.filter(item => !item.read).length;
  }

  get visibleNotifications(): NotificationItem[] {
    const items = this.importantNotificationsOnly
      ? this.notifications.filter(item => item.severity === 'CRITICAL' || item.severity === 'WARNING')
      : this.notifications;
    return items.slice(0, 8);
  }

  get filteredActivities(): ActivityItem[] {
    const term = this.activitySearch.trim().toLocaleLowerCase(this.ui.locale());
    const severityRank: Record<ActivityItem['severity'], number> = { CRITICAL: 4, WARNING: 3, INFO: 2, NORMAL: 1 };
    const items = this.activities.filter(item => {
      const typeMatches = this.activityType === 'ALL' || item.category === this.activityType;
      const severityMatches = this.activitySeverity === 'ALL' || item.severity === this.activitySeverity;
      const translations = [this.ui.text(item.title), this.ui.text(item.message), this.ui.text(item.deviceName)].join(' ');
      const searchMatches = !term || translations.toLocaleLowerCase(this.ui.locale()).includes(term) || `${item.title} ${item.message} ${item.deviceName}`.toLocaleLowerCase('vi').includes(term);
      return typeMatches && severityMatches && searchMatches && (!this.activityDevice || item.deviceCode === this.activityDevice);
    });
    return items.sort((a, b) => {
      if (this.activitySort === 'OLDEST') return new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
      if (this.activitySort === 'SEVERITY') {
        const difference = severityRank[b.severity] - severityRank[a.severity];
        if (difference) return difference;
      }
      return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
    });
  }

  get activityTotalPages(): number {
    return Math.max(1, Math.ceil(this.filteredActivities.length / this.activityPageSize));
  }

  get pagedActivities(): ActivityItem[] {
    const page = Math.min(this.activityPage, this.activityTotalPages);
    return this.filteredActivities.slice((page - 1) * this.activityPageSize, page * this.activityPageSize);
  }

  ngOnInit(): void {
    this.freshnessTimer = setInterval(() => this.currentTime = Date.now(), 1000);
    this.ui.useAccount(localStorage.getItem('username'));
    this.page = this.urlPage();
    window.addEventListener('popstate', this.pageFromLocation);
    this.bindRealtime();
    this.subs.push(this.router.events.subscribe(event => {
      if (event instanceof NavigationEnd) this.page = this.urlPage();
    }));
    void this.push.initializeAfterLogin(false);
    this.realtime.selectDevice(this.selectedDevice);
    this.loadInitial();
    this.realtime.start().catch(() => {
      this.realtimeError = 'Kết nối trực tiếp đang gián đoạn. Hệ thống sẽ tự thử lại.';
    });
  }

  private bindRealtime(): void {
    this.subs.push(this.realtime.presentationConnection$.subscribe(status => this.transport = status));
    this.subs.push(this.push.permissionDenied$.subscribe(denied => this.notificationPermissionDenied = denied));
    this.subs.push(this.push.foregroundNotification$.subscribe(event => this.receiveNotification(event)));
    this.subs.push(this.realtime.connected$.subscribe(() => {
      this.realtimeError = '';
      if (this.devices.length) this.reloadDevice();
      if (this.hasConnected) {
        this.loadActivities();
        for (const request of this.pendingCommands.active()) this.reconcileCommand(request, false);
      }
      this.hasConnected = true;
    }));
    this.subs.push(this.realtime.telemetry$.subscribe(reading => {
      if (reading.deviceId !== this.selectedDevice) return;
      this.appendReading(reading);
      if (this.olderThanCurrent(reading.receivedAt)) return;
      this.updateDeviceConnection('ONLINE', reading.lastSeen ?? reading.receivedAt);
      this.latest = reading;
      this.latestUnavailable = false;
      this.loading = false;
      this.apiError = '';
    }));
    this.subs.push(this.realtime.connection$.subscribe(connection => {
      const status = connection.status ?? (connection.online ? 'ONLINE' : 'OFFLINE');
      this.updateDeviceInList(connection.deviceId, status, connection.lastSeen);
      if (status === 'OFFLINE') this.receiveNotification({
        deviceId: connection.deviceId,
        eventType: 'DEVICE_OFFLINE',
        severity: 'WARNING',
        message: 'Không nhận được dữ liệu mới từ thiết bị giám sát.',
        createdAt: new Date().toISOString()
      });
    }));
    this.subs.push(this.realtime.fire$.subscribe(event => {
      if (event.deviceId === this.selectedDevice && !event.historical) this.fireAlert = event;
    }));
    this.subs.push(this.realtime.alert$.subscribe(event => {
      if (!event.historical) this.receiveNotification(event);
      this.loadActivities();
    }));
    this.subs.push(this.realtime.commandStatus$.subscribe(response => {
      const result = this.pendingCommands.receive(response);
      if (result) this.showCommandResult(result);
    }));
  }

  ngOnDestroy(): void {
    window.removeEventListener('popstate', this.pageFromLocation);
    this.historyRequest?.unsubscribe();
    this.activitiesRequest?.unsubscribe();
    this.latestRequest?.unsubscribe();
    this.subs.forEach(subscription => subscription.unsubscribe());
    this.toastTimers.forEach(timer => clearTimeout(timer));
    this.commandTimers.forEach(timer => clearTimeout(timer));
    clearInterval(this.freshnessTimer);
    void this.realtime.stop();
  }

  loadInitial(): void {
    this.loading = true;
    this.api.devices().subscribe({
      next: response => {
        const devices = response.body ?? [];
        this.devices = devices;
        if (response.headers.get('X-AnTam-Staging') === 'tenancy') {
          const serverTime = Number(response.headers.get('X-AnTam-Server-Time'));
          if (Number.isFinite(serverTime) && serverTime > 0) this.stagingClockOffset = serverTime - Date.now();
          this.api.stagingDevices().subscribe({
            next: directory => this.stagingDirectory = directory,
            error: () => this.stagingDirectory = [],
          });
        }
        if (devices.length && !devices.some(device => device.deviceCode === this.selectedDevice))
          this.selectedDevice = devices[0].deviceCode;
        if (devices.length) {
          this.realtime.selectDevice(this.selectedDevice);
          this.reloadDevice();
        }
        else {
          this.loading = false;
          this.apiError = 'Chưa có thiết bị giám sát. Dữ liệu sẽ xuất hiện khi thiết bị kết nối.';
        }
      },
      error: () => {
        this.loading = false;
        this.apiError = 'Không thể tải thông tin thiết bị giám sát.';
      }
    });
    this.loadActivities();
    this.loadAlerts();
  }

  onDeviceChange(): void {
    this.realtime.selectDevice(this.selectedDevice);
    this.fireAlert = null;
    this.lastCommand = null;
    this.latest = null;
    this.liveReadings = [];
    this.historyRows = [];
    this.overviewRows = [];
    this.historyPage = 1;
    this.historyAnchor = Date.now();
    this.readings = [];
    this.overviewReadings = [];
    this.updateChartEvents();
    this.reloadDevice();
  }

  selectStagingDevice(code: string): void {
    if (code === this.selectedDevice || !this.stagingDirectory.some(device => device.code === code)) return;
    this.selectedDevice = code;
    this.onDeviceChange();
  }

  reloadDevice(): void {
    if (!this.selectedDevice) return;
    this.loading = true;
    this.apiError = '';
    this.latestRequest?.unsubscribe();
    this.latestRequest = this.api.latest(this.selectedDevice).subscribe({
      next: response => {
        if (!this.latest || !this.olderThanCurrent(response.reading?.receivedAt)) {
          this.mergeDevice(response.device);
          this.latest = response.reading
            ? { ...response.reading, status: response.device.status, lastSeen: response.device.lastSeen }
            : null;
          this.latestUnavailable = false;
        }
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        this.latestUnavailable = true;
        this.apiError = 'Không thể tải dữ liệu mới nhất. Dữ liệu đang hiển thị có thể đã cũ.';
      }
    });
    this.reloadHistory();
  }

  private olderThanCurrent(receivedAt: string | undefined): boolean {
    const current = Date.parse(this.latest?.receivedAt ?? '');
    const next = Date.parse(receivedAt ?? '');
    return Number.isFinite(current) && (!Number.isFinite(next) || next < current);
  }

  selectRange(range: HistoryRange): void {
    if (this.historyRange === range) return;
    this.historyRange = range;
    this.historyPage = 1;
    this.historyAnchor = Date.now();
    this.historyRows = [];
    this.historyTotal = 0;
    this.updateChartRows();
    this.reloadHistory();
  }

  get historyPages(): number {
    return Math.max(1, Math.ceil(this.historyTotal / this.historyPageSize));
  }

  selectHistoryPage(page: number): void {
    if (page < 1 || page > this.historyPages || page === this.historyPage) return;
    this.historyPage = page;
    this.historyRows = [];
    this.updateChartRows();
    this.reloadHistory();
  }

  reloadHistory(): void {
    this.historyRequest?.unsubscribe();
    if (!this.device) return;
    this.historyLoading = true;
    this.historyError = false;
    const hours = historyHours[this.historyRange];
    const options = hours ? {
      from: new Date(this.historyAnchor - hours * HOUR_MS).toISOString(),
      to: new Date(this.historyAnchor).toISOString(),
      page: this.historyPage
    } : undefined;
    this.historyRequest = this.api.readings(this.selectedDevice, options ? this.historyPageSize : 100, options).subscribe({
      next: response => {
        this.historyRows = response.items ?? [];
        if (this.historyPage === 1 && this.historyRows.length) this.overviewRows = this.historyRows.slice(0, 100);
        this.historyTotal = response.total ?? this.historyRows.length;
        this.historyLoading = false;
        this.updateChartRows();
      },
      error: () => {
        this.historyLoading = false;
        this.historyError = true;
      }
    });
  }

  private updateChartRows(): void {
    const hours = historyHours[this.historyRange];
    const cutoff = this.historyAnchor - hours * HOUR_MS;
    const live = this.historyPage === 1 ? this.liveReadings : [];
    this.overviewReadings = mergeReadings(this.overviewRows, this.liveReadings).slice(-100);
    const rows = mergeReadings(this.historyRows, live);
    this.readings = hours ? rows.filter(row => Date.parse(row.receivedAt) >= cutoff) : this.overviewReadings;
  }

  loadAlerts(): void {
    this.api.alerts().subscribe({
      next: alerts => {
        this.alerts = alerts;
        this.notifications = alerts.map(alert => {
          const item = this.mapAlertToNotification(alert);
          return { ...item, read: this.readNotificationIds.has(item.id) || Boolean(alert.isAcknowledged) };
        });
      },
      error: () => this.apiError ||= 'Không thể tải danh sách cảnh báo.'
    });
  }

  loadActivities(): void {
    this.activitiesRequest?.unsubscribe();
    this.activitiesRequest = this.api.events().subscribe({
      next: events => {
        const commands = this.activities.filter(item => item.category === 'CONTROL');
        this.activities = [...commands, ...events.map(event => this.mapEventToActivity(event))];
        this.updateChartEvents();
        this.updateRecentActivities();
        this.activityPage = Math.min(this.activityPage, this.activityTotalPages);
      },
      error: () => this.apiError ||= 'Không thể tải lịch sử hoạt động.'
    });
  }

  private updateRecentActivities(): void {
    this.recentActivities = [...this.activities].sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt)).slice(0, 3);
  }

  private updateChartEvents(): void {
    this.chartEvents = this.activities.filter(item => item.deviceCode === this.selectedDevice && item.category === 'ALERT');
  }

  private mergeDevice(updated: any): void {
    if (!updated) return;
    const index = this.devices.findIndex(device => device.deviceCode === updated.deviceCode);
    if (index >= 0) this.devices[index] = { ...this.devices[index], ...updated };
    else this.devices.push(updated);
  }

  private updateDeviceConnection(status: string, lastSeen?: string): void {
    this.updateDeviceInList(this.selectedDevice, status, lastSeen);
  }

  private updateDeviceInList(deviceId: string, status: string, lastSeen?: string): void {
    const index = this.devices.findIndex(device => device.deviceCode === deviceId);
    if (index >= 0)
      this.devices[index] = { ...this.devices[index], status, lastSeen: lastSeen ?? this.devices[index].lastSeen };
    else
      this.devices.push({ deviceCode: deviceId, name: '', status, lastSeen: lastSeen ?? null });
  }

  friendlyDeviceName(device: any): string {
    return 'Thiết bị giám sát';
  }

  private mapEventToActivity(event: any): ActivityItem {
    const severity = this.normalizeSeverity(event.severity);
    return {
      id: `event-${event.id ?? `${event.eventType}-${event.createdAt}`}`,
      category: severity === 'CRITICAL' || severity === 'WARNING' ? 'ALERT' : 'SYSTEM',
      severity,
      title: this.eventTitle(event.eventType),
      message: this.friendlyMessage(event.message, event.eventType),
      createdAt: event.occurredAt ?? event.createdAt ?? new Date().toISOString(),
      deviceName: this.friendlyDeviceName(event.device ?? { deviceCode: event.deviceId }),
      deviceCode: event.device?.deviceCode ?? (typeof event.deviceId === 'string' ? event.deviceId : undefined)
    };
  }

  private mapAlertToNotification(alert: any): NotificationItem {
    const activity = this.mapEventToActivity({
      ...alert,
      eventType: alert.type ?? alert.eventType,
      deviceId: alert.deviceId ?? alert.device?.deviceCode
    });
    return { ...activity, id: `alert-${alert.id ?? activity.id}`, category: 'ALERT', read: false };
  }

  private receiveNotification(event: any): void {
    const eventId = String(event.eventId ?? event.id ?? '');
    if (eventId && this.recentEventIds.has(eventId)) return;
    if (eventId) {
      this.recentEventIds.add(eventId);
      if (this.recentEventIds.size > 100) this.recentEventIds.delete(this.recentEventIds.values().next().value!);
    }
    const notification = this.mapAlertToNotification({
      ...event,
      id: eventId || `${Date.now()}-${event.eventType}`,
      message: event.message ?? event.body
    });
    this.notifications = [notification, ...this.notifications.filter(item => item.id !== notification.id)];
    this.showToast(notification.title, notification.message, notification.severity);
  }

  private addCommandActivity(response: any): void {
    const acknowledged = response.status === 'ACKNOWLEDGED' || response.status === 'APPLIED';
    const item: ActivityItem = {
      id: `command-${response.commandId ?? Date.now()}`,
      category: 'CONTROL',
      severity: acknowledged ? 'INFO' : 'WARNING',
      title: this.commandLabel(response.command),
      message: response.reason || this.commandStatusLabel(response.status),
      createdAt: new Date().toISOString(),
      deviceName: this.selectedDeviceName
    };
    this.activities = [item, ...this.activities.filter(activity => activity.id !== item.id)];
    this.updateRecentActivities();
  }

  appendReading(reading: Reading): void {
    this.liveReadings = mergeReadings(this.liveReadings, [reading]);
    this.updateChartRows();
  }

  markNotificationRead(item: NotificationItem): void {
    item.read = true;
    this.readNotificationIds.add(item.id);
    this.persistReadNotifications();
  }

  markAllNotificationsRead(): void {
    this.notifications.forEach(item => {
      item.read = true;
      this.readNotificationIds.add(item.id);
    });
    this.persistReadNotifications();
  }

  openNotification(item: NotificationItem): void {
    this.markNotificationRead(item);
    this.activityType = 'ALERT';
    this.activitySearch = item.title;
    this.activityPage = 1;
    this.navigate('history', true);
  }

  private persistReadNotifications(): void {
    localStorage.setItem('iot-fire-read-notifications', JSON.stringify([...this.readNotificationIds].slice(-500)));
  }

  showToast(title: string, message: ToastMessage, severity: Exclude<ActivitySeverity, 'ALL'>): void {
    const toast: ToastItem = { id: ++this.toastSequence, title, message, severity };
    this.toasts = [...this.toasts.slice(-2), toast];
    this.toastTimers.set(toast.id, setTimeout(() => this.dismissToast(toast.id), severity === 'CRITICAL' ? 9000 : 5500));
  }

  toastMessage(message: ToastMessage): string {
    return typeof message === 'string' ? this.commandFeedback(message)
      : this.ui.text(this.commandLabel(message.command)) + ' · ' + this.ui.text(this.commandStatusLabel(message.status));
  }

  commandFeedback(reason: string): string {
    return this.ui.text(commandReasonLabel(reason));
  }

  dismissToast(id: number): void {
    clearTimeout(this.toastTimers.get(id));
    this.toastTimers.delete(id);
    this.toasts = this.toasts.filter(toast => toast.id !== id);
  }

  setActivityType(type: ActivityType): void {
    this.activityType = type;
    this.activityPage = 1;
  }

  activityFiltersChanged(): void {
    this.activityPage = 1;
  }

  previousActivityPage(): void {
    this.activityPage = Math.max(1, this.activityPage - 1);
  }

  nextActivityPage(): void {
    this.activityPage = Math.min(this.activityTotalPages, this.activityPage + 1);
  }

  toggleActivity(item: ActivityItem): void {
    item.expanded = !item.expanded;
  }

  send(command: string): void {
    const buzzerBlockReason = this.buzzerBlockReason(command);
    if (buzzerBlockReason) {
      this.lastCommand = { command, status: 'BLOCKED', reason: buzzerBlockReason };
      this.showToast('Không thể thực hiện', buzzerBlockReason, 'WARNING');
      return;
    }
    this.beginCommand(command, device => this.api.command(device, command));
  }

  setMode(mode: 'AUTO' | 'MANUAL'): void {
    const command = mode === 'AUTO' ? 'SET_AUTO_MODE' : 'SET_MANUAL_MODE';
    this.beginCommand(command, device => this.api.setMode(device, mode));
  }

  resetAlarm(): void {
    if (this.stagingDirectory.length && this.role !== 'ADMIN') return;
    if (!window.confirm(this.ui.text('Bạn đã kiểm tra hiện trường và muốn đặt lại cảnh báo?'))) return;
    const command = 'RESET_ALARM';
    this.beginCommand(command, device => this.api.resetAlarm(device));
  }

  private beginCommand(command: string, submit: (device: string) => Observable<{ commandId?: string; status?: string }>): void {
    if (!this.isOnline) {
      this.lastCommand = { command, status: 'BLOCKED', reason: 'Thiết bị giám sát đang mất kết nối' };
      this.showToast('Không thể điều khiển', 'Thiết bị giám sát đang mất kết nối.', 'WARNING');
      return;
    }
    const request = this.pendingCommands.track(this.selectedDevice, command);
    if (!request) return;
    this.lastCommand = { command, status: 'SENDING' };
    this.commandTimers.set(request, setTimeout(() => this.reconcileCommand(request, true), COMMAND_WAIT_MS));
    this.subs.push(submit(request.deviceId).pipe(timeout(COMMAND_WAIT_MS)).subscribe({
      next: response => {
        if (!this.pendingCommands.isCurrent(request)) return;
        const early = response.commandId ? this.pendingCommands.accept(request, response.commandId) : undefined;
        if (early) this.showCommandResult(early);
        else if (this.selectedDevice === request.deviceId)
          this.lastCommand = { command, status: response.status ?? 'SENT' };
      },
      error: error => {
        if (error?.name === 'TimeoutError') return;
        if (!this.pendingCommands.forget(request)) return;
        this.clearCommandTimer(request);
        if (request.deviceId !== this.selectedDevice) return;
        const reason = error?.error?.message ?? error?.error?.code ?? 'Không thể gửi yêu cầu điều khiển';
        this.lastCommand = { command, status: error?.status === 409 ? 'REJECTED' : 'FAILED', reason };
        this.showToast('Thao tác không thành công', reason, 'WARNING');
      }
    }));
  }

  private reconcileCommand(request: CommandRequest, expired: boolean): void {
    if (!this.pendingCommands.isCurrent(request)) return;
    const onMissing = () => {
      if (!expired || !this.pendingCommands.forget(request)) return;
      this.clearCommandTimer(request);
      if (this.selectedDevice === request.deviceId)
        this.lastCommand = { command: request.command, status: 'TIMEOUT', reason: 'Chưa xác định kết quả từ thiết bị' };
    };
    if (!request.commandId) {
      onMissing();
      return;
    }
    this.subs.push(this.api.commandStatus(request.deviceId, request.commandId).pipe(timeout(1500)).subscribe({
      next: response => {
        const result = this.pendingCommands.receive(response);
        if (result) this.showCommandResult(result);
        else onMissing();
      },
      error: onMissing
    }));
  }

  private clearCommandTimer(request: CommandRequest): void {
    clearTimeout(this.commandTimers.get(request));
    this.commandTimers.delete(request);
  }

  private showCommandResult(result: CommandResult): void {
    for (const request of this.commandTimers.keys()) {
      if (request.deviceId === result.deviceId && request.commandId === result.commandId) {
        this.clearCommandTimer(request);
        break;
      }
    }
    if (result.deviceId !== this.selectedDevice) return;
    this.lastCommand = result;
    this.addCommandActivity(result);
    const success = result.status === 'APPLIED' || result.status === 'ACKNOWLEDGED';
    this.showToast(this.commandStatusLabel(result.status), result, success ? 'INFO' : 'WARNING');
  }

  fanOnDisabled(): boolean {
    return this.controlsDisabled || ['FIRE', 'SUPPRESSING', 'HIGH_RISK', 'WARNING', 'POST_FIRE'].includes(this.currentState);
  }

  pumpOnDisabled(): boolean {
    return this.controlsDisabled || this.currentState !== 'NORMAL' || this.latest?.pumpLimited === true;
  }

  pumpOffDisabled(): boolean {
    return this.controlsDisabled || ['FIRE', 'SUPPRESSING'].includes(this.currentState);
  }

  buzzerOnDisabled(): boolean {
    return this.controlsDisabled || this.currentMode !== 'MANUAL' || this.currentState === 'POST_FIRE';
  }

  buzzerOffDisabled(): boolean {
    return this.controlsDisabled ||
      this.currentMode !== 'MANUAL' ||
      ['HIGH_RISK', 'FIRE', 'SUPPRESSING', 'POST_FIRE'].includes(this.currentState);
  }

  buzzerTooltip(command: 'BUZZER_ON' | 'BUZZER_OFF'): string {
    if (!this.isOnline) return 'Không thể điều khiển khi thiết bị offline';
    if (this.currentMode !== 'MANUAL') return 'Chuyển sang Thủ công để điều khiển còi';
    if (command === 'BUZZER_OFF') {
      if (this.currentState === 'HIGH_RISK')
        return 'Không thể tắt còi khi hệ thống đang ở mức nguy cơ cao';
      if (this.currentState === 'FIRE') return 'Không thể tắt còi khi đã xác nhận cháy';
      if (this.currentState === 'SUPPRESSING') return 'Không thể tắt còi trong quá trình xử lý cháy';
      if (this.currentState === 'POST_FIRE') return 'Cần đặt lại cảnh báo sau khi kiểm tra an toàn';
    }
    return '';
  }

  private buzzerBlockReason(command: string): string {
    if (command !== 'BUZZER_ON' && command !== 'BUZZER_OFF') return '';
    if (this.currentMode !== 'MANUAL') return 'Chuyển sang Thủ công để điều khiển còi';
    return command === 'BUZZER_OFF' ? this.buzzerTooltip('BUZZER_OFF') : '';
  }

  commandTone(status: string): string {
    if (status === 'APPLIED' || status === 'ACKNOWLEDGED') return 'command-success';
    if (['REJECTED', 'FAILED', 'TIMEOUT', 'BLOCKED'].includes(status)) return 'command-error';
    return 'command-pending';
  }

  commandLabel(command: string): string {
    const labels: Record<string, string> = {
      FAN_ON: 'Bật quạt thông gió', FAN_OFF: 'Tắt quạt thông gió',
      PUMP_ON: 'Bật bơm chữa cháy', PUMP_OFF: 'Tắt bơm chữa cháy',
      BUZZER_ON: 'Bật còi cảnh báo', BUZZER_OFF: 'Tắt còi cảnh báo',
      SET_AUTO_MODE: 'Chuyển sang Tự động', SET_MANUAL_MODE: 'Chuyển sang Thủ công',
      RESET_ALARM: 'Đặt lại cảnh báo'
    };
    return labels[command] ?? 'Thao tác điều khiển';
  }

  commandStatusLabel(status: string): string {
    const labels: Record<string, string> = {
      APPLIED: 'Firmware đã áp dụng', ACKNOWLEDGED: 'Thiết bị đã tiếp nhận', REJECTED: 'Bị từ chối', FAILED: 'Không thành công',
      TIMEOUT: 'Quá thời gian', SENT: 'Đã gửi', SENDING: 'Đang gửi', BLOCKED: 'Không được phép'
    };
    return labels[status] ?? status;
  }

  severityTone(severity: string): string {
    const value = this.normalizeSeverity(severity);
    if (value === 'CRITICAL') return 'severity-critical';
    if (value === 'WARNING') return 'severity-warning';
    if (value === 'NORMAL') return 'severity-normal';
    return 'severity-info';
  }

  severityLabel(severity: string): string {
    const value = this.normalizeSeverity(severity);
    return { CRITICAL: 'Nguy hiểm', WARNING: 'Cảnh báo', INFO: 'Thông báo', NORMAL: 'Bình thường' }[value];
  }

  categoryLabel(category: ActivityItem['category']): string {
    return { ALERT: 'Cảnh báo', SYSTEM: 'Hệ thống', CONTROL: 'Điều khiển' }[category];
  }

  private normalizeSeverity(severity: string): ActivityItem['severity'] {
    const value = (severity || 'INFO').toUpperCase();
    if (value === 'CRITICAL' || value === 'HIGH') return 'CRITICAL';
    if (value === 'WARNING') return 'WARNING';
    if (value === 'NORMAL' || value === 'LOW') return 'NORMAL';
    return 'INFO';
  }

  private eventTitle(type: string): string {
    const titles: Record<string, string> = {
      FIRE_DETECTED: 'Phát hiện nguy cơ cháy', HIGH_RISK: 'Nguy cơ cháy tăng cao',
      FIRE_SUPPRESSING: 'Đang kích hoạt xử lý cháy', FIRE_CLEARED: 'Tình trạng cháy đã giảm',
      SMOKE_WARNING: 'Phát hiện khói hoặc khí bất thường', HIGH_TEMPERATURE: 'Nhiệt độ tăng cao',
      DEVICE_OFFLINE: 'Mất kết nối thiết bị giám sát', PUMP_RUNTIME_LIMIT: 'Bơm đã đạt giới hạn vận hành',
      WARNING: 'Có dấu hiệu bất thường', FIRE: 'CẢNH BÁO CHÁY', SUPPRESSING: 'Đang xử lý sự cố',
      POST_FIRE: 'Ngọn lửa đã được dập', DEVICE_ONLINE: 'Đã kết nối lại'
    };
    return titles[type] ?? 'Cập nhật từ hệ thống';
  }

  private friendlyMessage(message: string, type: string): string {
    const messages: Record<string, string> = {
      FIRE_DETECTED: 'Hệ thống đã xác nhận dấu hiệu cháy và chuyển sang chế độ an toàn.',
      HIGH_RISK: 'Nhiệt độ và khói đang ở mức nguy hiểm, cần kiểm tra ngay.',
      FIRE_SUPPRESSING: 'Thiết bị báo trạng thái xử lý sự cố.',
      FIRE_CLEARED: 'Không còn phát hiện lửa, hệ thống đang chờ kiểm tra và đặt lại.',
      SMOKE_WARNING: 'Mức khói hoặc khí cao hơn bình thường.',
      HIGH_TEMPERATURE: 'Nhiệt độ đã vượt ngưỡng làm mát.',
      DEVICE_OFFLINE: 'Không nhận được dữ liệu mới trong khoảng thời gian cho phép.',
      WARNING: 'Hệ thống phát hiện khói hoặc khí bất thường.',
      FIRE: 'Hệ thống đã phát hiện cháy.',
      SUPPRESSING: 'Hệ thống đang thực hiện xử lý cháy.',
      POST_FIRE: 'Hệ thống đang chờ kiểm tra và xác nhận an toàn.',
      DEVICE_ONLINE: 'Thiết bị giám sát đã hoạt động trở lại.'
    };
    return messages[type] ?? message ?? 'Hệ thống vừa ghi nhận một thay đổi.';
  }

  trackByActivity(_: number, item: ActivityItem): string {
    return item.id;
  }

  formatEventType(type: string): string {
    return (type || 'EVENT').replaceAll('_', ' ');
  }

  async logout(): Promise<void> {
    await this.push.unregister();
    await this.realtime.stop();
    this.auth.logout();
    this.ui.useAccount(null);
    await this.router.navigateByUrl('/login');
  }
}
