package br.mori.app;
import android.app.Activity;import android.content.Intent;import android.graphics.Color;import android.net.Uri;import android.os.Bundle;
import android.webkit.*;import java.io.*;import java.nio.charset.StandardCharsets;
public class MainActivity extends Activity{
  private WebView w; private ValueCallback<Uri[]> cb; private static final int PICK=1;
  @Override protected void onCreate(Bundle b){super.onCreate(b);
    w=new WebView(this);w.setBackgroundColor(Color.parseColor("#141414"));setContentView(w);
    WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
    w.addJavascriptInterface(new Bridge(),"Android");
    w.setWebChromeClient(new WebChromeClient(){
      @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> c,FileChooserParams p){
        if(cb!=null)cb.onReceiveValue(null);cb=c;
        try{startActivityForResult(p.createIntent(),PICK);}catch(Exception e){cb=null;return false;}return true;}});
    if(b!=null)w.restoreState(b);else w.loadUrl("file:///android_asset/index.html");}
  @Override protected void onSaveInstanceState(Bundle o){super.onSaveInstanceState(o);w.saveState(o);}
  @Override protected void onActivityResult(int r,int res,Intent d){super.onActivityResult(r,res,d);
    if(r==PICK&&cb!=null){cb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res,d));cb=null;}}
  @Override public void onBackPressed(){w.evaluateJavascript("window.moriBack?window.moriBack():0",v->{if(!"1".equals(v))MainActivity.super.onBackPressed();});}
  public class Bridge{ @JavascriptInterface public String save(String name,String data){
    try{File f=new File(getExternalFilesDir(null),name);
      try(Writer fw=new OutputStreamWriter(new FileOutputStream(f),StandardCharsets.UTF_8)){fw.write(data);}
      return f.getAbsolutePath();}catch(Exception e){return "erro: "+e.getMessage();}}}
}
