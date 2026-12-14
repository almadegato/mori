package br.mori.app;
import android.app.Activity;import android.app.AlarmManager;import android.app.PendingIntent;import android.content.ContentValues;import android.content.Context;import android.content.Intent;import android.content.res.Configuration;
import android.graphics.Color;import android.net.Uri;import android.os.Build;import android.os.Bundle;import android.os.Environment;import android.provider.MediaStore;
import android.webkit.*;import java.io.*;import java.nio.charset.StandardCharsets;
public class MainActivity extends Activity{
  private WebView w; private ValueCallback<Uri[]> cb; private static final int PICK=1;
  @Override protected void onCreate(Bundle b){super.onCreate(b);
    /* fundo inicial conforme o modo do sistema (o tema escolhido no app chega depois por setBars) */
    boolean night=(getResources().getConfiguration().uiMode&Configuration.UI_MODE_NIGHT_MASK)==Configuration.UI_MODE_NIGHT_YES;
    w=new WebView(this);w.setBackgroundColor(Color.parseColor(night?"#1A1917":"#F3F0E8"));setContentView(w);
    WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setDatabaseEnabled(true);s.setMediaPlaybackRequiresUserGesture(false);
    w.addJavascriptInterface(new Bridge(),"Android");
    w.setWebChromeClient(new WebChromeClient(){
      @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> c,FileChooserParams p){
        if(cb!=null)cb.onReceiveValue(null);cb=c;
        try{Intent i=p.createIntent();if(p.getMode()==FileChooserParams.MODE_OPEN_MULTIPLE)i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);
          startActivityForResult(i,PICK);}catch(Exception e){cb=null;return false;}return true;}});
    if(b!=null)w.restoreState(b);else w.loadUrl("file:///android_asset/index.html");}
  @Override protected void onSaveInstanceState(Bundle o){super.onSaveInstanceState(o);w.saveState(o);}
  @Override protected void onActivityResult(int r,int res,Intent d){super.onActivityResult(r,res,d);
    if(r!=PICK||cb==null)return;Uri[] out=null;
    if(res==RESULT_OK&&d!=null){
      if(d.getClipData()!=null){int n=d.getClipData().getItemCount();out=new Uri[n];for(int i=0;i<n;i++)out[i]=d.getClipData().getItemAt(i).getUri();}
      else if(d.getData()!=null)out=new Uri[]{d.getData()};}
    cb.onReceiveValue(out);cb=null;}
  @Override public void onBackPressed(){w.evaluateJavascript("window.moriBack?window.moriBack():0",v->{if(!"1".equals(v))MainActivity.super.onBackPressed();});}
  private PendingIntent reminderPI(String t,String x){
    Intent i=new Intent(this,ReminderReceiver.class);i.putExtra("title",t);i.putExtra("text",x);
    return PendingIntent.getBroadcast(this,1,i,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);}
  public class Bridge{
    /* Backup vai para a pasta publica Downloads (nao e apagado ao desinstalar o app). */
    @JavascriptInterface public String save(String name,String data){
      try{
        if(Build.VERSION.SDK_INT>=29){
          ContentValues cv=new ContentValues();cv.put(MediaStore.MediaColumns.DISPLAY_NAME,name);cv.put(MediaStore.MediaColumns.MIME_TYPE,"application/json");
          cv.put(MediaStore.MediaColumns.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS);
          Uri u=getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,cv);
          if(u!=null){try(OutputStream os=getContentResolver().openOutputStream(u)){os.write(data.getBytes(StandardCharsets.UTF_8));}
            return "Downloads/"+name;}}
        File f=new File(getExternalFilesDir(null),name);
        try(Writer fw=new OutputStreamWriter(new FileOutputStream(f),StandardCharsets.UTF_8)){fw.write(data);}
        return f.getAbsolutePath();}catch(Exception e){return "erro: "+e.getMessage();}}
    @JavascriptInterface public void setReminder(String at,String title,String text){
      try{AlarmManager am=(AlarmManager)getSystemService(Context.ALARM_SERVICE);if(am==null)return;
        PendingIntent pi=reminderPI(title,text);am.cancel(pi);am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,Long.parseLong(at),pi);}catch(Exception e){}}
    @JavascriptInterface public void cancelReminder(){
      try{AlarmManager am=(AlarmManager)getSystemService(Context.ALARM_SERVICE);if(am!=null)am.cancel(reminderPI(null,null));}catch(Exception e){}}
    /* Barras do sistema na cor do tema do app; light=true usa icones escuros (tema claro). */
    @JavascriptInterface public void setBars(String color,boolean light){
      runOnUiThread(()->{try{int c=Color.parseColor(color);android.view.Window win=getWindow();win.setStatusBarColor(c);win.setNavigationBarColor(c);w.setBackgroundColor(c);
        android.view.View v=win.getDecorView();int f=v.getSystemUiVisibility();
        if(light)f|=android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;else f&=~android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
        if(Build.VERSION.SDK_INT>=26){if(light)f|=android.view.View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;else f&=~android.view.View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;}
        v.setSystemUiVisibility(f);}catch(Exception e){}});}
    @JavascriptInterface public void askNotif(){
      if(Build.VERSION.SDK_INT>=33)runOnUiThread(()->requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},7));}
  }
}
