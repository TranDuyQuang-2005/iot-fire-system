import { PET_WARMTH_C } from './appearance';

export const criticalStates = ['HIGH_RISK', 'FIRE', 'SUPPRESSING'];
export type PetMood = 'off' | 'walk' | 'warm' | 'alert' | 'run' | 'rest';

export function petMood(state: string, live: boolean, temperature: unknown): PetMood {
  if (!live) return 'off';
  if (criticalStates.includes(state)) return 'run';
  if (state === 'WARNING') return 'alert';
  if (state === 'POST_FIRE') return 'rest';
  if (state === 'HOT') return 'warm';
  if (state !== 'NORMAL') return 'off';
  return typeof temperature === 'number' && temperature >= PET_WARMTH_C ? 'warm' : 'walk';
}

export interface Reading {
  id?: number;
  deviceId?: string | number;
  receivedAt: string;
  dhtOk?: boolean;
  dhtQuality?: string;
  uptimeMs?: number;
  temperature?: number | null;
  humidity?: number | null;
  smokeRaw?: number | null;
  temperatureRate?: number | null;
  flameConfirmed?: boolean | null;
  flameDetected?: boolean | null;
}

export function mergeReadings(stored: Reading[], recent: Reading[]): Reading[] {
  const unique = new Map<string, Reading>();
  for (const reading of [...stored, ...recent]) {
    const time = Date.parse(reading.receivedAt);
    if (Number.isFinite(time)) unique.set(time + ':' + (reading.uptimeMs ?? ''), reading);
  }
  return [...unique.values()].sort((a, b) => Date.parse(a.receivedAt) - Date.parse(b.receivedAt)).slice(-500);
}

export const chartMetrics = ['temperature', 'humidity', 'smokeRaw', 'flameConfirmed', 'temperatureRate'] as const;
export type Metric = typeof chartMetrics[number];

export const metrics = {
  temperature: { label: 'Nhiệt độ', unit: '°C', color: '--series-temperature' },
  humidity: { label: 'Độ ẩm', unit: '%', color: '--series-humidity' },
  smokeRaw: { label: 'Khói / khí', unit: 'ADC', color: '--series-smoke' },
  flameConfirmed: { label: 'Cảm biến lửa', unit: '', color: '--series-flame' },
  temperatureRate: { label: 'Xu hướng nhiệt', unit: '°C/s', color: '--series-rate' }
} satisfies Record<Metric, { label: string; unit: string; color: string }>;

export function metricValue(reading: Reading | null | undefined, metric: Metric): number | null {
  if ((reading?.dhtOk === false || (reading?.dhtQuality && reading.dhtQuality !== 'OK')) && (metric === 'temperature' || metric === 'humidity' || metric === 'temperatureRate'))
    return null;
  const value = metric === 'flameConfirmed' && reading?.flameDetected === true && reading.flameConfirmed === false
    ? 1 : reading?.[metric];
  if (typeof value === 'boolean') return value ? 2 : 0;
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

const commandReasons: Readonly<Record<string, string>> = {
  PUMP_MAX_RUNTIME: 'Bơm đã đạt giới hạn vận hành',
  SAFETY_OUTPUT_LOCKED: 'Ngõ ra đang bị khóa an toàn',
  COMMAND_EXPIRED: 'Lệnh đã hết thời gian hiệu lực',
  DEVICE_OFFLINE: 'Thiết bị giám sát đang mất kết nối',
  FAN_ON_NOT_ALLOWED_DURING_SAFETY_STATE: 'Không thể bật quạt khi hệ thống đang cảnh báo hoặc xử lý cháy.',
  PUMP_OFF_NOT_ALLOWED_DURING_FIRE: 'Không thể tắt bơm trong quá trình xử lý cháy.',
  PUMP_ON_ONLY_ALLOWED_IN_NORMAL: 'Chỉ có thể bật bơm thủ công khi hệ thống ở trạng thái Bình thường.',
  BUZZER_MANUAL_MODE_REQUIRED: 'Chuyển sang Thủ công để điều khiển còi',
  'Manual mode required': 'Chuyển sang Thủ công để điều khiển còi',
  BUZZER_OFF_NOT_ALLOWED_DURING_SAFETY_STATE: 'Không thể tắt còi khi hệ thống đang ở trạng thái nguy hiểm.',
  'Cannot disable buzzer during HIGH_RISK': 'Không thể tắt còi khi hệ thống đang ở mức nguy cơ cao',
  'Cannot disable buzzer during FIRE': 'Không thể tắt còi khi đã xác nhận cháy',
  'Cannot disable buzzer during SUPPRESSING': 'Không thể tắt còi trong quá trình xử lý cháy',
  BUZZER_OFF_NOT_ALLOWED_DURING_POST_FIRE: 'Cần đặt lại cảnh báo sau khi kiểm tra an toàn',
  'Cannot disable buzzer during POST_FIRE; RESET_ALARM is required': 'Cần đặt lại cảnh báo sau khi kiểm tra an toàn',
  RESET_ONLY_ALLOWED_IN_POST_FIRE: 'Chỉ có thể đặt lại cảnh báo sau sự cố.',
  ENVIRONMENT_NOT_SAFE: 'Chưa đạt điều kiện an toàn để đặt lại cảnh báo.',
  INVALID_JSON: 'Thiết bị nhận được lệnh sai định dạng.',
  UNKNOWN_COMMAND: 'Thiết bị không hỗ trợ lệnh này.',
  'MQTT unavailable': 'Không thể kết nối kênh điều khiển thiết bị.',
  'Command không hợp lệ': 'Lệnh điều khiển không hợp lệ.'
};

export function commandReasonLabel(reason: string): string {
  return Object.hasOwn(commandReasons, reason) ? commandReasons[reason] : reason;
}
