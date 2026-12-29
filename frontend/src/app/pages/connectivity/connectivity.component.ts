import { Component, OnDestroy, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { Capacitor, PluginListenerHandle, registerPlugin } from '@capacitor/core';
import { Appearance } from '../../presentation/appearance';
import { AuthService } from '../../core/auth.service';

type Device = { id: string; name: string };
type Network = { ssid: string; rssi: number; secured: boolean };
type Profile = { ssid: string; priority: number; recent: boolean; lastSuccessUtc: number };
type ConnectivityStatus = {
  wifi: boolean; mqtt: boolean; phase: string; profiles: number; networks: number;
  activeSsid?: string; build?: string; scanId?: number;
};
type Operation = 'state' | 'profile' | 'result' | 'scan' | 'connect' | 'priority' | 'forget' | 'close';
type Request = { op: Operation; index?: number; ssid?: string; password?: string; remember?: boolean; priority?: number };
type Work = 'discover' | 'open' | 'verify' | 'scan' | 'save' | 'refresh' | 'update' | 'close';
type Notice = { text: string; tone: 'info' | 'error' | 'success' };

const bridge = registerPlugin<{
  scan(): Promise<{ devices: Device[] }>;
  open(options: { id: string }): Promise<void>;
  connect(options: { proof: string }): Promise<void>;
  request(options: { request: Request }): Promise<object>;
  disconnect(): Promise<void>;
  addListener(eventName: 'sessionEnded', listener: () => void): Promise<PluginListenerHandle>;
}>('AnTamConnectivity');
const bytes = (value: string) => new TextEncoder().encode(value).length;

@Component({
  standalone: true,
  imports: [FormsModule, RouterLink],
  templateUrl: './connectivity.component.html',
  styleUrl: './connectivity.component.css',
  host: { '[class.android-insets]': 'android', '(document:visibilitychange)': 'onVisibilityChange()' }
})
export class ConnectivityComponent implements OnDestroy {
  readonly appearance = inject(Appearance);
  readonly back = inject(AuthService).isLoggedIn() ? '/' : '/login';
  readonly android = Capacitor.getPlatform() === 'android';
  readonly native = this.android && Capacitor.isPluginAvailable('AnTamConnectivity');
  devices: Device[] = [];
  networks: Network[] = [];
  profiles: Profile[] = [];
  selected = '';
  proof = '';
  ssid = '';
  password = '';
  keep = true;
  revealPassword = false;
  connected = false;
  setupReady = false;
  operation?: Work;
  notice?: Notice;
  status?: ConnectivityStatus;
  scanState: 'idle' | 'empty' | 'failed' | 'ready' = 'idle';
  private closed = false;
  private session = 0;
  private listener?: PluginListenerHandle;

  constructor() {
    if (this.native) void bridge.addListener('sessionEnded', () => this.onSessionEnded()).then(handle => {
      if (this.closed) void handle.remove();
      else this.listener = handle;
    }).catch(() => undefined);
  }

  t(vi: string, en: string) { return this.appearance.language() === 'vi' ? vi : en; }
  get busy() { return this.operation !== undefined; }
  get deviceName() { return this.devices.find(device => device.id === this.selected)?.name; }
  get normalizedProof() { return this.proof.replace(/[\s-]/g, '').toLowerCase(); }
  get proofValid() { return /^[0-9a-f]{24}$/.test(this.normalizedProof); }
  get ssidValid() { return bytes(this.ssid) > 0 && bytes(this.ssid) <= 32 && !/[\u0000-\u001f\u007f]/u.test(this.ssid); }
  get passwordValid() {
    const size = bytes(this.password);
    return size === 0 || (size >= 8 && size <= 63 && !/[\u0000-\u001f\u007f]/u.test(this.password)) ||
      /^[0-9a-f]{64}$/i.test(this.password);
  }
  isSaved(ssid: string) { return this.profiles.some(profile => profile.ssid === ssid); }
  get highestPriority() { return Math.max(...this.profiles.map(profile => profile.priority)); }

  progress(): string {
    switch (this.operation) {
      case 'discover': return this.t('Đang tìm An Tâm gần đây…', 'Finding nearby An Tâm devices…');
      case 'open': return this.t('Đang mở phiên Bluetooth…', 'Opening the Bluetooth session…');
      case 'verify': return this.t('Đang xác thực mã OLED…', 'Verifying the OLED code…');
      case 'scan': return this.t('ESP32 đang quét Wi-Fi…', 'The ESP32 is scanning for Wi-Fi…');
      case 'save': return this.t('Đang thử kết nối Wi-Fi…', 'Testing the Wi-Fi connection…');
      case 'close': return this.t('Đang kết thúc phiên…', 'Closing the setup session…');
      default: return this.t('Đang đọc trạng thái thiết bị…', 'Reading device status…');
    }
  }

  scanDevices() {
    void this.run('discover', async () => {
      this.devices = (await bridge.scan()).devices;
      this.selected = this.devices.length === 1 ? this.devices[0].id : '';
      if (!this.devices.length) this.feedback(this.t('Chưa thấy ESP32. Đưa điện thoại lại gần rồi tìm lại.', 'No ESP32 found. Move the phone closer and scan again.'), 'info');
    });
  }

  connect() {
    if (!this.proofValid) return;
    void this.run('verify', async session => {
      const request = bridge.connect({ proof: this.normalizedProof });
      this.proof = '';
      await request;
      if (session !== this.session) return;
      await this.refresh();
      this.connected = true;
      this.feedback(this.t('Đã xác thực. Bạn có thể quét Wi-Fi hoặc nhập tên mạng.', 'Verified. Scan for Wi-Fi or enter a network name.'), 'success');
    });
  }

  openSetup() {
    if (!this.selected) return;
    void this.run('open', async session => {
      await bridge.open({ id: this.selected });
      if (session === this.session) this.setupReady = true;
    });
  }

  scanNetworks() {
    void this.run('scan', async () => {
      this.networks = [];
      this.scanState = 'idle';
      await this.send({ op: 'scan' });
      const state = await this.waitFor('scan_ready', 'failed');
      if (state.phase === 'failed') {
        this.scanState = 'failed';
        this.feedback(this.t('ESP32 không quét được Wi-Fi. Hãy quét lại hoặc nhập tên mạng.', 'The ESP32 could not scan. Retry or enter a network name.'), 'error');
        return;
      }
      const networks: Network[] = [];
      for (let index = 0; index < state.networks; ++index) networks.push(await this.send<Network>({ op: 'result', index }));
      this.networks = networks;
      this.scanState = networks.length ? 'ready' : 'empty';
      if (!networks.length) this.feedback(this.t('Không tìm thấy mạng 2,4 GHz. Bạn vẫn có thể nhập tên mạng.', 'No 2.4 GHz networks found. You can still enter the network name.'), 'info');
    });
  }

  save() {
    if (!this.ssidValid || !this.passwordValid) return;
    void this.run('save', async () => {
      const request = this.send({ op: 'connect', ssid: this.ssid, password: this.password, remember: this.keep });
      this.password = '';
      this.revealPassword = false;
      await request;
      const state = await this.waitFor('connected', 'temporary', 'failed', 'storage', 'full');
      const success = state.phase === 'connected' || state.phase === 'temporary';
      if (!success) { this.feedback(this.describe(state.phase), 'error'); return; }
      const mqtt = state.mqtt ? this.t(' Đã xác nhận MQTT.', ' MQTT is confirmed.')
        : this.t(' Chưa xác nhận lại MQTT.', ' MQTT reconnection is unconfirmed.');
      this.feedback(this.describe(state.phase) + mqtt, 'success');
      await this.disconnect(false);
      this.ssid = '';
    });
  }

  changeProfile(index: number, op: 'priority' | 'forget', rawPriority?: string) {
    if (op === 'forget' && !window.confirm(this.t('Xóa mạng này khỏi ESP32?', 'Forget this network on the ESP32?'))) return;
    void this.run('update', async () => {
      const priority = rawPriority === undefined ? undefined : Number(rawPriority);
      await this.send({ op, index, priority });
      const state = await this.waitFor('updated', 'storage', 'invalid');
      this.feedback(this.describe(state.phase), state.phase === 'updated' ? 'success' : 'error');
      await this.refresh();
    });
  }

  async disconnect(endSession = true) {
    const shouldClose = endSession && this.connected;
    this.resetSession();
    if (shouldClose) {
      try { await bridge.request({ request: { op: 'close' } }); }
      catch { /* The radio session may already have expired. */ }
    }
    await bridge.disconnect().catch(() => undefined);
  }

  endSetup() {
    void this.run('close', async () => {
      await this.disconnect();
      this.feedback(this.t('Đã kết thúc phiên cài đặt.', 'Setup session closed.'), 'info');
    });
  }

  ngOnDestroy() {
    this.closed = true;
    void this.listener?.remove();
    if (this.native) void this.disconnect(false);
  }

  onVisibilityChange() {
    if (document.hidden && (this.connected || this.setupReady)) void this.disconnect(false);
  }

  readStatus() { void this.run('refresh', () => this.refresh()); }

  private resetSession() {
    this.session++;
    this.connected = false;
    this.setupReady = false;
    this.profiles = [];
    this.networks = [];
    this.scanState = 'idle';
    this.status = undefined;
    this.password = '';
    this.proof = '';
    this.revealPassword = false;
  }

  private onSessionEnded() {
    if (this.closed || (!this.connected && !this.setupReady)) return;
    this.resetSession();
    this.feedback(this.t('Phiên Bluetooth đã kết thúc hoặc hết hạn. Hãy mở phiên mới.', 'The Bluetooth session ended or expired. Open a new session.'), 'error');
  }

  private feedback(text: string, tone: Notice['tone']) { this.notice = { text, tone }; }

  private async refresh() {
    this.status = await this.send<ConnectivityStatus>({ op: 'state' });
    const profiles: Profile[] = [];
    for (let index = 0; index < this.status.profiles; ++index) profiles.push(await this.send<Profile>({ op: 'profile', index }));
    this.profiles = profiles;
  }

  private async send<T = object>(request: Request): Promise<T> {
    const session = this.session;
    if (this.closed) throw new Error('connection');
    const value = await bridge.request({ request });
    if (session !== this.session) throw new Error('connection');
    return value as T;
  }

  private async waitFor(...phases: string[]) {
    const session = this.session;
    for (let attempt = 0; attempt < 28; ++attempt) {
      await new Promise(resolve => setTimeout(resolve, 650));
      if (session !== this.session) throw new Error('connection');
      this.status = await this.send<ConnectivityStatus>({ op: 'state' });
      if (phases.includes(this.status.phase)) return this.status;
    }
    throw new Error('timeout');
  }

  private async run(operation: Work, work: (session: number) => Promise<void>) {
    if (this.closed || this.busy) return;
    const session = this.session;
    this.operation = operation;
    this.notice = undefined;
    try { await work(session); }
    catch (failure) {
      if (session !== this.session || this.closed) return;
      const problem = failure as { code?: string; message?: string };
      const code = problem?.code ?? problem?.message ?? 'connection';
      if (['connection', 'timeout', 'background', 'permission', 'denied', 'proof', 'setup_unavailable'].includes(code)) {
        await this.disconnect(false);
      }
      this.feedback(this.describe(code), 'error');
    } finally { this.operation = undefined; }
  }

  private describe(code: string) {
    switch (code) {
      case 'disabled': return this.t('Bật Bluetooth rồi tìm lại thiết bị.', 'Turn on Bluetooth, then scan again.');
      case 'permission': return this.t('Cho phép tìm thiết bị gần đó trong Cài đặt Android.', 'Allow nearby device access in Android settings.');
      case 'unsupported': return this.t('Điện thoại không hỗ trợ BLE. Bạn có thể dùng điểm phát SoftAP.', 'BLE is unavailable. You can use the SoftAP setup.');
      case 'setup_unavailable': return this.t('ESP32 chưa thể mở phiên. Nếu phiên vừa hết hạn, chờ hai phút rồi thử lại.',
        'The ESP32 cannot open setup now. If the last session expired, wait two minutes and try again.');
      case 'proof': case 'denied': return this.t('Mã OLED không được chấp nhận. Mở phiên mới và dùng mã đang hiện trên đúng ESP32.', 'The OLED code was not accepted. Start a new session and use the code on the selected ESP32.');
      case 'failed': return this.t('ESP32 chưa vào được mạng Wi-Fi. Kiểm tra mạng 2,4 GHz và mật khẩu rồi thử lại.', 'The ESP32 could not join Wi-Fi. Check the 2.4 GHz network and password, then retry.');
      case 'storage': return this.t('Không lưu được cấu hình. ESP32 sẽ thử mạng đã lưu.', 'Could not save the profile. The ESP32 will try saved networks.');
      case 'full': return this.t('Đã lưu đủ 5 mạng. Hãy chọn một hồ sơ không còn dùng nếu muốn xóa.', 'All five slots are in use. Only remove a profile you no longer use.');
      case 'invalid': return this.t('ESP32 không chấp nhận cấu hình này. Kiểm tra tên mạng và mật khẩu.', 'The ESP32 rejected the configuration. Check the network name and password.');
      case 'busy': return this.t('ESP32 đang xử lý yêu cầu trước. Thử lại sau.', 'The ESP32 is processing the previous request. Try again shortly.');
      case 'updated': return this.t('Đã cập nhật mạng đã lưu.', 'Saved networks updated.');
      case 'connected': return this.t('ESP32 đã vào Wi-Fi và lưu hồ sơ.', 'The ESP32 joined Wi-Fi and saved the profile.');
      case 'temporary': return this.t('ESP32 đã vào Wi-Fi cho phiên này.', 'The ESP32 joined Wi-Fi for this session.');
      case 'scan_failed': return this.t('Không thể tìm thiết bị Bluetooth. Hãy tìm lại.', 'Bluetooth discovery failed. Scan again.');
      default: return this.t('Phiên Bluetooth đã gián đoạn hoặc hết hạn. Mở phiên mới để tiếp tục.', 'The Bluetooth session was interrupted or expired. Open a new session to continue.');
    }
  }
}
