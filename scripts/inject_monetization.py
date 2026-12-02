#!/usr/bin/env python3
import glob, os, re
from PIL import Image

mode = os.environ.get("MODE", "admob").strip()
app_id = os.environ.get("APP_ID", "ca-app-pub-3940256099942544~3347511713").strip()
banner_id = os.environ.get("BANNER_ID", "ca-app-pub-3940256099942544/6300978111").strip()
inter_id = os.environ.get("INTER_ID", "ca-app-pub-3940256099942544/1033173712").strip()
reward_id = os.environ.get("REWARD_ID", "ca-app-pub-3940256099942544/5224354917").strip()
vcode = int(os.environ.get("VCODE", "1").strip() or "1")

# 1. Upgrade Target SDK to Android 16 (API 36)
vf = "android/variables.gradle"
if os.path.exists(vf):
    s = open(vf, encoding="utf-8").read()
    s = re.sub(r"compileSdkVersion\s*=\s*\d+", "compileSdkVersion = 36", s)
    s = re.sub(r"targetSdkVersion\s*=\s*\d+", "targetSdkVersion = 36", s)
    open(vf, "w", encoding="utf-8").write(s)

# 2. Update Version & Add Google Mobile Ads SDK dependency
bg = "android/app/build.gradle"
s = open(bg, encoding="utf-8").read()
s = re.sub(r"versionCode\s+\d+", f"versionCode {vcode}", s)
s = re.sub(r'versionName\s+"[^"]+"', f'versionName "2.0.{vcode}"', s)
if mode == "admob" and "play-services-ads" not in s:
    s = s.replace("dependencies {", 'dependencies {\n    implementation "com.google.android.gms:play-services-ads:23.6.0"', 1)
open(bg, "w", encoding="utf-8").write(s)

# 3. Apply Custom App Launcher Icons
if os.path.exists("www/icons/icon-512.png"):
    src = Image.open("www/icons/icon-512.png")
    for folder, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
        for t in glob.glob(f"android/app/src/main/res/mipmap-{folder}/ic_launcher*.png"):
            src.resize((px, px), Image.Resampling.LANCZOS).save(t, "PNG")

# 4. Inject AdMob AndroidManifest meta-data, AD_ID permission & MainActivity bridge
if mode == "admob":
    mf = "android/app/src/main/AndroidManifest.xml"
    ms = open(mf, encoding="utf-8").read()
    if "com.google.android.gms.permission.AD_ID" not in ms:
        ms = ms.replace("</manifest>", '    <uses-permission android:name="com.google.android.gms.permission.AD_ID" />\n</manifest>')
    if "com.google.android.gms.ads.APPLICATION_ID" not in ms:
        meta = f'        <meta-data android:name="com.google.android.gms.ads.APPLICATION_ID" android:value="{app_id}" />\n    </application>'
        ms = ms.replace("</application>", meta, 1)
    open(mf, "w", encoding="utf-8").write(ms)

    java_dir = "android/app/src/main/java/vn/thienco/cotuong"
    os.makedirs(java_dir, exist_ok=True)
    java_code = f"""package vn.thienco.cotuong;

import android.os.Bundle;
import android.view.Gravity;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.widget.FrameLayout;
import androidx.annotation.NonNull;
import com.getcapacitor.BridgeActivity;
import com.google.android.gms.ads.AdRequest;
import com.google.android.gms.ads.AdSize;
import com.google.android.gms.ads.AdView;
import com.google.android.gms.ads.LoadAdError;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.interstitial.InterstitialAd;
import com.google.android.gms.ads.interstitial.InterstitialAdLoadCallback;
import com.google.android.gms.ads.rewarded.RewardedAd;
import com.google.android.gms.ads.rewarded.RewardedAdLoadCallback;

public class MainActivity extends BridgeActivity {{
    private InterstitialAd mInterstitialAd;
    private RewardedAd mRewardedAd;
    private static final String BANNER_UNIT = "{banner_id}";
    private static final String INTER_UNIT = "{inter_id}";
    private static final String REWARD_UNIT = "{reward_id}";

    @Override
    public void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        MobileAds.initialize(this, status -> {{}});

        if (this.bridge != null && this.bridge.getWebView() != null) {{
            this.bridge.getWebView().addJavascriptInterface(new AdBridge(), "NativeAdMob");
        }}

        ViewGroup root = findViewById(android.R.id.content);
        if (root != null) {{
            AdView adView = new AdView(this);
            adView.setAdSize(AdSize.BANNER);
            adView.setAdUnitId(BANNER_UNIT);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.WRAP_CONTENT,
                FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL
            );
            root.addView(adView, lp);
            adView.loadAd(new AdRequest.Builder().build());
        }}
        loadInterstitial();
        loadRewarded();
    }}

    private void loadInterstitial() {{
        InterstitialAd.load(this, INTER_UNIT, new AdRequest.Builder().build(), new InterstitialAdLoadCallback() {{
            @Override
            public void onAdLoaded(@NonNull InterstitialAd ad) {{ mInterstitialAd = ad; }}
            @Override
            public void onAdFailedToLoad(@NonNull LoadAdError err) {{ mInterstitialAd = null; }}
        }});
    }}

    private void loadRewarded() {{
        RewardedAd.load(this, REWARD_UNIT, new AdRequest.Builder().build(), new RewardedAdLoadCallback() {{
            @Override
            public void onAdLoaded(@NonNull RewardedAd ad) {{ mRewardedAd = ad; }}
            @Override
            public void onAdFailedToLoad(@NonNull LoadAdError err) {{ mRewardedAd = null; }}
        }});
    }}

    public class AdBridge {{
        @JavascriptInterface
        public boolean isBannerEnabled() {{ return true; }}

        @JavascriptInterface
        public void showInterstitial() {{
            runOnUiThread(() -> {{
                if (mInterstitialAd != null) {{
                    mInterstitialAd.show(MainActivity.this);
                    mInterstitialAd = null;
                    loadInterstitial();
                }} else {{
                    loadInterstitial();
                }}
            }});
        }}

        @JavascriptInterface
        public boolean showRewarded() {{
            if (mRewardedAd == null) {{
                runOnUiThread(MainActivity.this::loadRewarded);
                return false;
            }}
            runOnUiThread(() -> {{
                if (mRewardedAd != null) {{
                    mRewardedAd.show(MainActivity.this, rewardItem -> {{
                        if (bridge != null && bridge.getWebView() != null) {{
                            bridge.getWebView().evaluateJavascript("if(window.__onAdMobRewardGranted)window.__onAdMobRewardGranted();", null);
                        }}
                    }});
                    mRewardedAd = null;
                    loadRewarded();
                }}
            }});
            return true;
        }}
    }}
}}
"""
    open(f"{java_dir}/MainActivity.java", "w", encoding="utf-8").write(java_code)
print("Monetization & SDK 36 configured cleanly (mode=" + mode + ")")
