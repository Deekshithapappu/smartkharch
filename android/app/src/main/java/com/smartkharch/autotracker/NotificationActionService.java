package com.smartkharch.autotracker;

import android.app.IntentService;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.util.Log;
import androidx.core.app.RemoteInput;

import org.json.JSONObject;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * Handles the direct reply action from the Android Notification.
 * Receives the reason entered by the user and syncs with SmartKharch FastAPI server.
 */
public class NotificationActionService extends IntentService {
    private static final String TAG = "SmartKharchSync";
    // Automatically set to your computer's Wi-Fi IP address
    public static String SERVER_URL = "http://10.189.215.102:8000/api/sms/auto-log";

    public NotificationActionService() {
        super("NotificationActionService");
    }

    @Override
    protected void onHandleIntent(Intent intent) {
        if (intent == null) return;

        Bundle remoteInput = RemoteInput.getResultsFromIntent(intent);
        String reason = "UPI Expense";
        if (remoteInput != null) {
            CharSequence input = remoteInput.getCharSequence(SMSReceiver.KEY_TEXT_REASON);
            if (input != null) {
                reason = input.toString();
            }
        }

        double amount = intent.getDoubleExtra("amount", 0.0);
        String payee = intent.getStringExtra("payee");
        int notificationId = intent.getIntExtra("notificationId", 0);

        Log.i(TAG, "User entered reason: '" + reason + "' for ₹" + amount + " to " + payee);

        // Cancel notification
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null && notificationId != 0) {
            nm.cancel(notificationId);
        }

        // Sync with backend
        syncWithServer(amount, payee, reason);
    }

    private void syncWithServer(double amount, String payee, String note) {
        new Thread(() -> {
            try {
                URL url = new URL(SERVER_URL);
                HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                conn.setDoOutput(true);

                SimpleDateFormat sdfDate = new SimpleDateFormat("yyyy-MM-dd", Locale.getDefault());
                SimpleDateFormat sdfMonth = new SimpleDateFormat("MMM", Locale.getDefault());
                SimpleDateFormat sdfYear = new SimpleDateFormat("yyyy", Locale.getDefault());
                Date now = new Date();

                JSONObject json = new JSONObject();
                json.put("Amount", amount);
                json.put("Payee", payee);
                json.put("Category", "others");
                json.put("PaymentMode", "UPI");
                json.put("Date", sdfDate.format(now));
                json.put("Note", note);
                json.put("month", sdfMonth.format(now));
                json.put("year", sdfYear.format(now));

                OutputStream os = conn.getOutputStream();
                os.write(json.toString().getBytes("UTF-8"));
                os.close();

                int code = conn.getResponseCode();
                Log.i(TAG, "Server Sync Response Code: " + code);
                conn.disconnect();
            } catch (Exception e) {
                Log.e(TAG, "Failed to sync with SmartKharch server", e);
            }
        }).start();
    }
}
