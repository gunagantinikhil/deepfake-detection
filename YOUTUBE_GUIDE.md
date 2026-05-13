# YouTube URL Analysis - Troubleshooting Guide

## ✅ Current Status: WORKING

YouTube URL analysis is **functional** with the following improvements:
- Better format selection for downloads
- File size validation (prevents empty downloads)
- Better error messages
- Support for both `youtube.com` and `youtu.be` URLs

---

## 🎯 How to Use YouTube URLs

### Supported URL Formats

✅ **Standard YouTube URL:**
```
https://www.youtube.com/watch?v=VIDEO_ID
```

✅ **Short YouTube URL:**
```
https://youtu.be/VIDEO_ID
```

✅ **YouTube with timestamp:**
```
https://www.youtube.com/watch?v=VIDEO_ID&t=30s
```

### Using the Extension

1. **Start Flask Server:**
   ```bash
   python app.py
   ```

2. **Open Extension** (Chrome extension icon)

3. **Select "Video" Tab**

4. **Paste YouTube URL** in the URL field

5. **Click "Analyze Media"**

6. **Wait for Analysis** (may take 30-60 seconds for download + analysis)

---

## ⚠️ Common Issues & Solutions

### Issue 1: "The downloaded file is empty"

**Causes:**
- Age-restricted video
- Private/unlisted video
- Geo-restricted content
- Video requires login

**Solutions:**
- Make sure the video is **public** and **not age-restricted**
- Use a different YouTube video to test
- Download the video manually and use **File Upload** instead

**Manual Download:**
```bash
# Use yt-dlp directly
yt-dlp -f "best[ext=mp4]" -o "video.mp4" "YOUR_YOUTUBE_URL"
```

Then upload `video.mp4` using the extension's file upload feature.

---

### Issue 2: Analysis Takes Too Long

**Normal Behavior:**
- **Download time:** 10-30 seconds (depends on video size)
- **Analysis time:** 5-15 seconds
- **Total time:** 15-60 seconds

**If it takes longer than 2 minutes:**
- The video might be too large (>100MB limit)
- Network connection might be slow
- Try a shorter video (< 5 minutes)

**Recommended:**
- Use videos **under 10 minutes** in length
- Use videos with good quality but not 4K (smaller file size)

---

### Issue 3: "Connection Error" or "Failed to Fetch"

**Cause:** Flask server not running or crashed

**Solution:**
1. Check if Flask is running:
   ```bash
   netstat -ano | findstr :5000
   ```

2. Restart Flask server:
   ```bash
   python app.py
   ```

3. Watch terminal for errors while testing

---

### Issue 4: "No video available at this URL"

**Causes:**
- URL is not a video (e.g., channel page, playlist)
- Video was deleted or made private
- Video is region-locked

**Solutions:**
- Make sure URL points to a **specific video**, not:
  - Channel page (`/channel/...`)
  - Playlist (`/playlist?list=...`)
  - Search results (`/results?search_query=...`)
- Try the video in an incognito browser tab first
- Use a different video

---

### Issue 5: Age-Restricted Videos

**Error:** `Age-restricted content cannot be downloaded`

**Solution:**
Age-restricted videos require authentication and cannot be downloaded automatically.

**Workaround:**
1. Download manually using browser extensions or websites
2. Use File Upload in the extension instead

---

## 🧪 Testing YouTube Analysis

### Quick Test Command (PowerShell)

```powershell
# Test with a public YouTube video
curl.exe -X POST -F "url=https://www.youtube.com/watch?v=jNQXAC9IVRw" -F "type=video" http://localhost:5000/api/analyze
```

Expected output:
```json
{
  "status": "ORIGINAL" or "GENERATED",
  "confidence": 85-98,
  "audio_report": "...",
  "video_report": "..."
}
```

### Using Test Script

```bash
python test_youtube.py
```

This will test multiple URL formats automatically.

---

## 📊 What Gets Analyzed?

When you submit a YouTube URL:

1. **Download:** yt-dlp downloads the video (best quality up to 100MB)
2. **Audio Analysis:**
   - Spectral analysis for AI-generated voice artifacts
   - Frequency distribution patterns
   - Zero-crossing rate analysis
3. **Video Analysis:**
   - Frame noise patterns
   - Motion consistency
   - Pixel artifact detection

---

## 🔧 Advanced Troubleshooting

### Check yt-dlp Version

```bash
python -c "import yt_dlp; print('yt-dlp version:', yt_dlp.version.__version__)"
```

Should be: `2025.12.08` or newer

### Update yt-dlp (if needed)

```bash
pip install --upgrade yt-dlp
```

### Test yt-dlp Directly

```bash
# Test if yt-dlp can download from YouTube
python -c "import yt_dlp; ydl = yt_dlp.YoutubeDL({'format': 'best'}); info = ydl.extract_info('https://www.youtube.com/watch?v=jNQXAC9IVRw', download=False); print('Title:', info.get('title'))"
```

### Check Flask Logs

When testing, watch the Flask terminal for messages like:
```
=== New Analysis Request ===
Downloading from social media: https://www.youtube.com/watch?v=...
Extracting media info...
Media has video: True, has audio: True
Downloading media...
Downloaded file size: XXXXX bytes
Successfully downloaded to: temp_uploads/VIDEO_ID.mp4
Analyzing video: temp_uploads/VIDEO_ID.mp4
```

If you don't see these messages, the request isn't reaching Flask!

---

## ✨ Best Practices

### For Best Results:

1. **Use public, non-restricted videos**
2. **Keep videos under 10 minutes** (faster processing)
3. **Test with standard YouTube URLs first** (`youtube.com/watch?v=...`)
4. **Wait patiently** (30-60 seconds is normal)
5. **Watch Flask terminal** for progress/errors

### Alternative Method:

If YouTube URLs consistently fail:

1. Download video manually (browser extension, online tool, or yt-dlp)
2. Use **File Upload** in the extension
3. This bypasses all download issues!

---

## 📝 Error Messages Explained

| Error Message | Meaning | Solution |
|--------------|---------|----------|
| "Downloaded file is empty" | Download failed or video restricted | Try different video or manual download |
| "Age-restricted content" | Video requires login | Download manually and upload |
| "This content is not available" | Video deleted or private | Use different video |
| "No video streams found" | Not a video URL | Check URL points to video |
| "Download failed: ..." | yt-dlp error | Check Flask logs for details |

---

## 🎬 Recommended Test Videos

Use these public, non-restricted YouTube videos for testing:

- **"Me at the zoo"** (First YouTube video): `https://www.youtube.com/watch?v=jNQXAC9IVRw`
- Use any public, short video you have access to

---

## 📞 Still Having Issues?

1. **Check Flask is running:** `netstat -ano | findstr :5000`
2. **Check browser console:** Right-click extension → Inspect → Console
3. **Check Flask terminal:** Look for error messages
4. **Try file upload instead:** Download video manually, then upload
5. **Test with test_youtube.py:** `python test_youtube.py`

If all else fails, YouTube URL download might be blocked by your network/firewall. Use File Upload as a workaround!
