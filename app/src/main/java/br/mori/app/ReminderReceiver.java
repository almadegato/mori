package br.mori.app;
import android.app.Notification;import android.app.NotificationChannel;import android.app.NotificationManager;import android.app.PendingIntent;
import android.content.BroadcastReceiver;import android.content.Context;import android.content.Intent;import android.os.Build;
public class ReminderReceiver extends BroadcastReceiver{
  @Override public void onReceive(Context c,Intent i){
    String title=i.getStringExtra("title"),text=i.getStringExtra("text");
    NotificationManager nm=(NotificationManager)c.getSystemService(Context.NOTIFICATION_SERVICE);
    if(nm==null)return;
    Notification.Builder b;
    if(Build.VERSION.SDK_INT>=26){
      nm.createNotificationChannel(new NotificationChannel("mori","Lembretes de estudo",NotificationManager.IMPORTANCE_DEFAULT));
      b=new Notification.Builder(c,"mori");
    }else{ b=new Notification.Builder(c); }
    Intent open=new Intent(c,MainActivity.class);open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP);
    PendingIntent pi=PendingIntent.getActivity(c,0,open,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
    b.setSmallIcon(android.R.drawable.ic_popup_reminder).setContentTitle(title==null?"Mori":title)
     .setContentText(text==null?"":text).setContentIntent(pi).setAutoCancel(true);
    nm.notify(1,b.build());
  }
}
