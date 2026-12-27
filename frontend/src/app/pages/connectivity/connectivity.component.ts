import { Component, OnDestroy, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { Capacitor, registerPlugin } from '@capacitor/core';
import { Appearance } from '../../presentation/appearance';
import { AuthService } from '../../core/auth.service';

type Device = { id: string; name: string };
type Network = { ssid: string; rssi: number; secured: boolean };
type Profile = { ssid: string; priority: number; recent: boolean; lastSuccessUtc: number };
type ConnectivityStatus = { wifi: boolean; mqtt: boolean; phase: string; profiles: number; networks: number };
type Operation = 'state' | 'profile' | 'result' | 'scan' | 'connect' | 'priority' | 'forget' | 'close';
type Request = { op: Operation; index?: number; ssid?: string; password?: string; remember?: boolean; priority?: number };

const bridge = registerPlugin<{
  scan(): Promise<{ devices: Device[] }>;
  open(options: { id: string }): Promise<void>;
  connect(options: { proof: string }): Promise<void>;
  request(options: { request: Request }): Promise<object>;
  disconnect(): Promise<void>;
}>('AnTamConnectivity');

@Component({
  standalone: true,
  imports: [FormsModule, RouterLink],
  templateUrl: './connectivity.component.html',
  styleUrl: './connectivity.component.css',
  host: { '(document:visibilitychange)': 'onVisibilityChange()' }
})
export class ConnectivityComponent implements OnDestroy {
  readonly appearance = inject(Appearance);
  readonly back = inject(AuthService).isLoggedIn() ? '/' : '/login';
  readonly native = Capacitor.getPlatform() === 'android' && Capacitor.isPluginAvailable('AnTamConnectivity');
  devices: Device[] = [];
  networks: Network[] = [];
  profiles: Profile[] = [];
  selected = '';
  proof = '';
  ssid = '';
  password = '';
  keep = true;
  connected = false;
  setupReady = false;
  busy = false;
  note = '';
  status?: ConnectivityStatus;
  private closed = false;
  private expires?: ReturnType<typeof setTimeout>;

  t(vi: string, en: string) { return this.appearance.language() === 'vi' ? vi : en; }

  scanDevices() {
    void this.run(async () => {
      this.devices = (await bridge.scan()).devices;
      this.selected = this.devices.length === 1 ? this.devices[0].id : '';
      if (!this.devices.length) {
        this.note = this.t('Chưa tìm thấy thiết bị. Kiểm tra chế độ BLE trên ESP32.', 'No device found. Check BLE setup mode on the ESP32.');
      }
    });
  }

  connect() {
    void this.run(async () => {
      const request = bridge.connect({ proof: this.proof });
      this.proof = '';
      await request;
      try {
        await this.refresh();
        this.connected = true;
      } catch (error) {
        await bridge.disconnect().catch(() => undefined);
        throw error;
      }
    });
  }

  openSetup() {
    void this.run(async () => {
      await bridge.open({ id: this.selected });
      this.setupReady = true;
    });
  }

  scanNetworks() {
    void this.run(async () => {
      await this.send({ op: 'scan' });
      const state = await this.waitFor('scan_ready', 'failed');
      this.networks = [];
      for (let index = 0; index < state.networks; ++index) {
        this.networks.push(await this.send<Network>({ op: 'result', index }));
      }
      this.note = this.describe(state.phase);
    });
  }

  save() {
    void this.run(async () => {
      await this.send({ op: 'connect', ssid: this.ssid, password: this.password, remember: this.keep });
      this.password = '';
      this.note = this.t('Đang thử kết nối…', 'Testing the connection…');
      const state = await this.waitFor('connected', 'temporary', 'failed', 'storage', 'full');
      this.note = this.describe(state.phase);
      if (state.phase === 'connected' || state.phase === 'temporary') await this.disconnect(false);
    });
  }

  changeProfile(index: number, op: 'priority' | 'forget', rawPriority?: string) {
    if (op === 'forget' && !window.confirm(this.t('Xóa mạng này khỏi ESP32?', 'Forget this network on the ESP32?'))) return;
    void this.run(async () => {
      const priority = rawPriority === undefined ? undefined : Number(rawPriority);
      await this.send({ op, index, priority });
      const state = await this.waitFor('updated', 'storage', 'invalid');
      this.note = this.describe(state.phase);
      await this.refresh();
    });
  }

  async disconnect(endSession = true) {
    try {
      if (endSession && this.connected) await this.send({ op: 'close' });
    } catch { /* An expired radio session already stopped accepting updates. */ }
    await bridge.disconnect().catch(() => undefined);
    this.connected = false;
    this.setupReady = false;
    this.profiles = [];
    this.networks = [];
    this.status = undefined;
    clearTimeout(this.expires);
    this.password = '';
    this.proof = '';
  }

  ngOnDestroy() {
    this.closed = true;
    clearTimeout(this.expires);
    if (this.native) void this.disconnect(false);
  }

  onVisibilityChange() {
    if (document.hidden && (this.connected || this.setupReady)) void this.disconnect(false);
  }

  readStatus() { void this.run(() => this.refresh()); }

  private showStatus(value: ConnectivityStatus) {
    this.status = value;
    clearTimeout(this.expires);
    this.expires = setTimeout(() => this.status = undefined, 12000);
  }

  private async refresh() {
    const state = await this.send<ConnectivityStatus>({ op: 'state' });
    this.showStatus(state);
    const profiles: Profile[] = [];
    for (let index = 0; index < state.profiles; ++index) profiles.push(await this.send<Profile>({ op: 'profile', index }));
    this.profiles = profiles;
  }

  private async send<T = object>(request: Request): Promise<T> {
    if (this.closed) throw new Error('connection');
    return await bridge.request({ request }) as T;
  }

  private async waitFor(...phases: string[]) {
    for (let attempt = 0; attempt < 28; ++attempt) {
      await new Promise(resolve => setTimeout(resolve, 650));
      const state = await this.send<ConnectivityStatus>({ op: 'state' });
      this.showStatus(state);
      if (phases.includes(state.phase)) return state;
    }
    throw new Error('timeout');
  }

  private async run(work: () => Promise<void>) {
    if (this.closed || this.busy) return;
    this.busy = true;
    this.note = '';
    try { await work(); }
    catch (failure) {
      const code = (failure as { code?: string; message?: string })?.code ??
        (failure as { message?: string })?.message ?? 'connection';
      if (['connection', 'timeout', 'background', 'permission', 'denied', 'proof', 'setup_unavailable'].includes(code)) {
        await this.disconnect(false);
      }
      this.note = this.describe(code);
    } finally { this.busy = false; this.password = ''; this.proof = ''; }
  }

  private describe(code: string) {
    switch (code) {
      case 'disabled': return this.t('Hãy bật Bluetooth rồi quét lại.', 'Enable Bluetooth and scan again.');
      case 'permission': return this.t('Hãy cho phép quét thiết bị gần đó trong cài đặt Android.', 'Allow nearby device access in Android settings.');
      case 'unsupported': return this.t('Điện thoại không có BLE. Dùng SoftAP.', 'This device has no BLE. Use SoftAP.');
      case 'setup_unavailable': return this.t('ESP32 chưa thể mở phiên. Nếu vừa hết hạn, đợi hai phút rồi thử lại.',
        'The ESP32 cannot open setup now. If a session just expired, wait two minutes and retry.');
      case 'proof':
      case 'denied': return this.t('Xác minh lại đúng thiết bị và mã trên OLED.', 'Verify the device and the code shown on its OLED.');
      case 'failed': return this.t('ESP32 chưa kết nối được. Kiểm tra mạng và mật khẩu.', 'The ESP32 could not connect. Check the network and password.');
      case 'storage': return this.t('Không lưu được cấu hình. ESP32 sẽ thử mạng đã lưu.', 'Could not save the profile. The ESP32 will try saved networks.');
      case 'full': return this.t('Đã lưu đủ 5 mạng. Xóa một mạng rồi thử lại.', 'All five slots are in use. Forget one network and retry.');
      case 'invalid': return this.t('Kiểm tra tên mạng, mật khẩu hoặc lựa chọn.', 'Check the network name, password or selection.');
      case 'busy': return this.t('ESP32 đang xử lý. Thử lại sau.', 'The ESP32 is busy. Try again.');
      case 'updated': return this.t('Đã cập nhật mạng đã lưu.', 'Saved network updated.');
      case 'connected': return this.t('ESP32 đã kết nối Wi-Fi và lưu hồ sơ.', 'The ESP32 connected to Wi-Fi and saved the profile.');
      case 'temporary': return this.t('ESP32 đã kết nối Wi-Fi tạm thời.', 'The ESP32 connected to Wi-Fi for this session.');
      case 'scan_ready': return this.t('Đã quét các mạng Wi-Fi gần ESP32.', 'Scanned Wi-Fi networks near the ESP32.');
      default: return this.t('Phiên BLE đã gián đoạn. Mở lại chế độ cấu hình trên ESP32 và quét lại.',
        'BLE setup was interrupted. Open setup mode again on the ESP32 and rescan.');
    }
  }
}
