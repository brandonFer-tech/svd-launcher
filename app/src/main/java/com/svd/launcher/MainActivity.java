package com.svd.launcher;

import android.app.Activity;
import android.app.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Message;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.net.InetSocketAddress;
import java.net.Socket;

/**
 * Starts svd_launcher.py inside Termux (if it isn't already running) and shows its page full screen.
 * The launcher lets the user select the game ZIP and press "Jugar" to run Sonic vs Darkness under Wine/Box64.
 */
public class MainActivity extends Activity {
    // Where Termux keeps things. svd_launcher.py must be in Termux's home folder.
    static final String TERMUX_HOME = "/data/data/com.termux/files/home";
    static final String PYTHON = "/data/data/com.termux/files/usr/bin/python";
    static final String SCRIPT = TERMUX_HOME + "/svd_launcher.py";
    static final int PORT = 8765;
    static final String URL = "http://127.0.0.1:" + PORT + "/";
    static final String PERM = "com.termux.permission.RUN_COMMAND";

    private WebView web;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private volatile boolean loaded = false;
    private volatile boolean starting = false;
    private String lastOpened = "";
    private long lastOpenedAt = 0;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        web.setBackgroundColor(0xFF0A0F1A);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setSupportMultipleWindows(true);
        s.setJavaScriptCanOpenWindowsAutomatically(true);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                if (url.startsWith(URL)) return false;
                openInChrome(url);
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onCreateWindow(WebView v, boolean dialog, boolean userGesture, Message resultMsg) {
                final WebView tmp = new WebView(MainActivity.this);
                tmp.getSettings().setJavaScriptEnabled(true);
                tmp.setWebViewClient(new WebViewClient() {
                    @Override
                    public boolean shouldOverrideUrlLoading(WebView w, String url) {
                        return handleTab(w, url);
                    }
                    @Override
                    public void onPageStarted(WebView w, String url, android.graphics.Bitmap icon) {
                        handleTab(w, url);
                    }
                });
                WebView.WebViewTransport t = (WebView.WebViewTransport) resultMsg.obj;
                t.setWebView(tmp);
                resultMsg.sendToTarget();
                return true;
            }
        });

        begin();
    }

    private boolean handleTab(WebView w, String url) {
        if (url == null || url.equals("about:blank") || url.startsWith("data:")) return false;
        openInChrome(url);
        ui.post(w::destroy);
        return true;
    }

    private void openInChrome(String url) {
        long now = System.currentTimeMillis();
        if (url.equals(lastOpened) && now - lastOpenedAt < 2000) return;
        lastOpened = url;
        lastOpenedAt = now;
        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            i.setPackage("com.android.chrome");
            startActivity(i);
        } catch (ActivityNotFoundException e) {
            try {
                i.setPackage(null);
                startActivity(i);
            } catch (Exception e2) {
                status("No se pudo abrir " + url);
            }
        }
    }

    private void begin() {
        if (Build.VERSION.SDK_INT >= 23 && checkSelfPermission(PERM) != PackageManager.PERMISSION_GRANTED) {
            status("Permite que esta app ejecute comandos en Termux, luego iniciara el launcher.");
            requestPermissions(new String[]{PERM}, 1);
            return;
        }
        startFlow();
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) {
            startFlow();
        } else {
            status("Permiso denegado. En Ajustes de Android, abre los permisos de esta app y activa "
                    + "\"Ejecutar comandos en el entorno de Termux\", luego vuelve a abrir la app.");
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (loaded) {
            new Thread(() -> {
                if (!reachable()) {
                    loaded = false;
                    startFlow();
                }
            }).start();
        }
    }

    private void startFlow() {
        if (starting) return;
        starting = true;
        status("Iniciando el launcher de SVD...");
        new Thread(() -> {
            try {
                if (!reachable()) {
                    String err = sendToTermux();
                    if (err != null) {
                        status(err);
                        return;
                    }
                    for (int i = 0; i < 60 && !reachable(); i++) {
                        try { Thread.sleep(500); } catch (InterruptedException ignored) { }
                    }
                }
                if (reachable()) {
                    loaded = true;
                    ui.post(() -> web.loadUrl(URL));
                } else {
                    status("El launcher no inicio. Verifica que Termux tenga python, que svd_launcher.py este en "
                            + "la carpeta home de Termux, y que allow-external-apps=true este en "
                            + "~/.termux/termux.properties (luego reinicia Termux).");
                }
            } finally {
                starting = false;
            }
        }).start();
    }

    private String sendToTermux() {
        Intent i = new Intent("com.termux.RUN_COMMAND");
        i.setClassName("com.termux", "com.termux.app.RunCommandService");
        i.putExtra("com.termux.RUN_COMMAND_PATH", PYTHON);
        i.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", new String[]{SCRIPT, "--no-open"});
        i.putExtra("com.termux.RUN_COMMAND_WORKDIR", TERMUX_HOME);
        i.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);
        try {
            if (Build.VERSION.SDK_INT >= 26) startForegroundService(i);
            else startService(i);
            return null;
        } catch (SecurityException e) {
            return "Termux rechazo el comando. Activa allow-external-apps=true en ~/.termux/termux.properties, "
                    + "reinicia Termux y dale a esta app el permiso de ejecutar comandos en Termux.";
        } catch (Exception e) {
            return "No se pudo contactar con Termux (" + e.getClass().getSimpleName() + "). ¿Esta Termux instalado "
                    + "(F-Droid o GitHub)?";
        }
    }

    private boolean reachable() {
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress("127.0.0.1", PORT), 400);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private void status(String msg) {
        final String html = "<body style='margin:0;background:#0a0f1a;color:#ffd700;font:600 18px sans-serif;"
                + "display:flex;align-items:center;justify-content:center;height:100vh;padding:28px;"
                + "text-align:center;box-sizing:border-box'><div>" + msg + "</div></body>";
        ui.post(() -> web.loadDataWithBaseURL(null, html, "text/html", "utf-8", null));
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack() && web.getUrl() != null && web.getUrl().startsWith(URL)) {
            web.goBack();
        } else {
            moveTaskToBack(true);
        }
    }
}
