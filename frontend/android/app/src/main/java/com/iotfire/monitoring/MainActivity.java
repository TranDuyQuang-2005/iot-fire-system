package com.iotfire.monitoring;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(ConnectivityPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
