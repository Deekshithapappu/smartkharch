package com.smartkharch.autotracker;

import android.os.Bundle;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.Intent;
import android.Manifest;

public class MainActivity extends AppCompatActivity {
    private static final int PERMISSION_REQUEST_CODE = 101;
    private EditText etServerIp;
    private TextView tvStatus;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        etServerIp = findViewById(R.id.etServerIp);
        tvStatus = findViewById(R.id.tvStatus);
        Button btnSave = findViewById(R.id.btnSave);

        SharedPreferences prefs = getSharedPreferences("SmartKharchPrefs", MODE_PRIVATE);
        String savedIp = prefs.getString("server_ip", "http://10.189.215.102:8000");
        etServerIp.setText(savedIp);
        NotificationActionService.SERVER_URL = savedIp + "/api/sms/auto-log";

        btnSave.setOnClickListener(v -> {
            String ip = etServerIp.getText().toString().trim();
            if (!ip.startsWith("http")) {
                ip = "http://" + ip;
            }
            prefs.edit().putString("server_ip", ip).apply();
            NotificationActionService.SERVER_URL = ip + "/api/sms/auto-log";
            startSMSForegroundService();
            Toast.makeText(this, "Saved & Activated Listener! IP: " + ip, Toast.LENGTH_SHORT).show();
        });

        checkAndRequestPermissions();
    }

    private void startSMSForegroundService() {
        Intent serviceIntent = new Intent(this, SMSListenerForegroundService.class);
        if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) {
            startForegroundService(serviceIntent);
        } else {
            startService(serviceIntent);
        }
    }

    private void checkAndRequestPermissions() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECEIVE_SMS) != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this,
                    new String[]{
                            Manifest.permission.RECEIVE_SMS,
                            Manifest.permission.READ_SMS,
                            Manifest.permission.POST_NOTIFICATIONS
                    },
                    PERMISSION_REQUEST_CODE);
        } else {
            tvStatus.setText("🟢 Automatic SMS Listener: ACTIVE");
            startSMSForegroundService();
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == PERMISSION_REQUEST_CODE) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                tvStatus.setText("🟢 Automatic SMS Listener: ACTIVE");
                Toast.makeText(this, "SMS Listener Activated!", Toast.LENGTH_SHORT).show();
            } else {
                tvStatus.setText("🔴 Permission Denied. Automatic tracking disabled.");
            }
        }
    }
}
