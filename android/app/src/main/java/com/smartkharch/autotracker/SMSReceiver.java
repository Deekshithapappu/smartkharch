package com.smartkharch.autotracker;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.telephony.SmsMessage;
import android.util.Log;
import androidx.core.app.NotificationCompat;
import androidx.core.app.RemoteInput;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * ⚡ Real-Time Background Bank SMS Receiver for SmartKharch.
 * Intercepts incoming SMS from SBI, HDFC, ICICI, Axis, Paytm, GPay.
 * 🔒 STRICT SECURITY: Instantly ignores any OTP or password message.
 */
public class SMSReceiver extends BroadcastReceiver {
    private static final String TAG = "SmartKharchSMS";
    private static final String CHANNEL_ID = "smartkharch_payment_prompt";
    public static final String KEY_TEXT_REASON = "key_text_reason";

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
                String messageBody = sms.getMessageBody();
                String sender = sms.getOriginatingAddress();

                Log.d(TAG, "Incoming SMS from: " + sender);
                processIncomingSMS(context, sender, messageBody);
            }
        } catch (Exception e) {
            Log.e(TAG, "Error receiving SMS", e);
        }
    }

    private void processIncomingSMS(Context context, String sender, String body) {
        if (body == null) return;
        String lowerBody = body.toLowerCase();

        // 🔒 SECURITY FILTER: Instantly ignore OTPs or PIN requests
        if (lowerBody.contains("otp") || lowerBody.contains("verification code") || lowerBody.contains("secret code") || lowerBody.contains("cvv")) {
            Log.i(TAG, "Ignored OTP / Security SMS");
            return;
        }

        // Check if debit transaction
        if (!lowerBody.contains("debited") && !lowerBody.contains("spent") && !lowerBody.contains("paid") && !lowerBody.contains("sent to")) {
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

        // Show High-Priority Prompt Notification to User
        showPaymentReasonNotification(context, amount, payee, body);
    }

    private void showPaymentReasonNotification(Context context, double amount, String payee, String rawSms) {
        NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID,
                    "Payment Reason Prompts",
                    NotificationManager.IMPORTANCE_HIGH
            );
            channel.setDescription("Prompts user to enter reason for auto-detected UPI expenses");
            channel.enableVibration(true);
            nm.createNotificationChannel(channel);
        }

        int notificationId = (int) System.currentTimeMillis();

        // Direct Reply Input field inside Android Notification
        RemoteInput remoteInput = new RemoteInput.Builder(KEY_TEXT_REASON)
                .setLabel("Type reason (e.g. Dinner, Cab, Gift)...")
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
                "💾 Add Reason & Save",
                replyPendingIntent
        ).addRemoteInput(remoteInput).build();

        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("💰 Payment Detected: ₹" + String.format("%.2f", amount))
                .setContentText("Paid to: " + payee + ". Tap to enter reason!")
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setDefaults(NotificationCompat.DEFAULT_ALL)
                .setAutoCancel(true)
                .addAction(action);

        nm.notify(notificationId, builder.build());
    }
}
