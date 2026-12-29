package com.iotfire.monitoring;

import android.Manifest;
import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.bluetooth.BluetoothStatusCodes;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;
import android.util.Log;

import com.espressif.provisioning.security.Security1;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

import espressif.Constants.Status;
import espressif.Sec1.Sec1MsgType;
import espressif.Session.SecSchemeVersion;
import espressif.Session.SessionData;

@CapacitorPlugin(name = "AnTamConnectivity", permissions = {
    @Permission(alias = "nearby", strings = {Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT}),
    @Permission(alias = "legacyScan", strings = {Manifest.permission.ACCESS_FINE_LOCATION})
})
@SuppressLint("MissingPermission") // All platform calls follow the alias check; privilege can still be revoked.
public final class ConnectivityPlugin extends Plugin {
    private static final UUID SERVICE = UUID.fromString("7811ee00-b439-4c95-901b-d03960998206");
    private static final UUID OPEN = UUID.fromString("7811ff50-b439-4c95-901b-d03960998206");
    private static final UUID SESSION = UUID.fromString("7811ff51-b439-4c95-901b-d03960998206");
    private static final UUID CONTROL = UUID.fromString("7811ff53-b439-4c95-901b-d03960998206");
    private static final int TIMEOUT_MS = 10000;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Map<String, ScanResult> candidates = new LinkedHashMap<>();
    private BluetoothLeScanner scanner;
    private PluginCall scanCall;
    private PluginCall active;
    private BluetoothGatt gatt;
    private Security1 security;
    private boolean setupReady;
    private boolean verified;
    private int mtu = 23;
    private BluetoothGattCharacteristic waiting;
    private BytesReceived waitingResponse;
    private final Runnable timeout = () -> close("timeout");
    private final Runnable scanTimeout = () -> finishScan(null);

    private interface BytesReceived { void accept(byte[] data) throws Exception; }

    private String permissionAlias() { return Build.VERSION.SDK_INT >= 31 ? "nearby" : "legacyScan"; }

    @PluginMethod
    public void scan(PluginCall call) {
        if (getPermissionState(permissionAlias()) != PermissionState.GRANTED) {
            requestPermissionForAlias(permissionAlias(), call, "permissionResult");
        } else main.post(() -> beginScan(call));
    }

    @PermissionCallback
    private void permissionResult(PluginCall call) {
        if (getPermissionState(permissionAlias()) != PermissionState.GRANTED) reject(call, "permission");
        else main.post(() -> beginScan(call));
    }

    private void beginScan(PluginCall call) {
        if (scanCall != null || gatt != null) { reject(call, "busy"); return; }
        try {
            BluetoothManager manager = getContext().getSystemService(BluetoothManager.class);
            BluetoothAdapter adapter = manager == null ? null : manager.getAdapter();
            if (adapter == null) { reject(call, "unsupported"); return; }
            if (!adapter.isEnabled()) { reject(call, "disabled"); return; }
            scanner = adapter.getBluetoothLeScanner();
            if (scanner == null) { reject(call, "disabled"); return; }
            candidates.clear();
            scanCall = call;
            ScanFilter filter = new ScanFilter.Builder().setServiceUuid(new ParcelUuid(SERVICE)).build();
            ScanSettings settings = new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build();
            scanner.startScan(Collections.singletonList(filter), settings, scanEvents);
            main.postDelayed(scanTimeout, 5000);
        } catch (SecurityException e) {
            if (scanCall == null) reject(call, "permission"); else finishScan("permission");
        } catch (IllegalStateException e) {
            if (scanCall == null) reject(call, "disabled"); else finishScan("disabled");
        }
    }

    private final ScanCallback scanEvents = new ScanCallback() {
        @Override public void onScanResult(int callbackType, ScanResult result) {
            main.post(() -> {
                if (scanCall == null || result.getScanRecord() == null) return;
                String label = result.getScanRecord().getDeviceName();
                String address = result.getDevice().getAddress();
                if (label != null && label.startsWith("AnTam-") &&
                    (candidates.size() < 20 || candidates.containsKey(address))) candidates.put(address, result);
            });
        }
        @Override public void onScanFailed(int errorCode) { main.post(() -> finishScan("scan_failed")); }
    };

    private void finishScan(String reason) {
        main.removeCallbacks(scanTimeout);
        if (scanCall == null) return;
        try { if (scanner != null) scanner.stopScan(scanEvents); }
        catch (SecurityException | IllegalStateException ignored) { }
        PluginCall done = scanCall;
        scanCall = null;
        scanner = null;
        if (reason != null) { reject(done, reason); return; }
        JSArray devices = new JSArray();
        for (Map.Entry<String, ScanResult> item : candidates.entrySet()) {
            JSObject entry = new JSObject();
            entry.put("id", item.getKey());
            entry.put("name", item.getValue().getScanRecord().getDeviceName());
            devices.put(entry);
        }
        JSObject result = new JSObject();
        result.put("devices", devices);
        done.resolve(result);
    }

