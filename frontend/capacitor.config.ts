import type { CapacitorConfig } from '@capacitor/cli';

const hardwareStaging = process.env['ANTAM_ANDROID_STAGE'] === 'true';
const config: CapacitorConfig = {
  appId: hardwareStaging ? 'com.iotfire.monitoring.staging' : 'com.iotfire.monitoring',
  appName: hardwareStaging ? 'An Tam Staging' : 'IoT Fire Monitoring',
  webDir: 'dist/iot-fire-ui/browser',
  ...(hardwareStaging ? { server: { cleartext: true, androidScheme: 'http' } } : {}),
  plugins: {
    SystemBars: {
      insetsHandling: 'css',
      initialViewportFitValueHint: 'cover',
      style: 'DARK'
    },
    PushNotifications: {
      // Foreground messages are rendered by the Angular notification center/toast.
      presentationOptions: []
    }
  }
};

export default config;
