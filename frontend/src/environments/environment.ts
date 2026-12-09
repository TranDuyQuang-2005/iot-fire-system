import { Capacitor } from '@capacitor/core';
import { mobileServerUrl } from './mobile-server';
import { webServerUrl } from './web-server';

const serverUrl = Capacitor.isNativePlatform() ? mobileServerUrl : webServerUrl;

export const environment = {
  mobileServerUrl,
  webServerUrl,
  apiBaseUrl: `${serverUrl}/api`,
  realtimeUrl: `${serverUrl.replace(/^http/, 'ws')}/realtime`,
  realtimeDeviceId: 'ESP32_001'
};
