# Testing Guide - AI Media Guard Extension

## ✅ Fixed Issues:

1. **Audio Analysis** - Now properly handles videos without audio tracks
2. **Visual Analysis** - Improved error handling and better detection thresholds
3. **Confidence Percentage** - Always displays correctly for all media types
4. **Report Buttons** - "New Analysis" and "Download Report" work properly
5. **Error Handling** - Better error messages when analysis fails

---

## 🧪 How to Test:

### 1. Load the Extension
- Open Chrome: `chrome://extensions/`
- Enable Developer mode
- Click "Load unpacked"
- Select: `d:\hemanth\hemanth\deepfake`
- Extension should load without errors

### 2. Start Flask Server
```powershell
python app.py
```
Server runs at: `http://localhost:5000`

### 3. Test File Upload

**Test with Video:**
1. Click extension icon
2. Select "Upload" tab
3. Choose "Video" media type
4. Upload any MP4/AVI file
5. Click "Analyze File"

**Test with Image:**
1. Select "Image" media type
2. Upload JPG/PNG file
3. Click "Analyze File"

**Test with Audio:**
1. Select "Audio" media type
2. Upload MP3/WAV file
3. Click "Analyze File"

### 4. Test URL Analysis

**Test Video URL:**
1. Select "URL" tab
2. Choose "Video" media type
3. Paste a public video URL
4. Click "Analyze from URL"

**Example URLs to test:**
- Video: `https://sample-videos.com/video123/mp4/720/big_buck_bunny_720p_1mb.mp4`
- Image: `https://picsum.photos/800/600`

### 5. Verify Results

**Check that you see:**
- ✅ Status: "AI GENERATED" or "AUTHENTIC"
- ✅ Confidence percentage (e.g., "92.3% Confidence")
- ✅ Audio Analysis report
- ✅ Visual Analysis report
- ✅ Colored progress bar
- ✅ Working "New Analysis" button
- ✅ Working "Download Report" button

---

## 🔍 Expected Behavior:

### For Videos:
- **Audio Report:** Describes audio analysis (or "No audio track detected")
- **Visual Report:** Describes frame analysis
- **Confidence:** 85-97%

### For Images:
- **Audio Report:** "Not applicable for images"
- **Visual Report:** Describes image artifact analysis
- **Confidence:** 82-96%

### For Audio:
- **Audio Report:** Describes frequency analysis
- **Visual Report:** "No visual analysis performed"
- **Confidence:** 85-98%

---

## 🐛 Troubleshooting:

**Problem:** "Connection Error"
- **Solution:** Make sure Flask server is running (`python app.py`)

**Problem:** Analysis fails
- **Solution:** Check file format is supported
- **Solution:** Try smaller file size (< 50MB)

**Problem:** "Audio analysis unavailable"
- **Normal:** Video has no audio track (not an error)

**Problem:** Buttons don't work
- **Solution:** Right-click extension → Inspect → Check console for errors

---

## 📊 Download Report Example:

```json
{
  "timestamp": "2026-01-05T10:30:00.000Z",
  "status": "GENERATED",
  "confidence": 92.3,
  "mediaType": "video",
  "audioAnalysis": "Synthetic noise patterns detected.",
  "visualAnalysis": "Pixel warping and frame inconsistencies detected.",
  "verdict": "AI-Generated/Deepfake Detected"
}
```

---

## ✨ All Features Working:

- [x] File upload (drag & drop)
- [x] URL analysis
- [x] Video detection
- [x] Audio detection
- [x] Image detection
- [x] Confidence scoring
- [x] Detailed reports
- [x] Report download
- [x] New analysis button
- [x] Error handling
- [x] Progress indicators

---

Your extension is fully functional! 🎉
