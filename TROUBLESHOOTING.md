# Troubleshooting: Why Analysis Is Not Happening

## Quick Diagnosis Steps

### 1. **Is the Flask Server Running?**
Open a terminal and run:
```bash
python app.py
```

You should see:
```
 * Running on http://127.0.0.1:5000
```

**Status:** ✅ Server is running on port 5000

### 2. **Is the Chrome Extension Installed?**

1. Open Chrome and go to `chrome://extensions/`
2. Enable "Developer mode" (top right)
3. Click "Load unpacked"
4. Select this folder: `d:\hemanth\hemanth\deepfake`
5. Make sure the extension is **enabled**

### 3. **Check Browser Console for Errors**

1. Click the extension icon
2. Right-click on the popup window → "Inspect"
3. Open the **Console** tab
4. Try to analyze a file/URL
5. Look for error messages (especially CORS, network, or connection errors)

**Common Errors:**
- `Failed to fetch` → Flask server not running
- `CORS` error → Backend CORS issue (should be fixed with CORS enabled)
- `Connection refused` → Flask server not accessible

### 4. **Test the Backend Directly**

Open PowerShell and test:
```powershell
# Test status endpoint
curl http://localhost:5000/api/status
```

You should get:
```json
{
  "message": "AI Media Guard API is running",
  "status": "online"
}
```

### 5. **Check File Upload**

When you select a file in the extension:
- Does the file name appear?
- Does the "Analyze Media" button show up?
- Click "Analyze Media" and watch both:
  - Browser console (for frontend errors)
  - Flask terminal (for backend errors)

### 6. **Test with a Simple URL**

Try analyzing a direct image URL like:
```
https://picsum.photos/200/300
```

Or test with a local file first.

## Common Issues & Solutions

### Issue 1: "Analyze" Button Doesn't Appear
**Cause:** No file selected or URL entered  
**Solution:**
- Make sure to either:
  - Enter a URL in the URL field, OR
  - Click "Choose File" and select a video/audio/image file
- The analyze button should appear automatically

### Issue 2: Nothing Happens When Clicking "Analyze"
**Cause:** JavaScript error or Flask server not running  
**Solution:**
1. Open browser console (right-click popup → Inspect → Console)
2. Look for error messages
3. Make sure Flask server is running: `python app.py`

### Issue 3: "Connection Error" or "Failed to Fetch"
**Cause:** Flask server not running or not accessible  
**Solution:**
1. Start Flask server: `python app.py`
2. Verify it's running on port 5000
3. Check if another app is using port 5000:
   ```powershell
   netstat -ano | findstr :5000
   ```

### Issue 4: Analysis Takes Forever
**Cause:** Large file or slow download  
**Solution:**
- Try a smaller file first (< 10MB)
- Use a direct URL, not a social media page
- Check Flask terminal for progress messages

### Issue 5: "Download Failed" for URLs
**Cause:** URL requires authentication, is private, or blocked  
**Solution:**
- For social media (Instagram, TikTok, etc.): Make sure the post is **public**
- For direct URLs: Make sure the URL points to the actual file
- Alternative: Download the file manually, then use "File Upload"

## Debugging Checklist

- [ ] Flask server is running (`python app.py`)
- [ ] Chrome extension is installed and enabled
- [ ] Port 5000 is not blocked by firewall
- [ ] File is selected OR URL is entered
- [ ] "Analyze Media" button is visible
- [ ] Browser console shows no errors
- [ ] Flask terminal shows request being received

## Manual Test Procedure

1. **Start Flask:**
   ```bash
   python app.py
   ```

2. **Open Extension:**
   - Click the extension icon in Chrome

3. **Test with File Upload:**
   - Click "Video" tab
   - Click "Choose File" or drag & drop a video
   - File name should appear
   - Click "Analyze Media"
   - Watch for:
     - Loading animation
     - Flask terminal should show: "=== New Analysis Request ==="
     - Results should appear

4. **Test with URL:**
   - Click "Image" tab
   - Enter: `https://picsum.photos/200/300`
   - Click "Analyze Media"
   - Watch same indicators as above

## Expected Flow

1. User selects file/enters URL
2. "Analyze Media" button appears
3. User clicks "Analyze Media"
4. Input section hides
5. Loading animation shows
6. Flask receives request (check terminal)
7. Flask processes media (logs show progress)
8. Flask returns result
9. Extension displays result

## Still Not Working?

If none of the above helps, run this debug script:

```python
# Save as debug_test.py
import cv2
import librosa
import numpy as np
print("✓ OpenCV imported")
print("✓ Librosa imported")
print("✓ NumPy imported")

# Test with a simple image
img = np.zeros((100, 100, 3), dtype=np.uint8)
cv2.imwrite('test.jpg', img)
img2 = cv2.imread('test.jpg')
assert img2 is not None, "OpenCV read failed"
print("✓ OpenCV read/write works")

print("\n✅ All dependencies working!")
```

Run with:
```bash
python debug_test.py
```

## Flask Logs to Watch For

When analysis starts, you should see:
```
=== New Analysis Request ===
Form data: ...
Files: ...
Media type: video/audio/image
File uploaded: temp_uploads/...
Analyzing video: ...
Analysis result: {...}
```

If you don't see these logs, the request isn't reaching Flask!

## Need More Help?

1. Share the **browser console errors** (if any)
2. Share the **Flask terminal output** when you click analyze
3. Specify:
   - What type of media you're trying to analyze (video/audio/image)
   - Are you using URL or file upload?
   - What exact error message appears (if any)?
