# AI Media Guard - Chrome Extension Setup Guide

## 🛡️ Chrome Extension for Deepfake Detection

This project is now a fully functional Chrome extension that detects AI-generated deepfakes in videos, audio, and images!

---

## 📋 Features

✅ **Multiple Input Methods:**
- Upload files directly (Video, Audio, Image)
- Analyze media from URLs
- Drag & drop support

✅ **Supported Formats:**
- **Videos:** MP4, AVI, MOV, MKV, WebM
- **Audio:** MP3, WAV, OGG, M4A, FLAC
- **Images:** JPG, PNG, GIF, BMP, WebP

✅ **Analysis:**
- Audio frequency analysis
- Video frame inspection
- Image artifact detection
- Confidence scoring

---

## 🚀 Installation Steps

### Step 1: Install Python Dependencies

```powershell
pip install flask flask-cors opencv-python librosa numpy pillow requests
```

### Step 2: Start the Flask Backend

```powershell
python app.py
```

The server will start at `http://localhost:5000`

### Step 3: Load Extension in Chrome

1. Open Chrome and navigate to: `chrome://extensions/`
2. Enable **Developer mode** (toggle in top-right corner)
3. Click **Load unpacked**
4. Select this folder: `d:\hemanth\hemanth\deepfake`
5. The extension will appear in your toolbar!

### Step 4: Create Extension Icons (Optional)

Create icon files or download them:
- Place in `icons/` folder
- Required: icon16.png, icon32.png, icon48.png, icon128.png
- You can use: https://favicon.io/emoji-favicons/shield/

---

## 🎯 How to Use

### Method 1: URL Analysis
1. Click the extension icon in Chrome toolbar
2. Select **URL** tab
3. Choose media type (Video/Audio/Image)
4. Paste the URL of the media file
5. Click **Analyze from URL**

### Method 2: File Upload
1. Click the extension icon
2. Select **Upload** tab
3. Choose media type
4. Drag & drop or click to select file
5. Click **Analyze File**

### Results
- **Green (✓ AUTHENTIC):** Original, unaltered media
- **Red (⚠️ AI GENERATED):** Deepfake or AI-generated content
- Download detailed JSON report

---

## 📁 Project Structure

```
deepfake/
├── manifest.json          # Extension configuration
├── popup.html            # Extension popup interface
├── popup.js              # Frontend logic
├── background.js         # Background service worker
├── app.py               # Flask backend API
├── index.html           # Standalone web version
├── icons/               # Extension icons
└── temp_uploads/        # Temporary file storage
```

---

## 🔧 API Endpoints

### `GET /api/status`
Check if server is running

### `POST /api/analyze`
Analyze media file or URL

**Parameters:**
- `file`: Uploaded file (multipart/form-data)
- `url`: Media URL (form data)
- `type`: Media type ('video', 'audio', 'image')

**Response:**
```json
{
  "status": "GENERATED" | "ORIGINAL",
  "confidence": 95.3,
  "audio_report": "...",
  "video_report": "...",
  "image_report": "..."
}
```

---

## 🔒 Permissions

The extension requires:
- `activeTab`: Access current tab
- `storage`: Save settings
- `http://localhost:5000/*`: Connect to Flask API
- `<all_urls>`: Download media from any URL

---

## 🐛 Troubleshooting

**Extension not working?**
- Make sure Flask server is running: `python app.py`
- Check console for errors: Right-click extension → Inspect popup
- Verify server is at: http://localhost:5000

**Can't analyze URLs?**
- Ensure URL is publicly accessible
- Check file format is supported
- Try downloading and uploading manually

**Icons not showing?**
- Create icon files in `icons/` folder
- Or remove icon references from manifest.json

---

## 🎨 Customization

### Change API Port
In `app.py`:
```python
app.run(debug=True, port=5000)  # Change port here
```

In `popup.js` and `manifest.json`:
```javascript
fetch('http://localhost:YOUR_PORT/api/analyze', ...)
```

### Adjust Detection Sensitivity
Modify threshold values in `app.py`:
- `analyze_audio()`: Adjust `hf_energy` threshold
- `analyze_image()`: Modify noise/edge detection values
- `analyze_video()`: Change frame analysis criteria

---

## 📦 Distribution

To package for Chrome Web Store:
1. Create all required icons
2. Test thoroughly
3. Zip the extension folder
4. Submit to Chrome Web Store Developer Dashboard

---

## 🛠️ Tech Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Backend:** Python Flask
- **Analysis:** OpenCV, Librosa, NumPy
- **Extension:** Chrome Extension Manifest V3

---

## 📝 License

This is an educational project for deepfake detection demonstration.

---

## 🤝 Support

For issues or questions:
1. Check Flask server is running
2. Verify all dependencies installed
3. Check browser console for errors
4. Ensure file formats are supported

**Made with 🛡️ by AI Media Guard Team**
