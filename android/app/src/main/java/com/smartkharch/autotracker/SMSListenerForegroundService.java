package com.smartkharch.autotracker;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Bundle;
import android.os.IBinder;
import android.telephony.SmsMessage;
import android.util.Log;
import androidx.core.app.NotificationCompat;
import androidx.core.app.RemoteInput;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * ⚡ FOREGROUND SERVICE FOR GUARANTEED SMS RECEIPT ON ANDROID 13/14/15.
 * Prevents Android OS from suspending the background SMS listener.
 */
public class SMSListenerForegroundService extends Service {
    private static final String TAG = "SmartKharchService";
    private static final String SERVICE_CHANNEL_ID = "smartkharch_foreground_service";
    private static final String PROMPT_CHANNEL_ID = "smartkharch_payment_prompt";
    public static final String KEY_TEXT_REASON = "key_text_reason";

    private BroadcastReceiver smsReceiver;

    @Override
    public void onCreate() {
        super.onCreate();
        createNotificationChannels();
        startForeground(1001, createForegroundNotification());

        // Register SMS Receiver inside active Foreground Service
        registerSMSReceiver();
        Log.i(TAG, "Foreground SMS Listener Service Started!");
    }

    private void registerSMSReceiver() {
        smsReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                if (!"android.provider.Telephony.SMS_RECEIVED".equals(intent.getAction())) return;

                Bundle bundle = intent.getExtras();
                if (bundle == null) return;

                try {
                    Object[] pdus = (Object[]) bundle.get("pdus");
                    if (pdus == null) return;

                    for (Object pdu : pdus) {
                        SmsMessage sms = SmsMessage.createFromPdu((byte[]) pdu);
                        String body = sms.getMessageBody();
                        String sender = sms.getOriginatingAddress();

                        Log.d(TAG, "Foreground SMS received from: " + sender);
                        processSMS(context, sender, body);
                    }
                } catch (Exception e) {
                    Log.e(TAG, "Error parsing SMS", e);
                }
            }
        };

        IntentFilter filter = new IntentFilter("android.provider.Telephony.SMS_RECEIVED");
        filter.setPriority(999);
        registerReceiver(smsReceiver, filter);
    }

    private void processSMS(Context context, String sender, String body) {
        if (body == null) return;
        String lower = body.toLowerCase();

        // 🔒 SECURITY FILTER: Instantly ignore OTPs
        if (lower.contains("otp") || lower.contains("verification code") || lower.contains("secret code") || lower.contains("cvv") || lower.contains("password")) {
            Log.i(TAG, "Ignored OTP / Security SMS");
            return;
        }

        // Check if debit transaction
        if (!lower.contains("debited") && !lower.contains("spent") && !lower.contains("paid") && !lower.contains("sent to")) {
            return;
        }

        // Extract Amount
        double amount = 0.0;
        Pattern amtPattern = Pattern.compile("(?:rs\\.?|inr|₹)\\s*([\\d,]+(?:\\.\\d{1,2})?)", Pattern.CASE_INSENSITIVE);
        Matcher amtMatcher = amtPattern.matcher(body);
        if (amtMatcher.find()) {
            try {
                amount = Double.parseDouble(amtMatcher.group(1).replace(",", ""));
            } catch (Exception ignored) {}
        }

        if (amount <= 0) return;

        // Extract Payee / Merchant
        String payee = "UPI Merchant";
        Pattern payeePattern = Pattern.compile("(?:to|at|vpa)\\s+([A-Za-z0-9\\s&\\.\\-_]+?)(?=\\s+(?:on|ref|via|from|a/c|balance)|$|\\.)", Pattern.CASE_INSENSITIVE);
        Matcher payeeMatcher = payeePattern.matcher(body);
        if (payeeMatcher.find()) {
            payee = payeeMatcher.group(1).trim();
        }

        Log.i(TAG, "Captured UPI Debit: ₹" + amount + " to " + payee);

        // Trigger High-Priority Prompt Notification
        showPromptNotification(context, amount, payee);
    }

    private void showPromptNotification(Context context, double amount, String payee) {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        int notificationId = (int) System.currentTimeMillis();

        RemoteInput remoteInput = new RemoteInput.Builder(KEY_TEXT_REASON)
                .setLabel("Type reason (e.g. Dinner, Cab, Grocery)...")
                .build();

        Intent replyIntent = new Intent(context, NotificationActionService.class);
        replyIntent.putExtra("amount", amount);
        replyIntent.putExtra("payee", payee);
        replyIntent.putExtra("notificationId", notificationId);

        PendingIntent replyPendingIntent = PendingIntent.getService(
                context,
                notificationId,
                replyIntent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_MUTABLE
        );

        NotificationCompat.Action action = new NotificationCompat.Action.Builder(
                android.R.drawable.ic_menu_send,
                "💾 Save Expense",
                replyPendingIntent
        ).addRemoteInput(remoteInput).build();

        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, PROMPT_CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("💰 Payment Detected: ₹" + String.format("%.2f", amount))
                .setContentText("Paid to: " + payee + ". Tap to add reason!")
                .setPriority(NotificationCompat.PRIORITY_MAX)
                .setDefaults(NotificationCompat.DEFAULT_ALL)
                .setAutoCancel(true)
                .addAction(action);

        if (nm != null) {
            nm.notify(notificationId, builder.build());
        }
    }

    private void createNotificationChannels() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null) {
                NotificationChannel serviceChannel = new NotificationChannel(
                        SERVICE_CHANNEL_ID,
                        "SmartKharch Background Auto-Tracker",
                        NotificationManager.IMPORTANCE_LOW
                );
                nm.createNotificationChannel(serviceChannel);

                NotificationChannel promptChannel = new NotificationChannel(
                        PROMPT_CHANNEL_ID,
                        "Payment Prompts",
                        NotificationManager.IMPORTANCE_HIGH
                );
                promptChannel.enableVibration(true);
                nm.createNotificationChannel(promptChannel);
            }
        }
    }

    private Notification createForegroundNotification() {
        return new NotificationCompat.Builder(this, SERVICE_CHANNEL_ID)
                .setContentTitle("SmartKharch Auto-Tracker Active")
                .setContentText("Listening for UPI & Bank SMS payments...")
                .setSmallIcon(android.R.drawable.ic_menu_compass)
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .build();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (smsReceiver != null) {
            try {
                unregisterReceiver(smsReceiver);
            } catch (Exception ignored) {}
        }
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
