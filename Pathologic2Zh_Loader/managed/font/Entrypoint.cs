using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Threading;
using TMPro;
using UnityEngine;

namespace Pathologic2Zh
{
    public static class Entrypoint
    {
        private static string _logPath;
        private static SynchronizationContext _sync;
        private static Timer _timer;
        private static int _mainThreadId;
        private static int _attempts;
        private static int _assemblyEvents;
        private static bool _done;
        private static AssetBundle _bundle;
        private static TMP_FontAsset _font;

        private static string GameRoot
        {
            get
            {
                string assemblyPath = typeof(Entrypoint).Assembly.Location;
                string managedDir = Path.GetDirectoryName(assemblyPath);
                return Path.GetFullPath(Path.Combine(managedDir, "..", ".."));
            }
        }

        private static void Log(string message)
        {
            try
            {
                if (string.IsNullOrEmpty(_logPath))
                    _logPath = Path.Combine(GameRoot, "pathologic2zh_loader.log");

                File.AppendAllText(
                    _logPath,
                    DateTime.Now.ToString("o") + " [thread " +
                    Thread.CurrentThread.ManagedThreadId + "] " + message +
                    Environment.NewLine);
            }
            catch
            {
            }
        }

        private static string DescribeContext(SynchronizationContext context)
        {
            return context == null ? "null" : context.GetType().FullName;
        }

        private static bool IsUnityContext(SynchronizationContext context)
        {
            return context != null &&
                   context.GetType().FullName.IndexOf(
                       "Unity", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        public static void Start()
        {
            _mainThreadId = Thread.CurrentThread.ManagedThreadId;
            SynchronizationContext initial = SynchronizationContext.Current;

            Log("start; mainThread=" + _mainThreadId + "; sync=" + DescribeContext(initial));

            AppDomain.CurrentDomain.AssemblyLoad += OnAssemblyLoad;

            if (IsUnityContext(initial))
            {
                _sync = initial;
                StartTimer();
            }
        }

        private static void OnAssemblyLoad(object sender, AssemblyLoadEventArgs args)
        {
            try
            {
                SynchronizationContext current = SynchronizationContext.Current;

                if (Thread.CurrentThread.ManagedThreadId == _mainThreadId &&
                    IsUnityContext(current) &&
                    !ReferenceEquals(_sync, current))
                {
                    _sync = current;
                    Log("captured synchronization context: " + DescribeContext(current));
                    StartTimer();
                }

                if (_assemblyEvents < 80 &&
                    (args.LoadedAssembly.GetName().Name.StartsWith("Unity") ||
                     args.LoadedAssembly.GetName().Name == "Assembly-CSharp"))
                {
                    _assemblyEvents++;
                    Log("assembly loaded: " + args.LoadedAssembly.GetName().Name +
                        "; thread=" + Thread.CurrentThread.ManagedThreadId +
                        "; sync=" + DescribeContext(current));
                }
            }
            catch (Exception ex)
            {
                Log("assembly load handler failed: " + ex.GetType().FullName + ": " + ex.Message);
            }
        }

        private static void StartTimer()
        {
            if (_timer != null || _done)
                return;

            Log("starting retry timer");
            _timer = new Timer(OnTimer, null, 1500, 1000);
        }

        private static void OnTimer(object state)
        {
            if (_done)
                return;

            SynchronizationContext context = _sync;
            if (context == null)
                return;

            try
            {
                context.Post(OnMainThread, null);
            }
            catch (Exception ex)
            {
                Log("post to synchronization context failed: " + ex.GetType().FullName + ": " + ex.Message);
            }
        }

        private static void OnMainThread(object state)
        {
            if (_done)
                return;

            if (Thread.CurrentThread.ManagedThreadId != _mainThreadId)
            {
                Log("posted callback ran on unexpected thread " +
                    Thread.CurrentThread.ManagedThreadId);
                return;
            }

            _attempts++;
            Log("main-thread attempt " + _attempts);

            if (_attempts > 120)
            {
                _done = true;
                if (_timer != null)
                {
                    _timer.Dispose();
                    _timer = null;
                }
                Log("stopped after 120 attempts");
                return;
            }

            try
            {
                string result;
                if (TryInstallFont(out result))
                {
                    _done = true;
                    if (_timer != null)
                    {
                        _timer.Dispose();
                        _timer = null;
                    }
                    Log("font installed: " + result);
                }
                else
                {
                    Log("attempt " + _attempts + " not ready: " + result);
                }
            }
            catch (Exception ex)
            {
                Log("attempt " + _attempts + " exception: " + ex);
            }
        }

        private static bool TryInstallFont(out string result)
        {
            result = "";

            TMP_Settings settings = TMP_Settings.instance;
            if (settings == null)
            {
                result = "TMP_Settings.instance is null";
                return false;
            }

            if (_bundle == null)
            {
                string bundlePath = Path.Combine(
                    GameRoot, "Pathologic_Data", "Pathologic2Zh", "zh_font.bundle");
                if (!File.Exists(bundlePath))
                {
                    result = "bundle missing: " + bundlePath;
                    return false;
                }

                _bundle = AssetBundle.LoadFromFile(bundlePath);
                if (_bundle == null)
                {
                    result = "AssetBundle.LoadFromFile returned null";
                    return false;
                }
            }

            if (_font == null)
            {
                _font = _bundle.LoadAsset<TMP_FontAsset>(
                    "Pathologic2_NotoSansSC_Regular_SDF");
                if (_font == null)
                {
                    result = "font asset not found in bundle";
                    return false;
                }
            }

            List<TMP_FontAsset> fallback = TMP_Settings.fallbackFontAssets;
            if (fallback == null)
            {
                FieldInfo field = typeof(TMP_Settings).GetField(
                    "m_fallbackFontAssets", BindingFlags.Instance | BindingFlags.NonPublic);
                if (field != null)
                {
                    fallback = new List<TMP_FontAsset>();
                    field.SetValue(settings, fallback);
                    Log("created fallback list through reflection");
                }
            }

            if (fallback == null)
            {
                result = "fallback list is null";
                return false;
            }

            if (!fallback.Contains(_font))
                fallback.Add(_font);

            result = "font=" + _font.name +
                     "; has 中=" + _font.HasCharacter('\u4e2d') +
                     "; has 简=" + _font.HasCharacter('\u7b80') +
                     "; fallbackCount=" + fallback.Count +
                     "; defaultFont=" +
                     (TMP_Settings.defaultFontAsset != null
                         ? TMP_Settings.defaultFontAsset.name
                         : "null");
            return true;
        }
    }
}