    @PluginMethod
    public void open(PluginCall call) {
        main.post(() -> {
            if (getPermissionState(permissionAlias()) != PermissionState.GRANTED) { reject(call, "permission"); return; }
            if (gatt != null || active != null || scanCall != null) { reject(call, "busy"); return; }
            ScanResult candidate = candidates.get(call.getString("id", ""));
            if (candidate == null) { reject(call, "invalid"); return; }
            active = call;
            try {
                gatt = candidate.getDevice().connectGatt(getContext(), false, callbacks, BluetoothDevice.TRANSPORT_LE);
                if (gatt == null) close("connection"); else main.postDelayed(timeout, TIMEOUT_MS);
            } catch (SecurityException e) { close("permission"); }
            catch (IllegalArgumentException | IllegalStateException e) { close("connection"); }
        });
    }

    @PluginMethod
    public void connect(PluginCall call) {
        main.post(() -> {
            final String proof = call.getString("proof", "").replaceAll("\\s+", "");
            call.getData().remove("proof");
            if (gatt == null || !setupReady || verified) { reject(call, "connection"); return; }
            if (!proof.matches("[0-9a-f]{24}")) { reject(call, "invalid"); return; }
            if (active != null) { reject(call, "busy"); return; }
            security = new Security1(proof);
            active = call;
            main.postDelayed(timeout, TIMEOUT_MS);
            try { authenticate(); }
            catch (RuntimeException e) { close("proof"); }
        });
    }

    @PluginMethod
    public void request(PluginCall call) {
        main.post(() -> {
            if (gatt == null || !verified || security == null) { reject(call, "connection"); return; }
            if (active != null) { reject(call, "busy"); return; }
            JSObject payload = call.getObject("request");
            if (payload == null) { reject(call, "invalid"); return; }
            byte[] plain = payload.toString().getBytes(StandardCharsets.UTF_8);
            payload.remove("password");
            call.getData().remove("request");
            if (plain.length > 320 || plain.length > mtu - 3) {
                Arrays.fill(plain, (byte) 0);
                reject(call, "invalid");
                return;
            }
            active = call;
            main.postDelayed(timeout, TIMEOUT_MS);
            try {
                send(CONTROL, security.encrypt(plain), data -> {
                    byte[] response = security.decrypt(data);
                    try {
                        JSObject result = new JSObject(new String(response, StandardCharsets.UTF_8));
                        Log.d("AnTamConnectivity", "BLE settings parsed: requestBytes=" + plain.length
                            + " responseBytes=" + data.length + " mtu=" + mtu);
                        if (result.has("error")) rejectActive(result.optString("error", "connection"));
                        else resolveActive(result);
                    } catch (Exception failure) {
                        Log.w("AnTamConnectivity", "BLE settings parse failed: responseBytes=" + data.length);
                        close("connection");
                    } finally {
                        Arrays.fill(response, (byte) 0);
                    }
                });
            } catch (RuntimeException e) { close("connection"); }
            finally { Arrays.fill(plain, (byte) 0); }
        });
    }

    @PluginMethod
    public void disconnect(PluginCall call) { main.post(() -> { close("connection"); call.resolve(); }); }

    @Override
    protected void handleOnPause() { main.post(() -> { finishScan("background"); close("background"); }); }

    @Override
    protected void handleOnDestroy() { main.post(() -> { finishScan("background"); close("background"); }); }

    private final BluetoothGattCallback callbacks = new BluetoothGattCallback() {
        @Override public void onConnectionStateChange(BluetoothGatt link, int status, int next) {
            main.post(() -> {
                if (link != gatt) return;
                if (status != BluetoothGatt.GATT_SUCCESS || next == BluetoothProfile.STATE_DISCONNECTED) {
                    boolean sessionWasOpen = setupReady || verified;
                    close("connection");
                    if (sessionWasOpen) notifyListeners("sessionEnded", new JSObject());
                }
                else if (next == BluetoothProfile.STATE_CONNECTED) {
                    try { if (!link.requestMtu(247)) close("connection"); }
                    catch (SecurityException e) { close("permission"); }
                }
            });
        }

        @Override public void onMtuChanged(BluetoothGatt link, int value, int status) {
            main.post(() -> {
                if (link != gatt) return;
                try {
                    if (status != BluetoothGatt.GATT_SUCCESS || value < 128 || !link.discoverServices()) close("connection");
                    else mtu = value;
                } catch (SecurityException e) { close("permission"); }
            });
        }

        @Override public void onServicesDiscovered(BluetoothGatt link, int status) {
            main.post(() -> {
                if (link != gatt) return;
                BluetoothGattService service = link.getService(SERVICE);
                if (status != BluetoothGatt.GATT_SUCCESS || service == null ||
                    service.getCharacteristic(OPEN) == null || service.getCharacteristic(SESSION) == null ||
                    service.getCharacteristic(CONTROL) == null) {
                    close("connection");
                    return;
                }
                requestWindow(0);
            });
        }

        @Override public void onCharacteristicWrite(BluetoothGatt link, BluetoothGattCharacteristic item, int status) {
            main.post(() -> {
                if (link != gatt || waiting != item) return;
                try { if (status != BluetoothGatt.GATT_SUCCESS || !link.readCharacteristic(item)) close("connection"); }
                catch (SecurityException e) { close("permission"); }
            });
        }

        @SuppressWarnings("deprecation")
        @Override public void onCharacteristicRead(BluetoothGatt link, BluetoothGattCharacteristic item, int status) {
            if (Build.VERSION.SDK_INT < 33) receive(link, item, item.getValue(), status);
        }

        @Override public void onCharacteristicRead(BluetoothGatt link, BluetoothGattCharacteristic item, byte[] value, int status) {
            receive(link, item, value, status);
        }
    };

