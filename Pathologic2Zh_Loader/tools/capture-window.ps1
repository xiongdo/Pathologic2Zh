param(
    [string]$ProcessName = "Pathologic",
    [string]$OutFile = "window.png",
    [ValidateSet("screen", "printwindow")]
    [string]$Method = "screen"
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$native = @'
using System;
using System.Runtime.InteropServices;
using System.Drawing;
using System.Drawing.Imaging;

public static class WindowCapture
{
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }

    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int command);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdc, uint flags);

    public static string CaptureScreen(IntPtr hWnd, string path)
    {
        RECT rect;
        if (!GetWindowRect(hWnd, out rect)) return "GetWindowRect failed";
        int width = rect.Right - rect.Left;
        int height = rect.Bottom - rect.Top;
        if (width <= 0 || height <= 0) return "invalid window size";
        using (Bitmap bitmap = new Bitmap(width, height, PixelFormat.Format32bppArgb))
        using (Graphics graphics = Graphics.FromImage(bitmap))
        {
            graphics.CopyFromScreen(rect.Left, rect.Top, 0, 0, new Size(width, height));
            bitmap.Save(path, ImageFormat.Png);
        }
        return "ok " + width + "x" + height;
    }

    public static string CapturePrintWindow(IntPtr hWnd, string path)
    {
        RECT rect;
        if (!GetWindowRect(hWnd, out rect)) return "GetWindowRect failed";
        int width = rect.Right - rect.Left;
        int height = rect.Bottom - rect.Top;
        if (width <= 0 || height <= 0) return "invalid window size";
        using (Bitmap bitmap = new Bitmap(width, height, PixelFormat.Format32bppArgb))
        using (Graphics graphics = Graphics.FromImage(bitmap))
        {
            IntPtr hdc = graphics.GetHdc();
            try { PrintWindow(hWnd, hdc, 2); }
            finally { graphics.ReleaseHdc(hdc); }
            bitmap.Save(path, ImageFormat.Png);
        }
        return "ok " + width + "x" + height;
    }
}
'@

Add-Type -TypeDefinition $native -ReferencedAssemblies System.Drawing

$process = Get-Process $ProcessName -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
    Select-Object -First 1
if ($null -eq $process) {
    throw "No window found for process '$ProcessName'"
}

$handle = $process.MainWindowHandle
[WindowCapture]::ShowWindow($handle, 9) | Out-Null
[WindowCapture]::SetForegroundWindow($handle) | Out-Null
Start-Sleep -Milliseconds 800

$fullPath = [System.IO.Path]::GetFullPath($OutFile)
if ($Method -eq "screen") {
    $result = [WindowCapture]::CaptureScreen($handle, $fullPath)
} else {
    $result = [WindowCapture]::CapturePrintWindow($handle, $fullPath)
}

"capture ($Method): $result -> $fullPath"