    private void receive(BluetoothGatt link, BluetoothGattCharacteristic item, byte[] value, int status) {
        final byte[] data = value == null ? null : value.clone();
        main.post(() -> {
            if (link != gatt || waiting != item || waitingResponse == null) return;
            if (status != BluetoothGatt.GATT_SUCCESS || data == null) { close("connection"); return; }
            BytesReceived response = waitingResponse;
            waiting = null;
            waitingResponse = null;
            try { response.accept(data); }
            catch (Exception e) { close(verified ? "connection" : "proof"); }
        });
    }

    private void requestWindow(int attempt) {
        if (gatt == null || active == null) return;
        send(OPEN, new byte[] {1}, reply -> {
            if (reply.length == 1 && reply[0] == 1) {
                setupReady = true;
                resolveActive(new JSObject());
            } else if (reply.length == 1 && reply[0] == 0 && attempt < 15) {
                BluetoothGatt link = gatt;
                main.postDelayed(() -> { if (gatt == link) requestWindow(attempt + 1); }, 250);
            } else {
                close("setup_unavailable");
            }
        });
    }

    private void authenticate() {
        send(SESSION, security.getNextRequestInSession(null), first -> {
            SessionData reply = SessionData.parseFrom(first);
            if (reply.getSecVer() != SecSchemeVersion.SecScheme1 || !reply.hasSec1() ||
                reply.getSec1().getMsg() != Sec1MsgType.Session_Response0 || !reply.getSec1().hasSr0() ||
                reply.getSec1().getSr0().getStatus() != Status.Success ||
                reply.getSec1().getSr0().getDevicePubkey().size() != 32 ||
                reply.getSec1().getSr0().getDeviceRandom().size() != 16) { close("proof"); return; }
            send(SESSION, security.getNextRequestInSession(first), second -> {
                SessionData confirmation = SessionData.parseFrom(second);
                if (confirmation.getSecVer() != SecSchemeVersion.SecScheme1 || !confirmation.hasSec1() ||
                    confirmation.getSec1().getMsg() != Sec1MsgType.Session_Response1 || !confirmation.getSec1().hasSr1() ||
                    confirmation.getSec1().getSr1().getStatus() != Status.Success ||
                    confirmation.getSec1().getSr1().getDeviceVerifyData().size() != 32) { close("proof"); return; }
                security.getNextRequestInSession(second);
                verified = true;
                resolveActive(new JSObject());
            });
        });
    }

    @SuppressWarnings("deprecation")
    private void send(UUID endpoint, byte[] data, BytesReceived response) {
        BluetoothGattService service = gatt == null ? null : gatt.getService(SERVICE);
        BluetoothGattCharacteristic item = service == null ? null : service.getCharacteristic(endpoint);
        if (item == null || data == null || data.length == 0 || data.length > mtu - 3 || waiting != null) {
            close("connection");
            return;
        }
        waiting = item;
        waitingResponse = response;
        try {
            boolean started;
            if (Build.VERSION.SDK_INT >= 33) {
                started = gatt.writeCharacteristic(item, data, BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT) == BluetoothStatusCodes.SUCCESS;
            } else {
                item.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT);
                started = item.setValue(data) && gatt.writeCharacteristic(item);
            }
            if (!started) close("connection");
        } catch (SecurityException e) { close("permission"); }
    }

    private void close(String reason) {
        BluetoothGatt old = gatt;
        gatt = null;
        mtu = 23;
        security = null;
        setupReady = false;
        verified = false;
        waiting = null;
        waitingResponse = null;
        if (old != null) try { old.disconnect(); old.close(); }
        catch (SecurityException ignored) { }
        rejectActive(reason);
    }

    private void resolveActive(JSObject result) {
        main.removeCallbacks(timeout);
        PluginCall done = active;
        active = null;
        if (done != null) done.resolve(result);
    }

    private void rejectActive(String reason) {
        main.removeCallbacks(timeout);
        PluginCall done = active;
        active = null;
        if (done != null) reject(done, reason);
    }

    private static void reject(PluginCall call, String reason) { call.reject(reason, reason); }
}
